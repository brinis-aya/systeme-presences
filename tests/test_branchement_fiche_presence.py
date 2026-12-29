"""Fiche de présence = une liste + une matière + un type (tous les créneaux d'un cours la partagent).

Branchement : clic sur une séance (emploi du temps) et cartes de LISTES dans « Listes de présence ».
"""
from datetime import datetime

import flet as ft
import pytest

from app_enseignant.controllers.fiche_presence_controller import FichePresenceController
from app_enseignant.navigation import creer_sections
from app_enseignant.repositories.fiche_presence_repository import FichePresenceRepository
from app_enseignant.services.fiche_presence_service import FichePresenceService
from app_enseignant.services import export_fiche_presence_service as ex
from app_enseignant.views.emploi_du_temps_view import EmploiDuTempsView
from app_enseignant.views.saisie_presence_view import SaisiePresenceView, creer_saisie_presence
from commun.database.connexion import connecter
from tests.outils_ui import FaussePage
from tests.test_fiche_presence_view import base as base_fiche, par_cle, textes  # noqa: F401


@pytest.fixture
def base(base_fiche):  # noqa: F811
    """Jeu de la fiche (séance 1 = Algo COUR, liste 1) plus :
    - séance 5 : 2e créneau du même cours (jumelle de la 1), avec un rapport le 15/10 ;
    - séance 3 : TD de la même liste (autre fiche) ;
    - séance 4 : autre liste (G2), autre matière ;
    - séance 6 : même liste/matière/type mais autre enseignante (n'est pas partagée).
    """
    cx = connecter(base_fiche)
    cx.executescript("""
        INSERT INTO type_seance VALUES (2,'TD');
        INSERT INTO matiere VALUES (2,'Reseaux');
        INSERT INTO liste VALUES (3,'M1 ISI G2',1,1);
        INSERT INTO seance VALUES (3,'Mardi','10:00','11:30',1,1,1,2,1),
                                  (4,'Mercredi','08:00','09:30',1,2,1,1,3),
                                  (5,'Jeudi','10:00','11:30',1,1,1,1,1),
                                  (6,'Samedi','08:00','09:30',2,1,1,1,1);
        INSERT INTO rapport(id,nom,date_saisie,statut,seance_id,matiere_id,liste_id) VALUES
            (3,'R3','2026-10-15 10:01:00','SAISI_SEMAINE',5,1,1),
            (4,'R4','2026-10-16 08:01:00','SAISI_SEMAINE',6,1,1);
        INSERT INTO presence VALUES (3,10,'present'),(3,11,'retard');
        INSERT INTO presence_detail(rapport_id,etudiant_id,minutes_retard) VALUES (3,11,9);
    """)
    cx.commit()
    cx.close()
    return base_fiche


def fiche(id_seance, id_enseignant=1):
    return FichePresenceController(id_enseignant).charger_fiche(id_seance)


# ---------- une seule fiche pour tous les créneaux d'un cours --------------------------------
def test_les_creneaux_d_un_cours_partagent_la_meme_fiche(base):
    f1, f5 = fiche(1), fiche(5)
    assert [c.date for c in f1.colonnes] == ["2026-10-05", "2026-10-12", "2026-10-15"]
    assert [c.date for c in f5.colonnes] == [c.date for c in f1.colonnes]
    assert [(l.etudiant_id, l.cellules) for l in f1.lignes] == [(l.etudiant_id, l.cellules) for l in f5.lignes]
    assert [c.id for c in f1.seance.creneaux] == [1, 5]
    assert [c.jour for c in f1.seance.creneaux] == ["Lundi", "Jeudi"]


def test_le_td_et_les_autres_enseignants_ne_sont_pas_melanges(base):
    assert fiche(3).colonnes == ()                                   # le TD a sa propre fiche
    assert 4 not in [c.rapport_id for c in fiche(1).colonnes]        # rapport 4 : autre enseignante
    assert [c.id for c in fiche(1).seance.creneaux] == [1, 5]        # la séance 6 n'est pas un créneau


def test_corriger_via_un_creneau_une_date_d_un_autre_creneau(base):
    c = FichePresenceController(1)
    assert c.modifier_presence(5, 1, 11, "present") is True          # rapport 1 est rattaché à la séance 1
    assert c.charger_fiche(1).lignes[0].cellules[0].statut == "present"
    assert len(c.charger_journal(5)) == len(c.charger_journal(1)) == 1


def test_une_date_d_un_autre_cours_reste_refusee(base):
    with pytest.raises(ValueError):
        FichePresenceController(1).modifier_presence(3, 1, 11, "present")   # TD : rapport 1 n'est pas à lui


def test_seance_du_jour_rattachee_au_creneau_du_jour_sans_doublon(base):
    def controleur(date):
        repo = FichePresenceRepository(horloge=lambda: date)
        return FichePresenceController(1, FichePresenceService(repo))

    jeudi = datetime(2026, 10, 22, 9, 0)                             # un jeudi : créneau de la séance 5
    id_rapport = controleur(jeudi).ajouter_seance_du_jour(1)         # ouvert depuis le créneau du lundi
    cx = connecter(base)
    assert cx.execute("SELECT seance_id FROM rapport WHERE id = ?", (id_rapport,)).fetchone()[0] == 5
    cx.close()
    assert controleur(jeudi).ajouter_seance_du_jour(5) == id_rapport        # une seule fois par jour
    assert controleur(datetime(2026, 10, 15, 8, 0)).ajouter_seance_du_jour(1) == 3   # déjà créé via l'autre créneau
    assert "2026-10-22" in [c.date for c in fiche(1).colonnes]


def test_lundi_sans_creneau_du_jour_utilise_la_seance_ouverte(base):
    repo = FichePresenceRepository(horloge=lambda: datetime(2026, 10, 21, 9, 0))      # un mercredi
    id_rapport = FichePresenceController(1, FichePresenceService(repo)).ajouter_seance_du_jour(5)
    cx = connecter(base)
    assert cx.execute("SELECT seance_id FROM rapport WHERE id = ?", (id_rapport,)).fetchone()[0] == 5
    cx.close()


def test_export_indique_les_creneaux(base):
    f = fiche(1)
    assert ex.informations(f)[0].startswith("2 créneaux par semaine : Lun 08:00–09:30, Jeu 10:00–11:30")
    assert ex.resume_creneaux(fiche(4)) == "Mercredi 08:00–09:30  •  Salle B2"      # un seul créneau


# ---------- emploi du temps ------------------------------------------------------------------
def test_clic_sur_un_bloc_de_la_grille_ouvre_la_fiche(base):
    page = FaussePage()
    v = EmploiDuTempsView(page, 1)
    par_cle(v.racine, "seance-1").on_click(None)
    assert v.fiche is not None and v.racine.controls == [v.fiche.racine]
    contenu = textes(v.racine)
    assert "Algo • COUR" in contenu and "AMRANI Omar" in contenu
    assert "Emploi du temps de la semaine" not in contenu


def test_deux_creneaux_du_meme_cours_ouvrent_la_meme_liste(base):
    page = FaussePage()
    v = EmploiDuTempsView(page, 1)
    par_cle(v.racine, "seance-1").on_click(None)
    dates_1 = [t for t in textes(v.racine) if t in ("05/10", "12/10", "15/10")]
    sous_titre = [t for t in textes(v.racine) if "créneaux par semaine" in t]
    par_cle(v.racine, "retour-fiche").on_click(None)
    par_cle(v.racine, "seance-5").on_click(None)
    dates_5 = [t for t in textes(v.racine) if t in ("05/10", "12/10", "15/10")]
    assert dates_1 == dates_5 == ["05/10", "12/10", "15/10"]
    assert sous_titre and "M1 ISI G1" in sous_titre[0]


def test_clic_sur_une_carte_du_jour_et_retour(base):
    page = FaussePage()
    v = EmploiDuTempsView(page, 1)
    v._changer_jour("Lundi")
    par_cle(v.racine, "seance-1").on_click(None)
    assert v.fiche is not None
    par_cle(v.racine, "retour-fiche").on_click(None)
    assert v.fiche is None and v.racine.controls == [v.vue_liste]
    assert "Mes séances" in textes(v.racine)          # le filtre « Lundi » est conservé


# ---------- listes de présence ---------------------------------------------------------------
def test_une_carte_par_liste_de_presence(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 1)
    assert list(v.listes) == [("M1 ISI G1", "Algo", "COUR"), ("M1 ISI G1", "Algo", "TD"),
                              ("M1 ISI G2", "Reseaux", "COUR")]
    # le cours et le TD d'une même liste sont deux cartes séparées
    assert par_cle(v.racine, "liste-M1 ISI G1-Algo-COUR") is not None
    assert par_cle(v.racine, "liste-M1 ISI G1-Algo-TD") is not None
    assert par_cle(v.racine, "liste-M1 ISI G2-Reseaux-COUR") is not None
    contenu = textes(v.racine)
    assert "Mes listes" in contenu and "3 liste(s)" in contenu
    assert "2 créneau(x) par semaine" in textes(par_cle(v.racine, "liste-M1 ISI G1-Algo-COUR"))
    assert "M1 ISI G1" in textes(par_cle(v.racine, "liste-M1 ISI G1-Algo-TD"))


def test_clic_sur_une_carte_ouvre_directement_la_fiche(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 1)
    par_cle(v.racine, "liste-M1 ISI G1-Algo-COUR").on_click(None)
    assert v.liste_ouverte == ("M1 ISI G1", "Algo", "COUR")
    assert par_cle(v.racine, "selecteur-cours") is None                 # plus de choix à l'intérieur
    contenu = textes(v.racine)
    assert "Algo • COUR" in contenu and "AMRANI Omar" in contenu
    assert [t for t in contenu if t in ("05/10", "12/10", "15/10")] == ["05/10", "12/10", "15/10"]


def test_la_carte_td_ouvre_la_fiche_du_td(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 1)
    par_cle(v.racine, "liste-M1 ISI G1-Algo-TD").on_click(None)
    contenu = textes(v.racine)
    assert "Algo • TD" in contenu and "Aucune séance n'a encore eu lieu." in contenu
    assert any(n in t for t in contenu for n in ("AMRANI", "BENALI"))      # étudiants visibles sans date


def test_retour_aux_listes(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 1)
    par_cle(v.racine, "liste-M1 ISI G1-Algo-COUR").on_click(None)
    par_cle(v.racine, "retour-fiche").on_click(None)
    assert v.fiche is None and v.liste_ouverte is None
    assert "Mes listes" in textes(v.racine)


def test_correction_depuis_les_listes(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 1)
    par_cle(v.racine, "liste-M1 ISI G1-Algo-COUR").on_click(None)
    par_cle(v.racine, "cellule-11-1").on_click(None)
    par_cle(page.dialogue, "choix-present").on_click(None)
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)
    assert "P" in textes(par_cle(v.racine, "cellule-11-1"))
    assert len(v.fiche.controller.charger_journal(1)) == 1


def test_enseignante_sans_seance(base):
    page = FaussePage()
    v = SaisiePresenceView(page, 99)
    assert "Aucune liste" in textes(v.racine)


def test_menu_renomme_listes_de_presence(base):
    sections = {s.cle: s for s in creer_sections(1)}
    s = sections["saisie_presence"]
    assert s.libelle == "Listes de présence" and s.titre == "Listes de présence"
    ctrl = s.fabrique(FaussePage(), lambda c: None)
    assert isinstance(ctrl, ft.Control) and "Mes listes" in textes(ctrl)
    assert isinstance(creer_saisie_presence(FaussePage(), 1), ft.Control)
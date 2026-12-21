"""Tableau de bord : calculs (service), libellés (contrôleur) et affichage (vue) sur des bases de test."""
import asyncio
from datetime import datetime

import flet as ft
import pytest

from app_responsable.controllers.tableau_de_bord_controller import (
    TableauDeBordController, date_en_francais, niveau_charge,
)
from app_responsable.services import tableau_de_bord_service as svc
from app_responsable.services.tableau_de_bord_service import TableauDeBordService, jour_de
from app_responsable.views import tableau_de_bord_view as vue_mod
from app_responsable.views.tableau_de_bord_view import ACCES_RAPIDE, TableauDeBordView
from commun.database.connexion import connecter
from commun.models.tableau_de_bord import Statistiques
from commun.repositories.tableau_de_bord_repository import TableauDeBordRepository
from tests.outils_admin import creer_compte
from tests.outils_ui import FaussePage
from tests.test_coque import parcourir, par_cle, textes

DIMANCHE_9H = datetime(2026, 12, 13, 9, 0)      # un dimanche


@pytest.fixture
def horloge(monkeypatch):
    def regler(instant):
        monkeypatch.setattr(svc, "maintenant", lambda: instant)
    regler(DIMANCHE_9H)
    return regler


@pytest.fixture
def base(bd):
    """Base de test : 1 enseignant, 3 étudiants (2 M1 isi, 1 L3 reseau), 2 salles, 3 séances le dimanche."""
    creer_compte(bd, "enseignant", "alice", nom="Durand", prenom="Alice", id_=1)
    for i in (10, 11, 12):
        creer_compte(bd, "etudiant", f"M{i}", nom=f"Nom{i}", prenom=f"Pre{i}", id_=i)
    bd.executescript("""
        INSERT INTO niveau VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite VALUES (1,'isi'),(2,'reseau');
        INSERT INTO matiere VALUES (1,'Algo'),(2,'Reseaux');
        INSERT INTO salle VALUES (1,'B2','TD'),(2,'A1','TD');
        INSERT INTO liste VALUES (1,'M1_ISI',2,1),(2,'L3_RES',1,2);
        INSERT INTO appartenance VALUES (10,1),(11,1),(12,2);
        INSERT INTO seance(idseance,date,heuredebut,heurefin,idenseignant,idmatiere,idsalle,type) VALUES
            (1,'2026-12-13','08:00:00','09:30:00',1,1,1,'COURS'), (2,'2026-12-13','09:30:00','11:00:00',1,2,1,'TP'),
            (3,'2026-12-13','10:00:00','11:00:00',1,1,2,'TD');
        INSERT INTO seanceliste VALUES (1,1),(2,1),(3,2);
    """)
    bd.commit()
    return bd


def chemin(bd):
    return bd.execute("PRAGMA database_list").fetchone()[2]


def service(bd):
    c = chemin(bd)
    return TableauDeBordService(TableauDeBordRepository(lambda: connecter(c)))


def ajouter_presences(bd, id_, instant, matiere, statuts):
    """Une séance passée (id 100 + id_) et ses présences."""
    bd.execute("INSERT INTO seance(idseance,date,heuredebut,heurefin,idenseignant,idmatiere,idsalle,type) VALUES (?,?,'18:00:00','19:00:00',1,?,1,'TD')",
               (100 + id_, instant[:10], matiere))
    for etu, st in statuts.items():
        bd.execute("INSERT INTO presence(heureentree,statut,idetudiant,idseance) VALUES (?,?,?,?)", (None if st == "ABSENT" else instant, st, etu, 100 + id_))
    bd.commit()


# ---------- statistiques -----------------------------------------------------------------------------
def test_totaux(base, horloge):
    s = service(base).charger().statistiques
    assert (s.etudiants, s.enseignants, s.listes, s.seances) == (3, 1, 2, 3)


def test_totaux_base_vide(bd, horloge):
    d = service(bd).charger()
    assert d.statistiques == Statistiques(0, 0, 0, 0, 0, 0) and d.statistiques.taux_presence is None
    assert d.cours_en_cours == () and d.salles.total == 0 and d.activites == () and d.etudiants_par_classe == ()


@pytest.mark.parametrize("presents,absents,attendu", [(0, 0, None), (1, 0, 100), (0, 3, 0), (1, 1, 50), (2, 1, 67), (1, 2, 33),
                                                       (1, 7, 13), (7, 1, 88), (3, 5, 38)])
def test_taux_de_presence_arrondi_comme_en_java(presents, absents, attendu):
    assert Statistiques(0, 0, 0, 0, presents, absents).taux_presence == attendu     # 12,5 -> 13 et 87,5 -> 88 (Math.round)


def test_taux_calcule_depuis_les_presences(base, horloge):
    ajouter_presences(base, 1, "2026-12-06 08:00:00", 1, {10: "PRESENT", 11: "ABSENT", 12: "PRESENT"})
    ajouter_presences(base, 2, "2026-12-07 08:00:00", 2, {10: "PRESENT", 11: "PRESENT"})
    s = service(base).charger().statistiques
    assert (s.presents, s.absents, s.total_presences, s.taux_presence) == (4, 1, 5, 80)


# ---------- cours en cours --------------------------------------------------------------------------------------
@pytest.mark.parametrize("instant,attendus", [
    (datetime(2026, 12, 13, 7, 59), []),
    (datetime(2026, 12, 13, 8, 0), [1]),                    # début inclus
    (datetime(2026, 12, 13, 9, 29), [1]),
    (datetime(2026, 12, 13, 9, 30), [2]),                   # fin exclue : la séance 1 est terminée, la 2 commence
    (datetime(2026, 12, 13, 10, 0), [2, 3]),
    (datetime(2026, 12, 13, 10, 59), [2, 3]),
    (datetime(2026, 12, 13, 11, 0), []),
    (datetime(2026, 12, 20, 9, 0), []),                     # le dimanche suivant : la séance n'est pas hebdomadaire
    (datetime(2026, 12, 11, 9, 0), []),                     # vendredi
])
def test_cours_en_cours_selon_le_jour_et_l_heure(base, horloge, instant, attendus):
    horloge(instant)
    d = service(base).charger()
    assert [c.matiere for c in d.cours_en_cours] == [{1: "Algo", 2: "Reseaux", 3: "Algo"}[i] for i in attendus]


def test_detail_d_un_cours(base, horloge):
    horloge(datetime(2026, 12, 13, 10, 15))
    c = {c.salle: c for c in service(base).charger().cours_en_cours}["A1"]
    assert (c.matiere, c.type, c.debut, c.fin, c.enseignant, c.classe) == ("Algo", "TD", "10:00", "11:00", "Alice Durand", "L3 reseau")


def test_cours_tries_par_heure_de_debut_puis_salle(base, horloge):
    horloge(datetime(2026, 12, 13, 10, 30))
    assert [(c.debut, c.salle) for c in service(base).charger().cours_en_cours] == [("09:30", "B2"), ("10:00", "A1")]


# ---------- salles libres ------------------------------------------------------------------------------------------
def test_salles_libres_hors_cours(base, horloge):
    horloge(datetime(2026, 12, 13, 14, 0))
    s = service(base).charger().salles
    assert s.libres == ("A1", "B2") and (s.nb_libres, s.nb_occupees, s.total) == (2, 0, 2)      # triées par nom


def test_salle_occupee_pendant_un_cours(base, horloge):
    horloge(datetime(2026, 12, 13, 8, 30))
    s = service(base).charger().salles
    assert s.libres == ("A1",) and s.nb_occupees == 1


def test_toutes_les_salles_occupees(base, horloge):
    horloge(datetime(2026, 12, 13, 10, 30))
    s = service(base).charger().salles
    assert s.libres == () and s.nb_occupees == 2


def test_une_salle_occupee_par_deux_seances_compte_une_fois(base, horloge):
    base.execute("INSERT INTO seance(idseance,date,heuredebut,heurefin,idenseignant,idmatiere,idsalle,type) VALUES (4,'2026-12-13','09:30:00','10:30:00',1,1,1,'TP')")   # même salle B2 que la séance 2, chevauchement volontaire
    base.commit()
    horloge(datetime(2026, 12, 13, 10, 0))
    s = service(base).charger().salles
    assert s.nb_occupees == 2 and s.nb_libres == 0


# ---------- activité récente ---------------------------------------------------------------------------------------------
def test_activite_vide_sans_presence(base, horloge):
    assert service(base).charger().activites == ()


def test_activite_triee_par_date_decroissante(base, horloge):
    ajouter_presences(base, 1, "2026-12-01 08:00:00", 1, {10: "PRESENT"})
    ajouter_presences(base, 2, "2026-12-08 09:00:00", 2, {11: "ABSENT"})
    ajouter_presences(base, 3, "2026-12-05 10:00:00", 1, {12: "PRESENT"})
    a = service(base).charger().activites
    assert [(x.etudiant, x.present, x.matiere, x.date) for x in a] == [
        ("Pre11 Nom11", False, "Reseaux", "2026-12-08"), ("Pre12 Nom12", True, "Algo", "2026-12-05"), ("Pre10 Nom10", True, "Algo", "2026-12-01")]


def test_activite_limitee_a_dix(base, horloge):
    for i in range(1, 13):
        creer_compte(base, "etudiant", f"X{i}", id_=100 + i)
        ajouter_presences(base, i, f"2026-12-{i:02d} 08:00:00", 1, {100 + i: "PRESENT"})
    a = service(base).charger().activites
    assert len(a) == 10 and a[0].date == "2026-12-12" and a[-1].date == "2026-12-03"


# ---------- répartitions pour les graphiques ---------------------------------------------------------------------------
def test_etudiants_par_classe(base, horloge):
    assert [(r.libelle, r.valeur) for r in service(base).charger().etudiants_par_classe] == [("M1 isi", 2), ("L3 reseau", 1)]


def test_comptes_supprimes_et_double_groupe(base, horloge):
    base.executescript("INSERT INTO liste VALUES (3,'M1_B',2,1); INSERT INTO appartenance VALUES (10,3);")
    creer_compte(base, "etudiant", "PARTI", statut="SUPPRIME")
    d = service(base).charger()
    assert d.statistiques.etudiants == 3 and [(r.libelle, r.valeur) for r in d.etudiants_par_classe] == [("M1 isi", 2), ("L3 reseau", 1)]


def test_seances_par_jour_complete_a_zero(base, horloge):
    assert [(r.libelle, r.valeur) for r in service(base).charger().seances_par_jour] == [
        ("Dimanche", 3), ("Lundi", 0), ("Mardi", 0), ("Mercredi", 0), ("Jeudi", 0), ("Samedi", 0)]


# ---------- outils ------------------------------------------------------------------------------------------------------------
def test_jour_de_chaque_jour_de_la_semaine():
    assert [jour_de(datetime(2026, 12, d, 12)) for d in range(7, 14)] == ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def test_repository_refuse_une_table_inconnue(bd):
    with pytest.raises(ValueError):
        TableauDeBordRepository(lambda: connecter(chemin(bd))).compter("responsable; DROP TABLE etudiant")


def test_lecture_seule_aucune_ecriture(base, horloge):
    avant = base.execute("PRAGMA data_version").fetchone()[0]
    service(base).charger()
    assert base.execute("PRAGMA data_version").fetchone()[0] == avant


# ---------- contrôleur ------------------------------------------------------------------------------------------------------------
def test_date_en_francais():
    assert date_en_francais(datetime(2026, 12, 11)) == "vendredi 11 décembre 2026"
    assert date_en_francais(datetime(2026, 2, 3)) == "mardi 03 février 2026"
    assert date_en_francais(datetime(2026, 8, 9)) == "dimanche 09 août 2026"


@pytest.mark.parametrize("n,niveau", [(0, "aucun"), (1, "faible"), (3, "faible"), (4, "moyen"), (6, "moyen"), (7, "eleve"), (20, "eleve")])
def test_niveau_de_charge_comme_en_java(n, niveau):
    assert niveau_charge(n) == niveau


def test_controleur_ne_leve_jamais(tmp_path):
    c = TableauDeBordController(TableauDeBordService(TableauDeBordRepository(lambda: connecter(tmp_path / "absente.db"))))
    r = c.charger()
    assert r.donnees is None and r.erreur.startswith("Erreur lors du chargement")


# ---------- vue -------------------------------------------------------------------------------------------------------------------------
def vue(base, naviguer=None, largeur=1280):
    page = FaussePage(largeur)
    v = TableauDeBordView(page, TableauDeBordController(service(base)), naviguer or (lambda c: None))
    return page, v


def test_vue_avec_donnees(base, horloge):
    horloge(datetime(2026, 12, 13, 8, 30))
    ajouter_presences(base, 1, "2026-12-06 08:00:00", 1, {10: "PRESENT", 11: "ABSENT", 12: "PRESENT"})
    _, v = vue(base)
    t = textes(v.racine)
    for attendu in ("dimanche 13 décembre 2026", "Mis à jour à 08:30", "Total étudiants", "Total enseignants", "Total listes", "Total séances",
                    "Taux de présence", "Cours en cours", "Salles libres", "Salles libres (1/2) - 08:30", "Algo (COURS)", "08:00 - 09:30", "Salle B2",
                    "M1 isi", "Alice Durand", "Activité récente", "Pre10 Nom10", "Présent - Algo - 2026-12-06", "Absent - Algo - 2026-12-06",
                    "Accès rapide", "Synchronisation automatique activée", "67%", "A1", "Libre"):
        assert attendu in t, attendu
    valeur = lambda cle: par_cle(v.racine, f"{cle}-valeur").value
    assert [valeur(c) for c in ("carte-etudiants", "carte-enseignants", "carte-listes", "carte-seances", "carte-taux", "carte-cours", "carte-salles")] == ["3", "1", "2", "4", "67%", "1", "1/2"]


def test_vue_sans_donnees_de_presence_ne_fabrique_rien(base, horloge):
    horloge(datetime(2026, 12, 13, 14, 0))
    _, v = vue(base)
    t = textes(v.racine)
    assert par_cle(v.racine, "carte-taux-valeur").value == "—" and "Aucune présence enregistrée" in t
    assert "Aucune activité récente" in t and "Aucun cours en cours actuellement" in t and "0%" not in t


def test_vue_toutes_les_salles_occupees(base, horloge):
    horloge(datetime(2026, 12, 13, 10, 30))
    assert "Toutes les salles sont occupées actuellement" in textes(vue(base)[1].racine)


def test_vue_sans_salle(bd, horloge):
    assert "Aucune salle enregistrée" in textes(vue(bd)[1].racine)


def test_vue_base_vide_etats_vides(bd, horloge):
    t = textes(vue(bd)[1].racine)
    for attendu in ("Aucun étudiant inscrit", "Aucune séance planifiée", "Aucune activité récente", "Aucun cours en cours actuellement"):
        assert attendu in t


def test_vue_erreur_de_base_affichee(tmp_path):
    page = FaussePage()
    v = TableauDeBordView(page, TableauDeBordController(TableauDeBordService(TableauDeBordRepository(lambda: connecter(tmp_path / "x.db")))), lambda c: None)
    t = textes(v.racine)
    assert any(x.startswith("Erreur lors du chargement") for x in t) and "Les statistiques sont indisponibles pour le moment" in t


@pytest.mark.parametrize("largeur", [320, 700, 900, 1280, 1920])
def test_vue_se_construit_a_toutes_les_largeurs(base, horloge, largeur):
    assert vue(base, largeur=largeur)[1].racine is not None


def test_acces_rapide_navigue_vers_la_bonne_section(base, horloge):
    appels = []
    _, v = vue(base, appels.append)
    for _, _, _, cle in ACCES_RAPIDE:
        par_cle(v.racine, f"acces-{cle}").on_click(None)
    assert appels == ["etudiants", "emplois_du_temps", "listes", "enseignants", "rapports"]


# ---------- actualisation automatique -------------------------------------------------------------------------------------------------
def test_actualisation_demarre_et_s_arrete_avec_l_ecran(base, horloge):
    page, v = vue(base)
    v._demarrer()
    assert v._actif and page.tache.coro_fn == v._boucle and not page.tache.annulee
    tache = page.tache
    v._arreter()
    assert not v._actif and tache.annulee and v._tache is None


def test_boucle_actualise_apres_chaque_intervalle_puis_s_arrete(base, horloge, monkeypatch):
    page, v = vue(base)
    monkeypatch.setattr(vue_mod, "INTERVALLE_ACTUALISATION_S", 0)
    v._actif = True
    chargements = []
    original = v._controller.charger
    v._controller.charger = lambda: (chargements.append(1), original())[1]

    async def scenario():
        tache = asyncio.create_task(v._boucle())
        while len(chargements) < 3:
            await asyncio.sleep(0)
        v._actif = False
        await tache
    asyncio.run(scenario())
    assert len(chargements) >= 3 and page.nb_updates >= 2      # le dernier chargement est ignoré : l'écran était déjà quitté


def test_donnees_rechargees_a_chaque_actualisation(base, horloge):
    page, v = vue(base)
    assert par_cle(v.racine, "carte-etudiants-valeur").value == "3"
    creer_compte(base, "etudiant", "M13")
    v._actif = True
    asyncio.run(v._actualiser())
    assert par_cle(v.racine, "carte-etudiants-valeur").value == "4"

"""Écran « fiche de présence » : tableau, pastilles P/R/A, correction, historique, export."""
import flet as ft
import pytest

from app_enseignant.views.fiche_presence_view import FichePresenceView, creer_fiche_presence
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from tests.outils_ui import FaussePage, texte_bandeau


def parcourir(ctrl, visite=None):
    visite = [] if visite is None else visite
    visite.append(ctrl)
    for nom in ("controls", "content", "actions", "title"):
        enfant = getattr(ctrl, nom, None)
        for e in (enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []):
            parcourir(e, visite)
    return visite


def textes(ctrl):
    return [c.value for c in parcourir(ctrl) if isinstance(c, ft.Text)]


def par_cle(ctrl, cle):
    return next((c for c in parcourir(ctrl) if getattr(c, "key", None) is not None
                 and getattr(c.key, "value", c.key) == cle), None)


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
            (1,'MEKEMECHE','Aya','a@x.dz','a_1','h'),(2,'C','D','c@x.dz','c_2','h');
        INSERT INTO etudiant VALUES (10,'0011537211','BENALI','Sara',1,1),
            (11,'0008737525','AMRANI','Omar',1,1),(12,'0000000012','ZIANI','Lina',1,1);
        INSERT INTO liste VALUES (1,'M1 ISI G1',1,1), (2,'AUTRE',1,1);
        INSERT INTO liste_etudiant VALUES (1,10),(1,11),(1,12);
        INSERT INTO seance VALUES (1,'Lundi','08:00','09:30',1,1,1,1,1),(2,'Mardi','08:00','09:30',2,1,1,1,2);
        INSERT INTO rapport(id,nom,date_saisie,statut,seance_id,matiere_id,liste_id) VALUES
            (1,'R1','2026-10-05 08:01:00','SAISI_SEMAINE',1,1,1),
            (2,'R2','2026-10-12 08:02:00','SAISI_SEMAINE',1,1,1);
        INSERT INTO presence VALUES (1,10,'present'),(1,11,'absent'),(2,10,'retard'),(2,11,'present');
        INSERT INTO presence_detail(rapport_id,etudiant_id,minutes_retard,heure_badge) VALUES (2,10,12,'2026-10-12 08:12:00');
    """)
    cx.commit()
    cx.close()
    return chemin


def vue(id_seance=1, id_enseignant=1, retour=None, largeur=1280):
    page = FaussePage(largeur)
    return page, FichePresenceView(page, id_seance, id_enseignant, retour)


def test_affiche_le_tableau(base):
    page, v = vue()
    contenu = textes(v.racine)
    assert "Algo • COUR" in contenu
    assert any("M1 ISI G1" in t and "Salle B2" in t for t in contenu)
    assert par_cle(v.racine, "tableau-fiche") is not None
    assert "05/10" in contenu and "12/10" in contenu and "2026" in contenu
    assert "AMRANI Omar" in contenu and "BENALI Sara" in contenu and "ZIANI Lina" in contenu
    assert "étudiant(s) trouvé(s)" not in " ".join(contenu)       # plus de compteur
    assert "Cliquez sur une pastille pour corriger." not in contenu   # ni de légende
    assert "Mon emploi du temps" not in contenu


def test_pastilles_et_totaux(base):
    page, v = vue()
    assert "12 min" in textes(par_cle(v.racine, "cellule-10-2"))      # retard de 12 minutes
    assert "R" in textes(par_cle(v.racine, "cellule-10-2"))
    assert "P" in textes(par_cle(v.racine, "cellule-10-1"))
    assert "A" in textes(par_cle(v.racine, "cellule-11-1"))
    assert "A" in textes(par_cle(v.racine, "cellule-12-1"))           # sans ligne : affiché absent
    assert textes(par_cle(v.racine, "totaux-10")) == ["1", "1", "0", "100 %"]
    assert textes(par_cle(v.racine, "totaux-12")) == ["0", "0", "2", "0 %"]


def test_etudiants_triees_par_nom(base):
    page, v = vue()
    noms = [t for t in textes(v.racine) if t in ("AMRANI Omar", "BENALI Sara", "ZIANI Lina")]
    assert noms == ["AMRANI Omar", "BENALI Sara", "ZIANI Lina"]


def test_recherche(base):
    page, v = vue()
    v.recherche.value = "ziani"
    v._actualiser_tableau()
    assert par_cle(v.racine, "etudiant-12") is not None and par_cle(v.racine, "etudiant-10") is None
    v.recherche.value = "zzz"
    v._actualiser_tableau()
    assert "Aucun étudiant trouvé." in textes(v.racine)


def test_clic_sur_une_pastille_ouvre_la_correction(base):
    page, v = vue()
    par_cle(v.racine, "cellule-11-1").on_click(None)
    assert page.dialogue is not None
    contenu = textes(page.dialogue)
    assert "Modifier la présence" in contenu and "AMRANI Omar" in contenu
    assert "Actuellement : Absent" in contenu
    assert par_cle(page.dialogue, "choix-present") is not None
    assert v.champ_minutes.visible is False


def test_corriger_absent_en_present_est_journalise(base):
    page, v = vue()
    par_cle(v.racine, "cellule-11-1").on_click(None)
    par_cle(page.dialogue, "choix-present").on_click(None)
    v.champ_motif.value = "A badgé en retard"
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)
    assert page.dialogue is None
    assert "P" in textes(par_cle(v.racine, "cellule-11-1"))
    assert "modifiée" in texte_bandeau(v.bandeau)
    assert textes(par_cle(v.racine, "totaux-11")) == ["2", "0", "0", "100 %"]
    journal = v.controller.charger_journal(1)
    assert len(journal) == 1 and journal[0].nouveau_statut == "present" and journal[0].motif == "A badgé en retard"


def test_retard_exige_des_minutes(base):
    page, v = vue()
    par_cle(v.racine, "cellule-11-1").on_click(None)
    par_cle(page.dialogue, "choix-retard").on_click(None)
    assert v.champ_minutes.visible is True
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)
    assert page.dialogue is not None and v.texte_erreur.visible
    v.champ_minutes.value = "0"
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)
    assert page.dialogue is not None and v.texte_erreur.visible        # refusé par le service (1 à 600)
    v.champ_minutes.value = "7"
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)
    assert page.dialogue is None
    assert "7 min" in textes(par_cle(v.racine, "cellule-11-1"))


def test_sans_changement_aucune_ecriture(base):
    page, v = vue()
    par_cle(v.racine, "cellule-11-1").on_click(None)
    par_cle(page.dialogue, "enregistrer-modification").on_click(None)   # même statut
    assert "Aucun changement" in texte_bandeau(v.bandeau)
    assert v.controller.charger_journal(1) == ()


def test_annuler_ferme_sans_modifier(base):
    page, v = vue()
    par_cle(v.racine, "cellule-11-1").on_click(None)
    par_cle(page.dialogue, "annuler-modification").on_click(None)
    assert page.dialogue is None and v.controller.charger_journal(1) == ()


def test_historique(base):
    page, v = vue()
    par_cle(v.racine, "historique").on_click(None)
    assert "Aucune modification enregistrée." in textes(page.dialogue)
    page.pop_dialog()
    v.controller.modifier_presence(1, 1, 11, "retard", 5, "test")
    par_cle(v.racine, "historique").on_click(None)
    contenu = textes(page.dialogue)
    assert "AMRANI Omar  •  séance du 05/10/2026" in contenu
    assert "Absent  →  Retard (5 min)" in contenu


def test_seance_du_jour_demande_confirmation(base):
    page, v = vue()
    nb = len(v.fiche.colonnes)
    par_cle(v.racine, "ajouter-seance-du-jour").on_click(None)
    assert page.dialogue is not None
    assert len(v.fiche.colonnes) == nb                                   # rien n'est écrit avant OK
    v._ajouter_seance_du_jour()
    assert len(v.fiche.colonnes) == nb + 1
    assert "disponible" in texte_bandeau(v.bandeau)
    assert "A" in textes(par_cle(v.racine, f"cellule-10-{v.fiche.colonnes[-1].rapport_id}"))


def test_export_toute_la_fiche_meme_avec_recherche(base):
    page, v = vue()
    v.recherche.value = "ziani"
    v._actualiser_tableau()
    par_cle(v.racine, "export-excel").on_click(None)
    assert page.tache is not None


def test_fiche_d_une_autre_enseignante_refusee(base):
    page, v = vue(id_seance=2, id_enseignant=1)
    assert v.fiche is None
    assert "Fiche indisponible" in textes(v.racine)


def test_bouton_retour(base):
    appels = []
    page, v = vue(retour=lambda: appels.append(1))
    par_cle(v.racine, "retour-fiche").on_click(None)
    assert appels == [1]
    page2, v2 = vue()
    assert par_cle(v2.racine, "retour-fiche") is None


def test_groupe_sans_date(base):
    cx = connecter(base)
    cx.execute("DELETE FROM rapport"); cx.commit(); cx.close()
    page, v = vue()
    assert "Aucune séance n'a encore eu lieu." in textes(v.racine)
    assert par_cle(v.racine, "ajouter-seance-du-jour") is not None


def test_mobile_noms_plus_etroits(base):
    page, v = vue(largeur=500)
    assert par_cle(v.racine, "etudiant-10").width == 160
    page, v = vue(largeur=1400)
    assert par_cle(v.racine, "etudiant-10").width == 230


def test_creer_fiche_presence_retourne_un_controle(base):
    assert isinstance(creer_fiche_presence(FaussePage(), 1, 1), ft.Control)


def test_peu_de_dates_totaux_colles_beaucoup_de_dates_defilement(base):
    page, v = vue(largeur=1400)
    assert par_cle(v.racine, "dates-fiche").expand in (None, False)       # 2 dates : pas d'étirement
    assert v._dates_tiennent(2, 230) and not v._dates_tiennent(30, 230)
    assert not v._dates_tiennent(8, 160) or v.page.width >= 500
    page, v = vue(largeur=500)
    assert not v._dates_tiennent(10, 160)


def test_un_seul_en_tete_titre_recherche_et_boutons(base):
    page, v = vue(largeur=1400)
    entete = par_cle(v.racine, "titre-fiche")
    assert isinstance(entete, ft.Row)
    for cle in ("recherche-fiche", "historique", "export-excel", "export-pdf", "ajouter-seance-du-jour"):
        assert par_cle(entete, cle) is not None
    ordre = [c.key for c in parcourir(entete) if getattr(c, "key", None) in
             ("recherche-fiche", "historique", "export-excel", "export-pdf", "ajouter-seance-du-jour")]
    assert ordre == ["recherche-fiche", "historique", "export-excel", "export-pdf", "ajouter-seance-du-jour"]
    assert par_cle(entete, "ajouter-seance-du-jour").tooltip == "Ajouter la séance d'aujourd'hui"
    assert par_cle(entete, "ajouter-seance-du-jour").icon == ft.Icons.ADD   # icône seule, sans texte


def test_ecran_etroit_deux_lignes(base):
    page, v = vue(largeur=500)
    entete = par_cle(v.racine, "titre-fiche")
    assert isinstance(entete, ft.Column) and len(entete.controls) == 2
    assert par_cle(entete.controls[1], "recherche-fiche") is not None
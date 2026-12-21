"""UC24 à UC27 : niveaux, spécialités, salles, points de contrôle (services, traçabilité, écrans)."""
import pytest

from app_admin.contexte import ContexteAdmin
from app_admin.services.communs import ErreurMetier
from app_admin.services.referentiel_service import ReferentielService
from app_admin.services.salle_service import SalleService
from app_admin.views.ecran_liste import MessageDialogue
from app_admin.views.organisation import _referentiel, liste_points, liste_salles
from commun.repositories.referentiel_repository import ReferentielRepository
from commun.repositories.salle_repository import SalleRepository
from tests.outils_admin import ADMIN, actions, fabrique
from tests.outils_ui import FaussePage, texte_bandeau


@pytest.fixture
def niveaux(jeu):
    return ReferentielService("niveau", ReferentielRepository("niveau", fabrique(jeu)))


@pytest.fixture
def salles(jeu):
    return SalleService(SalleRepository(fabrique(jeu)))


# ---------- niveaux et spécialités ------------------------------------------------------------
def test_niveaux_crud_et_trace(niveaux, jeu):
    assert [(n["nom"], n["groupes"], n["etudiants"]) for n in niveaux.lister()] == [("L3", 0, 0), ("M1", 1, 2)]
    niveaux.creer(ADMIN, "  M2 ")
    with pytest.raises(ErreurMetier, match="déjà utilisé"):
        niveaux.creer(ADMIN, "m2")
    with pytest.raises(ErreurMetier, match="Saisissez"):
        niveaux.creer(ADMIN, "  ")
    id_m2 = next(n["id"] for n in niveaux.lister() if n["nom"] == "M2")
    niveaux.modifier(ADMIN, id_m2, "D1")
    niveaux.supprimer(ADMIN, id_m2, "D1")
    assert actions(jeu) == [("création : niveau", "M2"), ("modification : niveau", "M2 -> D1"), ("suppression : niveau", "D1")]


def test_niveau_utilise_non_supprimable(niveaux, jeu):
    with pytest.raises(ErreurMetier, match="1 groupe.*2 étudiant"):
        niveaux.supprimer(ADMIN, 2, "M1")
    assert jeu.execute("SELECT COUNT(*) FROM niveau WHERE idniveau=2").fetchone()[0] == 1


def test_import_niveaux(niveaux, jeu):
    apercu = niveaux.analyser([{"nom": "L1"}, {"nom": "M1"}, {"nom": ""}, {"nom": "l1"}, {"nom": "D2"}])
    assert [v["nom"] for v in apercu.valides] == ["L1", "D2"]
    assert apercu.erreurs == ["Ligne 4 : nom vide."]
    assert apercu.ignorees == ["Ligne 3 : « M1 » existe déjà.", "Ligne 5 : « l1 » existe déjà."]
    assert niveaux.importer(ADMIN, apercu) == "2 ligne(s) importée(s)."
    assert actions(jeu)[-1][0] == "import : niveau"


def test_specialites(jeu):
    s = ReferentielService("specialite", ReferentielRepository("specialite", fabrique(jeu)))
    s.creer(ADMIN, "Réseaux et sécurité")
    with pytest.raises(ErreurMetier, match="la spécialité « isi »"):
        s.supprimer(ADMIN, 1, "isi")
    assert "Réseaux et sécurité" in [x["nom"] for x in s.lister("sécu")]


def test_table_non_autorisee():
    with pytest.raises(ValueError):
        ReferentielRepository("etudiant")


# ---------- salles et points --------------------------------------------------------------------
def test_point_cle_et_verification(salles, jeu):
    message, cle = salles.creer_point(ADMIN, " pc-a1 ", "Porte principale")
    assert "PC-A1" in message and len(cle) >= 30
    assert cle not in jeu.execute("SELECT cleauthentification FROM pointcontrole").fetchone()[0]       # jamais la clé en clair
    assert salles.verifier_point("PC-A1", cle) and not salles.verifier_point("PC-A1", "mauvaise") and not salles.verifier_point("PC-X", cle)
    id_p = salles.lister_points()[0]["id"]
    salles.changer_etat_point(ADMIN, id_p, False)
    assert not salles.verifier_point("PC-A1", cle)                    # ES-06 / UC25 A4 : point désactivé
    salles.changer_etat_point(ADMIN, id_p, True)
    nouvelle = salles.nouvelle_cle(ADMIN, id_p)
    assert salles.verifier_point("PC-A1", nouvelle) and not salles.verifier_point("PC-A1", cle)
    with pytest.raises(ErreurMetier, match="déjà utilisé"):
        salles.creer_point(ADMIN, "pc-a1")
    with pytest.raises(ErreurMetier, match="sans espace"):
        salles.creer_point(ADMIN, "PC A2")
    assert [a[0].split(" : ")[0] for a in actions(jeu)] == ["création", "désactivation", "activation", "nouvelle clé"]


def test_salle_avec_points(salles, jeu):
    salles.creer_point(ADMIN, "PC-1")
    salles.creer_point(ADMIN, "PC-2")
    p1, p2 = [p["id"] for p in salles.lister_points()]
    salles.enregistrer_salle(ADMIN, None, "Amphi A", "AMPHITHEATRE", [p1, p2])
    amphi = next(s for s in salles.lister_salles() if s["nom"] == "Amphi A")
    assert (amphi["type_libelle"], amphi["points"], sorted(amphi["points_ids"])) == ("Amphithéâtre", "PC-1, PC-2", sorted([p1, p2]))
    with pytest.raises(ErreurMetier, match="« PC-1 » est déjà associé à une autre salle"):
        salles.enregistrer_salle(ADMIN, 1, "M1", "TD", [p1])                  # UC24 A3
    assert salles.points_disponibles(1) == [] and len(salles.points_disponibles(amphi["id"])) == 2
    with pytest.raises(ErreurMetier, match="associé à une salle"):
        salles.supprimer_point(ADMIN, p1, "PC-1")                          # UC25 A3
    salles.enregistrer_salle(ADMIN, amphi["id"], "Amphi A", "AMPHITHEATRE", [p2])   # retirer PC-1
    salles.supprimer_point(ADMIN, p1, "PC-1")
    with pytest.raises(ErreurMetier, match="déjà utilisé"):
        salles.enregistrer_salle(ADMIN, None, "amphi a", "TD", [])
    with pytest.raises(ErreurMetier, match="Type de salle inconnu"):
        salles.enregistrer_salle(ADMIN, None, "B", "Cuisine", [])
    with pytest.raises(ErreurMetier, match="obligatoire"):
        salles.enregistrer_salle(ADMIN, None, "", "", [])
    salles.supprimer_salle(ADMIN, amphi["id"], "Amphi A")
    assert salles.lister_points()[0]["salle"] == "—"                     # point libéré
    assert "Amphi A (AMPHITHEATRE) ; points : PC-1, PC-2" in [a[1] for a in actions(jeu)]


def test_salle_utilisee_dans_l_emploi_du_temps(salles):
    with pytest.raises(ErreurMetier, match=r"1 séance\(s\) : 04/01/2027 08:00-09:30 Algo \(M1_ISI\)"):
        salles.supprimer_salle(ADMIN, 1, "M1")                             # UC24 A2


def test_salle_ou_point_deja_au_journal_non_supprimable(salles, jeu):
    """Le journal des accès est immuable et désigne la salle et le point : message clair au lieu d'une erreur SQL."""
    jeu.executescript("""INSERT INTO salle VALUES (2,'S2','TP'); INSERT INTO pointcontrole VALUES (7,'PC-7',NULL,'ACTIF','x',NULL);
        INSERT INTO tentativeacces(uid,dateheure,decision,motif,idsalle,idpoint) VALUES ('A','2027-01-04 08:00:00','REFUSE','CARTE_INVALIDE',2,7);""")
    with pytest.raises(ErreurMetier, match="journal des accès"):
        salles.supprimer_salle(ADMIN, 2, "S2")
    with pytest.raises(ErreurMetier, match="Désactivez-le"):
        salles.supprimer_point(ADMIN, 7, "PC-7")


# ---------- écrans ------------------------------------------------------------------------------
def ecran_niveaux(jeu, page):
    s = ReferentielService("niveau", ReferentielRepository("niveau", fabrique(jeu)))
    touches = []
    return _referentiel(page, ContexteAdmin(ADMIN, lambda: touches.append(1)), "niveau", "Niveaux", True, s), touches


def test_ecran_liste_recherche_formulaire_suppression(jeu):
    page = FaussePage()
    e, touches = ecran_niveaux(jeu, page)
    e.construire()
    assert [l["nom"] for l in e.lignes] == ["L3", "M1"] and e.compteur.value == "2 résultats"
    e.recherche.value = "m"
    e.actualiser()
    assert [l["nom"] for l in e.lignes] == ["M1"]
    f = e.ouvrir_formulaire()
    f.controles["nom"].value = "M1"
    assert not f.enregistrer() and "déjà utilisé" in texte_bandeau(f.bandeau) and page.dialogue is f.dialogue
    f.controles["nom"].value = "M2"
    assert f.enregistrer() and page.dialogue is None and texte_bandeau(e.bandeau) == "« M2 » ajouté(e)."
    assert [l["nom"] for l in e.lignes] == ["M1", "M2"]
    e.supprimer(next(l for l in e.lignes if l["nom"] == "M1"))
    page.dialogue.actions[1].on_click(None)                         # confirmer
    assert "Suppression impossible" in texte_bandeau(e.bandeau)
    assert touches                                                  # chaque action repousse l'expiration de session


def test_ecran_export_et_import(jeu):
    page = FaussePage()
    e, _ = ecran_niveaux(jeu, page)
    nom, contenu = e.fichier_export("excel")
    assert nom.startswith("niveaux_") and nom.endswith(".xlsx") and contenu[:2] == b"PK"
    assert e.fichier_export("pdf")[1].startswith(b"%PDF")
    e.recherche.value = "introuvable"
    e.actualiser()
    assert e.fichier_export("pdf") is None                          # UC04 A1 : rien à exporter
    apercu = e.analyser_fichier("n.csv", "nom\nL1\nM1\n".encode())
    e.afficher_apercu(apercu)
    page.dialogue.actions[1].on_click(None)
    assert texte_bandeau(e.bandeau) == "1 ligne(s) importée(s)."


def test_ecran_points_affiche_la_cle_une_fois(jeu):
    page = FaussePage()
    e = liste_points(page, ContexteAdmin(ADMIN), SalleService(SalleRepository(fabrique(jeu))))
    f = e.ouvrir_formulaire()
    f.controles["identifiant"].value, f.controles["description"].value = "PC-9", ""
    assert f.enregistrer()
    assert "Clé de l'équipement" in page.dialogue.content.value
    assert [l["etat"] for l in e.lignes] == ["Actif"]


def test_ecran_salles_cases_points(jeu):
    s = SalleService(SalleRepository(fabrique(jeu)))
    s.creer_point(ADMIN, "PC-1")
    page = FaussePage()
    e = liste_salles(page, ContexteAdmin(ADMIN), s)
    f = e.ouvrir_formulaire()
    f.controles["nom"].value, f.controles["type"].value = "TP 3", "TP"
    f.controles["points_ids"].controls[0].value = True
    assert f.enregistrer()
    ligne = next(l for l in e.lignes if l["nom"] == "TP 3")
    assert ligne["points"] == "PC-1"
    f = e.ouvrir_formulaire(ligne)
    assert f.controles["points_ids"].controls[0].value is True            # pré-coché en modification

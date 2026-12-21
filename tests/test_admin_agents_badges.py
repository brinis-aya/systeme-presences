"""UC21 agents de service (+ import), UC22 badges, UC23 badge perdu ; RG-01."""
import pytest

from app_admin.contexte import ContexteAdmin
from app_admin.services.agent_service import AgentService, normaliser_uid
from app_admin.services.communs import ErreurMetier
from app_admin.views.agents_badges import liste_agents, liste_badges
from commun.repositories.agent_repository import AgentRepository
from tests.outils_admin import ADMIN, actions, fabrique
from tests.outils_ui import FaussePage, texte_bandeau


@pytest.fixture
def s(jeu):
    return AgentService(AgentRepository(fabrique(jeu)))


def personne(s, nom):
    return next(p for p in s.personnes() if p["personne"] == nom)


def test_agents_crud(s, jeu):
    s.enregistrer_agent(ADMIN, None, {"nom": "Haddad", "prenom": "Omar", "telephone": "0550 12 34 56"})
    with pytest.raises(ErreurMetier, match="déjà enregistré"):
        s.enregistrer_agent(ADMIN, None, {"nom": "haddad", "prenom": "OMAR", "telephone": "0550 12 34 56"})
    with pytest.raises(ErreurMetier, match="Prénom"):
        s.enregistrer_agent(ADMIN, None, {"nom": "X", "prenom": ""})
    with pytest.raises(ErreurMetier, match="Téléphone invalide"):
        s.enregistrer_agent(ADMIN, None, {"nom": "X", "prenom": "Y", "telephone": "abc"})
    agent = s.lister_agents()[0]
    s.enregistrer_agent(ADMIN, agent["id"], {"nom": "Haddad", "prenom": "Omar", "telephone": ""})
    assert s.lister_agents("omar")[0]["badge"] == "—"
    s.supprimer_agent(ADMIN, agent["id"], "Omar Haddad")
    with pytest.raises(ErreurMetier, match="n'existe plus"):                       # UC21 A2
        s.supprimer_agent(ADMIN, agent["id"], "Omar Haddad")
    assert [x[0].split(" : ")[0] for x in actions(jeu)] == ["création", "modification", "suppression"]


def test_import_agents(s, jeu):
    s.enregistrer_agent(ADMIN, None, {"nom": "Haddad", "prenom": "Omar", "telephone": ""})
    apercu = s.analyser_import([
        {"nom": "Saidi", "prenom": "Nadia", "telephone": "0661000000", "uid": "04:a2:1b:9c"},
        {"nom": "Haddad", "prenom": "Omar", "telephone": ""},              # déjà enregistré
        {"nom": "Saidi", "prenom": "Nadia", "telephone": "0661000000"},                    # doublon dans le fichier
        {"nom": "", "prenom": "Sans nom"},
        {"nom": "Brahim", "prenom": "Ali", "uid": "04A21B9C"},                             # UID déjà pris dans le fichier
        {"nom": "Kaddour", "prenom": "Ali", "uid": "zz"},
    ])
    assert [v["nom"] for v in apercu.valides] == ["Saidi"] and apercu.valides[0]["uid"] == "04A21B9C"
    assert len(apercu.ignorees) == 2 and len(apercu.erreurs) == 3
    assert s.importer(ADMIN, apercu) == "1 agent(s) importé(s)."
    assert personne(s, "Nadia Saidi")["badge"] == "04A21B9C"
    assert actions(jeu)[-1][0] == "import : agent"


def test_normaliser_uid():
    assert normaliser_uid(" 04:a2-1b 9C ") == "04A21B9C" and normaliser_uid(None) == ""


def test_associer_badge_rg01(s, jeu):
    assert s.associer(ADMIN, "etudiant", 10, "P1 N1", "aa:bb:cc:dd") == "Badge AABBCCDD associé à P1 N1 et activé."
    with pytest.raises(ErreurMetier, match="déjà associé à P1 N1"):                  # UC22 A1
        s.associer(ADMIN, "enseignant", 1, "B A", "AABBCCDD")
    with pytest.raises(ErreurMetier, match="déjà le badge actif"):
        s.associer(ADMIN, "etudiant", 10, "P1 N1", "AABBCCDD")
    with pytest.raises(ErreurMetier, match="UID invalide"):
        s.associer(ADMIN, "etudiant", 10, "P1 N1", "XYZ")
    with pytest.raises(ErreurMetier, match="Saisissez"):
        s.associer(ADMIN, "etudiant", 10, "P1 N1", " ")
    s.associer(ADMIN, "etudiant", 10, "P1 N1", "11223344")                    # remplacement direct
    lignes = jeu.execute("SELECT uid, statut FROM badge ORDER BY idbadge").fetchall()
    assert [tuple(l) for l in lignes] == [("AABBCCDD", "DESACTIVE"), ("11223344", "ACTIF")]
    assert personne(s, "P1 N1")["anciens"] == "AABBCCDD"
    with pytest.raises(ErreurMetier, match="désactivez d'abord"):                   # conflit 10
        s.associer(ADMIN, "etudiant", 10, "P1 N1", "AABBCCDD")


def test_badge_perdu_uc23(s, jeu):
    s.associer(ADMIN, "enseignant", 1, "B A", "AABBCCDD")
    assert "Carte désactivée" in s.declarer_perdu(ADMIN, 1, "B A")
    assert personne(s, "B A")["actif"] is False
    with pytest.raises(ErreurMetier, match="pas de badge actif"):
        s.declarer_perdu(ADMIN, 1, "B A")
    with pytest.raises(ErreurMetier, match="même s'il est désactivé"):              # jamais pour quelqu'un d'autre
        s.associer(ADMIN, "etudiant", 11, "P2 N2", "AABBCCDD")
    s.associer(ADMIN, "enseignant", 1, "B A", "AABBCCDD")                       # badge retrouvé : réactivé pour la même personne
    assert personne(s, "B A")["badge"] == "AABBCCDD"
    s.declarer_perdu(ADMIN, 1, "B A")
    s.associer(ADMIN, "enseignant", 1, "B A", "55667788")                       # nouveau badge (UC23 étape 5)
    assert [a[0] for a in actions(jeu)] == ["association : badge", "désactivation : badge"] * 2 + ["association : badge"]


def test_agent_supprime_garde_personne_et_badge_desactive(s, jeu):
    s.enregistrer_agent(ADMIN, None, {"nom": "Haddad", "prenom": "Omar"})
    id_ = s.lister_agents()[0]["id"]
    s.associer(ADMIN, "agent", id_, "Omar Haddad", "AABBCCDD")
    s.supprimer_agent(ADMIN, id_, "Omar Haddad")
    assert s.lister_agents() == [] and jeu.execute("SELECT statut FROM badge WHERE idpersonne = ?", (id_,)).fetchone()[0] == "DESACTIVE"
    with pytest.raises(ErreurMetier, match="Omar Haddad"):
        s.associer(ADMIN, "etudiant", 10, "P1 N1", "AABBCCDD")


def test_filtres_personnes(s):
    s.associer(ADMIN, "etudiant", 10, "P1 N1", "AABBCCDD")
    assert {p["type"] for p in s.personnes()} == {"etudiant", "enseignant"}
    assert [p["personne"] for p in s.personnes(etat="avec")] == ["P1 N1"]
    assert len(s.personnes(etat="sans")) == 2 and len(s.personnes(type_="enseignant")) == 1
    assert [p["personne"] for p in s.personnes("aabb")] == ["P1 N1"]


def test_ecran_badges(s, jeu):
    page = FaussePage()
    e = liste_badges(page, ContexteAdmin(ADMIN), s)
    ligne = next(l for l in e.lignes if l["personne"] == "P1 N1")
    f = e.ouvrir_formulaire(ligne)
    f.controles["uid"].value = "AABBCCDD"
    assert f.enregistrer() and "associé à P1 N1" in texte_bandeau(e.bandeau)
    ligne = next(l for l in e.lignes if l["personne"] == "P1 N1")
    action = next(a for a in e.config.actions if a.visible(ligne))
    e.lancer_action(action, ligne)
    page.dialogue.actions[1].on_click(None)
    assert "désactivé" in texte_bandeau(e.bandeau)


def test_ecran_agents_import(s):
    page = FaussePage()
    e = liste_agents(page, ContexteAdmin(ADMIN), s)
    apercu = e.analyser_fichier("agents.csv", "Nom;Prénom;Téléphone\nSaidi;Nadia;0661000000\n".encode("cp1252"))
    e.afficher_apercu(apercu)
    page.dialogue.actions[1].on_click(None)
    assert texte_bandeau(e.bandeau) == "1 agent(s) importé(s)." and e.lignes[0]["telephone"] == "0661000000"

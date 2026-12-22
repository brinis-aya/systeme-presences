"""UC20 : comptes étudiants, enseignants, responsables ; suppression qui conserve l'historique."""
import re

import pytest

from app_admin.contexte import ContexteAdmin
from app_admin.services.communs import ErreurMetier
from app_admin.services.utilisateur_service import UtilisateurService
from app_admin.views.utilisateurs import EcranUtilisateurs
from app_responsable.services.authentification_service import AuthentificationService
from commun.repositories.responsable_repository import ResponsableRepository
from commun.repositories.utilisateur_repository import UtilisateurRepository
from commun.utils.securite import hacher_mot_de_passe, verifier_mot_de_passe
from tests.outils_admin import ADMIN, actions, fabrique
from tests.outils_ui import FaussePage, texte_bandeau

ETUDIANT = {"matricule": "0012345678", "nom": "Benali", "prenom": "Amine", "email": "A.Benali@x.dz", "groupe_id": "1"}


@pytest.fixture
def s(jeu):
    return UtilisateurService(UtilisateurRepository(fabrique(jeu)), hacher=lambda m: hacher_mot_de_passe(m, iterations=1000))


def provisoire(message):
    return re.search(r"Mot de passe provisoire : (\S+)", message).group(1)


# ---------- étudiants ------------------------------------------------------------------------------
def test_creer_etudiant_avec_groupe_et_compte(s, jeu):
    message = s.enregistrer_etudiant(ADMIN, None, ETUDIANT)
    mdp = provisoire(message)
    assert "identifiant : 0012345678" in message and len(mdp) == 10
    e = next(x for x in s.lister_etudiants("Benali"))
    assert (e["niveau"], e["specialite"], e["groupes"], e["email"], e["compte"]) == ("M1", "isi", "M1_ISI", "a.benali@x.dz", "Oui")
    stocke = jeu.execute("SELECT motdepassehash FROM utilisateur WHERE idpersonne = ?", (e["id"],)).fetchone()[0]
    assert mdp not in stocke and verifier_mot_de_passe(mdp, stocke)
    assert actions(jeu) == [("création : étudiant", "0012345678 – Amine Benali")]


@pytest.mark.parametrize("changement,erreur", [
    ({"matricule": "0011537211"}, "déjà utilisé"),
    ({"nom": " "}, "Nom"),
    ({"groupe_id": ""}, "Groupe"),                 # RG-12
    ({"groupe_id": "99"}, "n'existe plus"),
    ({"email": ""}, "E-mail"),                     # conflit 14
    ({"email": "P1@x.dz"}, "P1@x.dz|p1@x.dz est déjà"),
    ({"matricule": "admin"}, "déjà utilisé"),      # identifiant d'un autre rôle
    ({"matricule": "12 34"}, "Matricule invalide"),
])
def test_etudiant_refuse(s, changement, erreur):
    with pytest.raises(ErreurMetier, match=erreur):
        s.enregistrer_etudiant(ADMIN, None, ETUDIANT | changement)


def test_changer_de_groupe_garde_les_groupes_de_la_meme_classe(s, jeu):
    jeu.executescript("INSERT INTO liste VALUES (2,'M1_ISI_B',2,1),(3,'L3_ISI',1,1);")
    p1 = {"matricule": "0011537211", "nom": "N1", "prenom": "P1", "email": "p1@x.dz"}
    s.enregistrer_etudiant(ADMIN, 10, p1 | {"groupe_id": "2"})
    e = s.lister_etudiants("0011537211")
    assert len(e) == 1 and (e[0]["groupes"], e[0]["niveau"]) == ("M1_ISI, M1_ISI_B", "M1")          # deux groupes, une seule ligne
    s.enregistrer_etudiant(ADMIN, 10, p1 | {"groupe_id": "3"})
    e = s.lister_etudiants("0011537211")[0]
    assert (e["groupes"], e["niveau"]) == ("L3_ISI", "L3")                                             # conflit 11 : une seule classe


def test_supprimer_etudiant_conserve_tout(s, jeu):
    jeu.execute("INSERT INTO badge(uid, dateattribution, statut, idpersonne) VALUES ('AA', '2026-01-01', 'ACTIF', 10)")
    jeu.commit()
    assert "historique conservé" in s.supprimer(ADMIN, "étudiant", 10, "P1 N1")
    assert [e["id"] for e in s.lister_etudiants()] == [11]
    assert jeu.execute("SELECT statut FROM utilisateur WHERE idpersonne = 10").fetchone()[0] == "SUPPRIME"
    assert jeu.execute("SELECT COUNT(*) FROM presence WHERE idetudiant = 10").fetchone()[0] == 1
    assert jeu.execute("SELECT statut, datedesactivation IS NOT NULL FROM badge").fetchone()[:] == ("DESACTIVE", 1)
    with pytest.raises(ErreurMetier, match="compte supprimé"):
        s.enregistrer_etudiant(ADMIN, None, ETUDIANT | {"matricule": "0011537211"})


def test_filtres_etudiants(s):
    assert len(s.lister_etudiants(niveau_id="2")) == 2 and s.lister_etudiants(niveau_id="1") == []
    assert len(s.lister_etudiants(groupe_id="1")) == 2 and len(s.lister_etudiants("N1 P1")) == 0
    assert [e["matricule"] for e in s.lister_etudiants("P2 N2")] == ["0008737525"]


# ---------- enseignants ---------------------------------------------------------------------------------
def test_enseignant_creation_modification_unicite(s, jeu):
    message = s.enregistrer_enseignant(ADMIN, None, {"nom": "Kaci", "prenom": "Sara", "email": "S.Kaci@Univ.dz", "username": "SKaci"})
    assert "Identifiant : skaci" in message
    assert tuple(jeu.execute("SELECT email, login FROM personne JOIN utilisateur USING(idpersonne) WHERE nom = 'Kaci'").fetchone()) == ("s.kaci@univ.dz", "skaci")
    with pytest.raises(ErreurMetier, match="L'adresse e-mail"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "a@x.dz", "username": "autre"})
    with pytest.raises(ErreurMetier, match="L'identifiant « a_1 »"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "z@x.dz", "username": "A_1"})
    with pytest.raises(ErreurMetier, match="e-mail invalide"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "pas-un-mail", "username": "xyz"})
    s.enregistrer_enseignant(ADMIN, 1, {"nom": "A", "prenom": "Bob", "email": "a@x.dz", "username": "a_1"})      # garder ses propres valeurs


def test_supprimer_enseignant_conserve_ses_seances(s, jeu):
    assert s.lister_enseignants()[0]["seances_planifiees"] == 1
    s.supprimer(ADMIN, "enseignant", 1, "B A")
    assert s.lister_enseignants() == []
    assert jeu.execute("SELECT COUNT(*) FROM seance WHERE idenseignant = 1").fetchone()[0] == 1


# ---------- responsables ---------------------------------------------------------------------------------
def test_responsable_cree_peut_se_connecter_puis_supprime(s, jeu):
    mdp = provisoire(s.enregistrer_responsable(ADMIN, None, {"username": "chef.dep", "nom": "Chef", "prenom": "Dep", "email": "chef@x.dz"}))
    auth = AuthentificationService(ResponsableRepository(fabrique(jeu)))
    assert auth.authentifier("chef.dep", mdp) is not None
    with pytest.raises(ErreurMetier, match="déjà utilisé"):
        s.enregistrer_responsable(ADMIN, None, {"username": "Chef.Dep", "nom": "C", "prenom": "D", "email": "autre@x.dz"})
    nouveau = s.nouveau_mot_de_passe(ADMIN, "responsable", s.lister_responsables()[0]["id"], "chef.dep").rsplit(" ", 1)[1]
    assert auth.authentifier("chef.dep", mdp) is None and auth.authentifier("chef.dep", nouveau) is not None
    s.supprimer(ADMIN, "responsable", s.lister_responsables()[0]["id"], "chef.dep")
    assert auth.authentifier("chef.dep", nouveau) is None
    assert [a[0].split(" : ")[0] for a in actions(jeu)] == ["création", "nouveau mot de passe", "suppression"]


# ---------- écran ------------------------------------------------------------------------------------------
def test_ecran_onglets_et_creation(s, jeu):
    page = FaussePage()
    e = EcranUtilisateurs(page, ContexteAdmin(ADMIN), s)
    e.construire()
    assert e.ecran.config.nom == "Étudiants" and len(e.ecran.lignes) == 2
    e.ecran.filtres["niveau"].value = "1"
    e.ecran.actualiser()
    assert e.ecran.lignes == []
    e.choisir("enseignants")
    assert e.ecran.config.nom == "Enseignants"
    f = e.ecran.ouvrir_formulaire()
    for cle, valeur in {"nom": "Kaci", "prenom": "Sara", "email": "s@x.dz", "username": "skaci"}.items():
        f.controles[cle].value = valeur
    assert f.enregistrer()
    assert "Mot de passe provisoire" in page.dialogue.content.value          # affiché une seule fois, dans une fenêtre
    e.choisir("responsables")
    assert e.ecran.config.nom == "Responsables du département"


def test_nouvel_enseignant_se_connecte_avec_l_identifiant_tel_que_saisi(s, jeu):
    from app_enseignant.services.authentification_service import AuthentificationService as ConnexionEnseignant
    from commun.repositories.enseignant_repository import EnseignantRepository

    mdp = provisoire(s.enregistrer_enseignant(ADMIN, None, {"nom": "Kaci", "prenom": "Sara", "email": "k@x.dz", "username": "SKaci"}))
    connexion = ConnexionEnseignant(EnseignantRepository(fabrique(jeu)))
    assert connexion.authentifier("SKaci", mdp)["username"] == connexion.authentifier("skaci", mdp)["username"] == "skaci"
    assert connexion.authentifier("SKaci", mdp + "x") is None

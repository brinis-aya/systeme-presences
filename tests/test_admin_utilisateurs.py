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

ETUDIANT = {"matricule": "0012345678", "nom": "Benali", "prenom": "Amine", "niveau_id": "2", "specialite_id": "1", "groupe_id": "1"}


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
    assert (e["niveau"], e["specialite"], e["groupes"], e["compte"]) == ("M1", "isi", "M1_ISI", "Oui")
    stocke = jeu.execute("SELECT mot_de_passe FROM etudiant_compte WHERE etudiant_id = ?", (e["id"],)).fetchone()[0]
    assert mdp not in stocke and verifier_mot_de_passe(mdp, stocke)
    assert actions(jeu) == [("création", "étudiant", "0012345678 – Amine Benali")]


@pytest.mark.parametrize("changement,erreur", [
    ({"matricule": "0011537211"}, "déjà utilisé"),
    ({"nom": " "}, "Nom"),
    ({"niveau_id": ""}, "Niveau"),
    ({"matricule": "12 34"}, "Matricule invalide"),
    ({"niveau_id": "1"}, "RG-12"),                 # groupe M1_ISI mais niveau L3
])
def test_etudiant_refuse(s, changement, erreur):
    with pytest.raises(ErreurMetier, match=erreur):
        s.enregistrer_etudiant(ADMIN, None, ETUDIANT | changement)


def test_changer_de_niveau_retire_des_groupes_incompatibles(s, jeu):
    s.enregistrer_etudiant(ADMIN, 10, {"matricule": "0011537211", "nom": "N1", "prenom": "P1", "niveau_id": "1", "specialite_id": "1", "groupe_id": ""})
    assert jeu.execute("SELECT COUNT(*) FROM liste_etudiant WHERE etudiant_id = 10").fetchone()[0] == 0
    assert s.lister_etudiants("0011537211")[0]["niveau"] == "L3"


def test_supprimer_etudiant_avec_presences_conserve_l_historique(s, jeu):
    jeu.execute("INSERT INTO badge(uid, etudiant_id, associe_le) VALUES ('AA', 10, '2026-01-01 00:00:00')")
    jeu.commit()
    assert "présences passées sont conservées" in s.supprimer_etudiant(ADMIN, 10, "P1 N1")
    assert [e["id"] for e in s.lister_etudiants()] == [11]
    assert jeu.execute("SELECT COUNT(*) FROM presence WHERE etudiant_id = 10").fetchone()[0] == 1
    assert tuple(jeu.execute("SELECT actif, motif_desactivation FROM badge").fetchone()) == (0, "compte supprimé")
    assert jeu.execute("SELECT COUNT(*) FROM liste_etudiant WHERE etudiant_id = 10").fetchone()[0] == 0
    with pytest.raises(ErreurMetier, match="étudiant supprimé"):
        s.enregistrer_etudiant(ADMIN, None, ETUDIANT | {"matricule": "0011537211"})


def test_supprimer_etudiant_sans_historique_l_efface(s, jeu):
    s.enregistrer_etudiant(ADMIN, None, ETUDIANT)
    id_ = s.lister_etudiants("Benali")[0]["id"]
    assert s.supprimer_etudiant(ADMIN, id_, "Amine Benali") == "Étudiant Amine Benali supprimé."
    assert jeu.execute("SELECT COUNT(*) FROM etudiant WHERE id = ?", (id_,)).fetchone()[0] == 0


def test_filtres_etudiants(s):
    assert len(s.lister_etudiants(niveau_id="2")) == 2 and s.lister_etudiants(niveau_id="1") == []
    assert len(s.lister_etudiants(groupe_id="1")) == 2 and len(s.lister_etudiants("N1 P1")) == 0
    assert [e["matricule"] for e in s.lister_etudiants("P2 N2")] == ["0008737525"]


# ---------- enseignants ---------------------------------------------------------------------------------
def test_enseignant_creation_modification_unicite(s, jeu):
    message = s.enregistrer_enseignant(ADMIN, None, {"nom": "Kaci", "prenom": "Sara", "email": "S.Kaci@Univ.dz", "username": "SKaci"})
    assert "Identifiant : skaci" in message
    assert tuple(jeu.execute("SELECT email, username FROM enseignant WHERE nom = 'Kaci'").fetchone()) == ("s.kaci@univ.dz", "skaci")
    with pytest.raises(ErreurMetier, match="L'adresse e-mail"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "a@x.dz", "username": "autre"})
    with pytest.raises(ErreurMetier, match="Le nom d'utilisateur"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "z@x.dz", "username": "A_1"})
    with pytest.raises(ErreurMetier, match="e-mail invalide"):
        s.enregistrer_enseignant(ADMIN, None, {"nom": "X", "prenom": "Y", "email": "pas-un-mail", "username": "xyz"})
    s.enregistrer_enseignant(ADMIN, 1, {"nom": "A", "prenom": "Bob", "email": "a@x.dz", "username": "a_1"})      # garder ses propres valeurs


def test_supprimer_enseignant_avec_seances_archive(s, jeu):
    assert "réattribuées par le responsable" in s.supprimer_enseignant(ADMIN, 1, "B A")
    assert s.lister_enseignants() == []
    assert jeu.execute("SELECT COUNT(*) FROM seance WHERE enseignant_id = 1").fetchone()[0] == 1           # séances conservées
    assert jeu.execute("SELECT COUNT(*) FROM presence").fetchone()[0] == 2
    assert jeu.execute("SELECT mot_de_passe FROM enseignant WHERE id = 1").fetchone()[0] == "compte_archive"


# ---------- responsables ---------------------------------------------------------------------------------
def test_responsable_cree_peut_se_connecter_puis_supprime(s, jeu):
    mdp = provisoire(s.enregistrer_responsable(ADMIN, None, {"username": "chef.dep", "nom": "", "prenom": "", "email": ""}))
    auth = AuthentificationService(ResponsableRepository(fabrique(jeu)))
    assert auth.authentifier("chef.dep", mdp) is not None
    with pytest.raises(ErreurMetier, match="déjà utilisé"):
        s.enregistrer_responsable(ADMIN, None, {"username": "Chef.Dep"})
    nouveau = s.nouveau_mot_de_passe(ADMIN, "responsable", s.lister_responsables()[0]["id"], "chef.dep").rsplit(" ", 1)[1]
    assert auth.authentifier("chef.dep", mdp) is None and auth.authentifier("chef.dep", nouveau) is not None
    s.supprimer_responsable(ADMIN, s.lister_responsables()[0]["id"], "chef.dep")
    assert auth.authentifier("chef.dep", nouveau) is None
    assert [a[0] for a in actions(jeu)] == ["création", "nouveau mot de passe", "suppression"]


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

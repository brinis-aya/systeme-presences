"""Responsable : seuils (bornes, règle de cohérence, traçage) et profil (coordonnées, mot de passe haché)."""
import pytest

from app_responsable.services.parametres_service import DEFAUTS, ParametresService
from app_responsable.services.profil_service import ProfilService
from commun.metier import ErreurMetier
from commun.utils.securite import verifier_mot_de_passe
from tests.outils_responsable import ACTEUR, MOT_DE_PASSE, base, lire  # noqa: F401  (fixture)


def saisies(**modifs):
    return {**{cle: str(v) for cle, v in DEFAUTS.items()}, **{k: str(v) for k, v in modifs.items()}}


def test_seuils_par_defaut_puis_enregistrement_trace(base):
    p = ParametresService()
    assert {cle: p.lire()[cle] for cle in DEFAUTS} == DEFAUTS
    assert p.enregistrer(ACTEUR, saisies(seuil_retard=10, delai_enseignant_absent=25)) == "Paramètres des seuils enregistrés."
    lu = p.lire()
    assert lu["seuil_retard"] == 10 and lu["delai_enseignant_absent"] == 25
    assert lu["modifie_par"] == ACTEUR.libelle and lu["modifie_le"]
    assert ("responsable", "modification", "paramètres seuils") in lire(
        base, "SELECT role, action, objet FROM historique_action")


@pytest.mark.parametrize("mauvaise", ["0", "121", "abc", ""])
def test_seuils_bornes_de_1_a_120(base, mauvaise):
    with pytest.raises(ErreurMetier, match="entre 1 et 120"):
        ParametresService().enregistrer(ACTEUR, saisies(seuil_retard=mauvaise))


def test_salle_vide_ne_peut_pas_etre_plus_courte_que_le_retard(base):
    with pytest.raises(ErreurMetier, match="Règle métier violée"):
        ParametresService().enregistrer(ACTEUR, saisies(seuil_retard=25, delai_salle_vide=20))


def test_coordonnees_du_profil(base):
    pr = ProfilService()
    with pytest.raises(ErreurMetier, match="obligatoires"):
        pr.modifier(ACTEUR, " ", "X", "")
    with pytest.raises(ErreurMetier, match="e-mail"):
        pr.modifier(ACTEUR, "A", "B", "pas-un-mail")
    assert pr.modifier(ACTEUR, "Benali", "Samia", "samia@univ.dz") == "Profil mis à jour avec succès."
    profil = pr.lire(ACTEUR)
    assert profil["email"] == "samia@univ.dz" and profil["username"] == "resp"


def test_changement_de_mot_de_passe(base):
    pr = ProfilService()
    with pytest.raises(ErreurMetier, match="actuel est incorrect"):
        pr.changer_mot_de_passe(ACTEUR, "faux", "nouveau123", "nouveau123")
    with pytest.raises(ErreurMetier, match="au moins 8"):
        pr.changer_mot_de_passe(ACTEUR, MOT_DE_PASSE, "court", "court")
    with pytest.raises(ErreurMetier, match="confirmation"):
        pr.changer_mot_de_passe(ACTEUR, MOT_DE_PASSE, "nouveau123", "autre123")
    assert pr.changer_mot_de_passe(ACTEUR, MOT_DE_PASSE, "nouveau123", "nouveau123") == "Mot de passe modifié avec succès."
    stocke = lire(base, "SELECT mot_de_passe FROM responsable WHERE id = 1")[0][0]
    assert stocke != "nouveau123"                                  # jamais en clair
    assert verifier_mot_de_passe("nouveau123", stocke) and not verifier_mot_de_passe(MOT_DE_PASSE, stocke)
    assert ("responsable", "sécurité", "mot de passe") in lire(base, "SELECT role, action, objet FROM historique_action")

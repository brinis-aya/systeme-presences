"""Tests des fiches sur le schéma daté de référence."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from app_enseignant.services.fiche_presence_service import FichePresenceService

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def service(tmp_path, monkeypatch):
    chemin = tmp_path / "fiche_reference.db"
    with closing(sqlite3.connect(chemin)) as cx:
        for fichier in (
            "commun/database/schema.sql",
            "tests/donnees/donnees-test.sql",
        ):
            cx.executescript((RACINE / fichier).read_text(encoding="utf-8"))
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    return FichePresenceService()


def cellule(fiche, id_etudiant):
    ligne = next(l for l in fiche.lignes if l.etudiant_id == id_etudiant)
    return ligne.cellules[0]


def test_fiche_datee(service):
    fiche = service.obtenir_fiche(1, 1)
    assert [c.date for c in fiche.colonnes] == ["2026-12-21"]
    assert len(fiche.lignes) == 3
    assert cellule(fiche, 2).statut == "present"
    assert (cellule(fiche, 3).statut, cellule(fiche, 3).minutes_retard) == ("retard", 20)
    assert cellule(fiche, 4).statut == "absent"


def test_correction_et_historique(service):
    assert service.modifier_presence(1, 1, 4, "present", 1, motif="Erreur de saisie")
    assert cellule(service.obtenir_fiche(1, 1), 4).statut == "present"
    (entree,) = service.obtenir_journal(1, 1, 4)
    assert (entree.ancien_statut, entree.nouveau_statut) == ("absent", "present")
    assert entree.motif == "Erreur de saisie"
    assert entree.enseignant == "Nadia Martin"


def test_minutes_conservees(service):
    assert service.modifier_presence(1, 1, 4, "retard", 1, minutes_retard=7, motif="Vérification")
    assert cellule(service.obtenir_fiche(1, 1), 4).minutes_retard == 7
    assert service.modifier_presence(1, 1, 4, "present", 1, motif="Rectification")
    assert cellule(service.obtenir_fiche(1, 1), 4).minutes_retard is None


def test_motif_obligatoire(service):
    with pytest.raises(ValueError):
        service.modifier_presence(1, 1, 4, "present", 1, motif="  ")
    assert service.obtenir_journal(1, 1) == ()


@pytest.mark.parametrize("minutes", [None, 0, -3, 601, 5.5, "10", True])
def test_minutes_invalides(service, minutes):
    with pytest.raises(ValueError):
        service.modifier_presence(1, 1, 4, "retard", 1, minutes_retard=minutes, motif="Test")


def test_aucun_changement(service):
    assert not service.modifier_presence(1, 1, 2, "present", 1, motif="Vérification")
    assert service.obtenir_journal(1, 1) == ()


def test_taux(service):
    fiche = service.obtenir_fiche(1, 1)
    assert sorted(l.taux_presence for l in fiche.lignes) == [0.0, 100.0, 100.0]


def test_ecran_rafraichi_apres_correction(service):
    """Ce que Flet envoie vraiment au navigateur : le tableau change après une correction, puis la recherche marche."""
    import msgpack
    from flet.controls.base_control import BaseControl
    from flet.controls.object_patch import ObjectPatch
    from flet.messaging.protocol import configure_encode_object_for_msgpack

    from app_enseignant.views.fiche_presence_view import FichePresenceView
    from tests.outils_ui import FaussePage

    suivis = {}          # contrôles dont Flet accepte les événements (même calcul que Session.patch_control)

    def envoi(ancien):
        patch, ajoutes, retires = ObjectPatch.from_diff(ancien, vue.racine, control_cls=BaseControl)
        for c in retires:
            suivis.pop(c._i, None)
        suivis.update({c._i: c for c in ajoutes})
        return msgpack.packb(patch.to_message(), default=configure_encode_object_for_msgpack(BaseControl)
                             ).decode("utf-8", "replace")

    vue = FichePresenceView(FaussePage(), 1, 1)
    envoi(None)
    service.modifier_presence(1, 1, 4, "retard", 1, minutes_retard=7, motif="Vérification")
    vue._recharger()
    assert "7 min" in envoi(vue.racine)
    assert suivis.get(vue.recherche._i) is vue.recherche       # sinon la saisie dans la recherche est ignorée

    vue.recherche.value = "introuvable"
    vue._actualiser_tableau()
    assert "Aucun étudiant" in envoi(vue.racine)

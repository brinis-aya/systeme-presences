"""Emploi du temps Enseignant : export Excel / PDF (grille avec « Tous », liste avec un jour)."""
import asyncio
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app_enseignant.views.emploi_du_temps_view import EmploiDuTempsView
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from tests.outils_ui import FaussePage


class PageAsync(FaussePage):
    """FaussePage qui exécute vraiment les tâches asynchrones et accepte des services."""

    def __init__(self, largeur=1280):
        super().__init__(largeur)
        self.services = []

    def run_task(self, coro_fn, *args):
        return asyncio.run(coro_fn(*args))


class FauxSelecteur:
    def __init__(self, echec=False):
        self.appels, self.echec = [], echec

    async def save_file(self, **kw):
        if self.echec:
            raise RuntimeError("boum")
        self.appels.append(kw)


def par_cle(ctrl, cle):
    pile = [ctrl]
    while pile:
        c = pile.pop()
        if getattr(c, "key", None) is not None and getattr(c.key, "value", c.key) == cle:
            return c
        for nom in ("controls", "content"):
            enfant = getattr(c, nom, None)
            pile += enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []
    return None


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'M1');
        INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO matiere VALUES (1,'Algo'),(2,'Reseaux');
        INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'TP'),(2,'TD'),(3,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
            (1,'A','B','a@x.dz','a_1','h'),(2,'C','D','c@x.dz','c_2','h');
        INSERT INTO liste VALUES (1,'M1_ISI',1,1);
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id) VALUES
            (1,'Lundi','08:00','09:30',1,1,1,3,1),
            (2,'Mardi','10:00','11:30',1,2,1,2,1),
            (3,'Mardi','13:00','14:30',1,1,1,1,1),
            (4,'Jeudi','08:00','09:30',2,1,1,3,1);
    """)
    cx.commit()
    cx.close()


def vue(id_enseignant=1, selecteur=None):
    page = PageAsync()
    v = EmploiDuTempsView(page, id_enseignant)
    v.telechargeur._selecteur = selecteur
    return page, v


def test_boutons_export_en_haut(base):
    page, v = vue(1)
    assert par_cle(v.racine, "export-excel").tooltip == "Exporter en Excel"
    assert par_cle(v.racine, "export-pdf").tooltip == "Exporter en PDF"
    par_cle(v.racine, "export-pdf").on_click(None)    # le clic déclenche bien l'export


def test_export_excel_semaine_en_grille(base):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._exporter("xlsx")
    assert len(sel.appels) == 1
    appel = sel.appels[0]
    assert appel["file_name"] == "emploi_du_temps_semaine.xlsx"
    feuille = load_workbook(BytesIO(appel["src_bytes"])).active
    assert feuille["A1"].value == "Emploi du temps de la semaine"
    assert "3 séance(s)" in feuille["A3"].value                       # séances, pas créneaux
    entete = [c.value for c in feuille[5]]
    assert entete == ["Horaire", "Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi"]
    lignes = {r[0].value: [c.value for c in r] for r in feuille.iter_rows(min_row=6)}
    assert set(lignes) == {"08:00\n09:30", "10:00\n11:30", "13:00\n14:30"}
    assert lignes["08:00\n09:30"][2].startswith("Algo\nCOUR • Salle B2")     # lundi
    assert lignes["10:00\n11:30"][3].startswith("Reseaux\nTD")               # mardi
    assert lignes["10:00\n11:30"][2] in (None, "")                           # case vide
    assert "prêt" in v.bandeau.content.controls[1].value


def test_export_pdf_semaine(base):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._exporter("pdf")
    assert sel.appels[0]["file_name"] == "emploi_du_temps_semaine.pdf"
    assert sel.appels[0]["src_bytes"].startswith(b"%PDF")


def test_export_d_un_jour_en_liste(base):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._changer_jour("Mardi")
    v._exporter("xlsx")
    appel = sel.appels[0]
    assert appel["file_name"] == "emploi_du_temps_Mardi.xlsx"
    feuille = load_workbook(BytesIO(appel["src_bytes"])).active
    assert feuille["A1"].value == "Emploi du temps — Mardi" and feuille["A2"].value == "Jour : Mardi"
    assert [c.value for c in feuille[5]] == ["Horaire", "Matière", "Type", "Salle", "Groupe"]
    assert [c.value for c in feuille[6]] == ["10:00 – 11:30", "Reseaux", "TD", "B2", "M1_ISI"]
    assert [c.value for c in feuille[7]][:2] == ["13:00 – 14:30", "Algo"]
    assert feuille.max_row == 7                                      # 2 séances seulement


def test_rien_a_exporter(base):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._changer_jour("Jeudi")                                         # jour sans séance
    v._exporter("pdf")
    assert sel.appels == []
    assert v.bandeau.content.controls[1].value == "Aucune séance à exporter."


def test_changer_de_jour_efface_le_message(base):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._exporter("pdf")
    assert v.bandeau.visible
    v._changer_jour("Lundi")
    assert not v.bandeau.visible


def test_echec_de_l_enregistrement(base):
    page, v = vue(1, FauxSelecteur(echec=True))
    v._exporter("pdf")
    assert "Export impossible" in v.bandeau.content.controls[1].value
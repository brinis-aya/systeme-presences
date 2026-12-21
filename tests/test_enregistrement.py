"""Enregistrement d'un fichier généré : un seul sélecteur par page."""
import asyncio

from commun.utils.enregistrement import Telechargeur
from tests.outils_ui import FaussePage


class PageAvecServices(FaussePage):
    def __init__(self):
        super().__init__()
        self.services = []


def test_un_seul_selecteur_enregistre_dans_les_services():
    page = PageAvecServices()
    t = Telechargeur(page)
    s = t.selecteur()
    assert page.services == [s] and t.selecteur() is s


def test_enregistrer_transmet_nom_et_contenu():
    page = PageAvecServices()
    t = Telechargeur(page)
    appels = []

    class Faux:
        async def save_file(self, **kw):
            appels.append(kw)

    t._selecteur = Faux()
    asyncio.run(t.enregistrer("liste.pdf", b"%PDF", titre_dialogue="Titre"))
    assert appels == [{"dialog_title": "Titre", "file_name": "liste.pdf", "src_bytes": b"%PDF"}]
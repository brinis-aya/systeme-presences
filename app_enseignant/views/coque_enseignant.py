"""Coque de l'Enseignant : le thème de la faculté."""
from __future__ import annotations

from app_enseignant.controllers.tableau_de_bord_controller import date_en_francais
from app_enseignant.services.tableau_de_bord_service import maintenant
from commun.utils.coque_theme import CoqueFaculte


class CoqueEnseignant(CoqueFaculte):
    ESPACE = "enseignant"

    def date_du_jour(self) -> str:
        return date_en_francais(maintenant())

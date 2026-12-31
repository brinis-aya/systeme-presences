"""Coque du Responsable : le thème de la faculté."""
from __future__ import annotations

from app_responsable.services.tableau_de_bord_service import maintenant
from commun.utils.coque_theme import CoqueFaculte


class CoqueResponsable(CoqueFaculte):
    ESPACE = "responsable"
    DATE_SUR_ACCUEIL = False      # le tableau de bord affiche déjà la date

    def date_du_jour(self) -> str:
        from app_responsable.controllers.tableau_de_bord_controller import date_en_francais
        return date_en_francais(maintenant())

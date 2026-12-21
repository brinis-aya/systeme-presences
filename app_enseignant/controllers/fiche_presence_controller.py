"""Contrôleur de la fiche de présence d'une séance."""

from app_enseignant.services.fiche_presence_service import FichePresenceService


class FichePresenceController:

    def __init__(self, id_enseignant: int, service=None):
        self.id_enseignant = id_enseignant
        self._service = service or FichePresenceService()

    def charger_fiche(self, id_seance: int):
        return self._service.obtenir_fiche(id_seance, self.id_enseignant)

    def modifier_presence(self, id_seance: int, id_rapport: int, id_etudiant: int, statut: str,
                          minutes_retard: int | None = None, motif: str | None = None) -> bool:
        return self._service.modifier_presence(
            id_seance, id_rapport, id_etudiant, statut, self.id_enseignant, minutes_retard, motif)

    def ajouter_seance_du_jour(self, id_seance: int) -> int:
        return self._service.ajouter_seance_du_jour(id_seance, self.id_enseignant)

    def charger_journal(self, id_seance: int, id_etudiant: int | None = None):
        return self._service.obtenir_journal(id_seance, self.id_enseignant, id_etudiant)
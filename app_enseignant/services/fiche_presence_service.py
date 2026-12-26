"""Service de la fiche de présence : assemble le tableau étudiants × dates et valide les modifications."""

from __future__ import annotations

from app_enseignant.models.fiche_presence import (
    ABSENT, NON_EVALUE, RETARD, STATUTS,
    CellulePresence, ColonneDate, Creneau, EntreeJournal, FichePresence, LigneEtudiant, SeanceFiche,
)
from app_enseignant.repositories.fiche_presence_repository import FichePresenceRepository

MINUTES_RETARD_MAX = 600


class FichePresenceService:

    def __init__(self, repository=None):
        self._repository = repository or FichePresenceRepository()

    def obtenir_fiche(self, id_seance: int, id_enseignant: int) -> FichePresence:
        """Fiche d'une séance : une colonne par date, une ligne par étudiant de la liste.

        La fiche est celle de la liste, de la matière et du type de la séance : tous les créneaux
        de la semaine qui partagent ces trois éléments ouvrent la même fiche.

        Un étudiant sans ligne de présence pour une date est affiché absent (cellule « implicite »).
        """
        seance = self._repository.obtenir_seance(id_seance, id_enseignant)
        if seance is None:
            raise ValueError("Séance introuvable pour cet enseignant.")

        colonnes = tuple(ColonneDate(**c) for c in self._repository.obtenir_colonnes(id_seance))
        presences = {(p["rapport_id"], p["etudiant_id"]): p
                     for p in self._repository.obtenir_presences(id_seance)}

        lignes = []
        for e in self._repository.obtenir_etudiants(id_seance):
            cellules = []
            for col in colonnes:
                p = presences.get((col.rapport_id, e["etudiant_id"]))
                if p is None:
                    # un compte supprimé n'accumule plus d'absences sans enregistrement
                    statut = ABSENT if col.absence_implicite and not e.get("supprime") else NON_EVALUE
                    cellules.append(CellulePresence(col.rapport_id, statut, implicite=True))
                else:
                    cellules.append(CellulePresence(
                        col.rapport_id, p["statut"],
                        p["minutes_retard"] if p["statut"] == RETARD else None,
                        p["source"] or "badge",
                        heure_entree=p.get("heure_entree"),
                        heure_sortie=p.get("heure_sortie"),
                    ))
            lignes.append(LigneEtudiant(e["etudiant_id"], e["matricule"], e["nom"], e["prenom"],
                                        tuple(cellules)))
        creneaux = tuple(Creneau(**c) for c in self._repository.obtenir_creneaux(id_seance))
        return FichePresence(SeanceFiche(**seance, creneaux=creneaux), colonnes, tuple(lignes))

    def modifier_presence(
        self,
        id_seance: int,
        id_rapport: int,
        id_etudiant: int,
        statut: str,
        id_enseignant: int,
        minutes_retard: int | None = None,
        motif: str | None = None,
    ) -> bool:
        """Change le statut d'un étudiant pour une date. Retourne False si rien ne change."""
        if statut not in STATUTS:
            raise ValueError("Statut de présence invalide.")
        if statut == RETARD:
            if isinstance(minutes_retard, bool) or not isinstance(minutes_retard, int) \
                    or not 1 <= minutes_retard <= MINUTES_RETARD_MAX:
                raise ValueError(f"Les minutes de retard doivent être un entier entre 1 et {MINUTES_RETARD_MAX}.")
        else:
            minutes_retard = None
        motif = (motif or "").strip() or None
        return self._repository.modifier_presence(
            id_seance, id_rapport, id_etudiant, statut, minutes_retard, id_enseignant, motif)

    def ajouter_seance_du_jour(self, id_seance: int, id_enseignant: int) -> int:
        """Ajoute la date d'aujourd'hui (saisie manuelle de secours). Retourne l'id du rapport."""
        return self._repository.creer_rapport_du_jour(id_seance, id_enseignant)

    def obtenir_journal(self, id_seance: int, id_enseignant: int,
                        id_etudiant: int | None = None) -> tuple[EntreeJournal, ...]:
        if self._repository.obtenir_seance(id_seance, id_enseignant) is None:
            raise ValueError("Séance introuvable pour cet enseignant.")
        return tuple(EntreeJournal(**e) for e in self._repository.obtenir_journal(id_seance, id_etudiant))
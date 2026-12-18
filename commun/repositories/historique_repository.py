"""Historique des actions (EF-33) et des corrections (UC03) : écriture par ajout seulement (triggers ES-07)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot, maintenant


def tracer(cx: sqlite3.Connection, acteur: CompteResponsable, action: str, objet: str, detail: str = "",
           *, role: str = "administrateur") -> None:
    """À appeler DANS la transaction de l'action : l'action et sa trace sont validées ou annulées ensemble."""
    cx.execute("INSERT INTO historique_action(horodatage, role, acteur_id, acteur, action, objet, detail) VALUES (?,?,?,?,?,?,?)",
               (maintenant(), role, acteur.id, acteur.username, action, objet, detail))


class HistoriqueRepository(Depot):
    def actions(self, *, date: str = "", texte: str = "", limite: int = 1000) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT horodatage, role, acteur, action, objet, detail FROM historique_action
               WHERE (? = '' OR substr(horodatage, 1, 10) = ?)
                 AND (? = '' OR acteur LIKE ? OR objet LIKE ? OR action LIKE ? OR detail LIKE ?)
               ORDER BY id DESC LIMIT ?""",
            (date, date, texte, *([f"%{texte}%"] * 4), limite))

    def corrections(self, *, enseignant_id: int | None = None, seance: str = "", date: str = "", limite: int = 1000) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT horodatage, auteur, seance, date_seance, etudiant, ancien_statut, nouveau_statut, motif
               FROM historique_correction
               WHERE (? IS NULL OR enseignant_id = ?)
                 AND (? = '' OR seance LIKE ?)
                 AND (? = '' OR substr(horodatage, 1, 10) = ? OR date_seance = ?)
               ORDER BY id DESC LIMIT ?""",
            (enseignant_id, enseignant_id, seance, f"%{seance}%", date, date, date, limite))

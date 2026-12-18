"""Accès SQL aux salles (avec leur type, table salle_type) et aux points de contrôle (UC24, UC25)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import ORDRE_JOURS, Depot
from commun.repositories.historique_repository import tracer


class SalleRepository(Depot):
    # ---------- salles ------------------------------------------------------------------------------
    def lister_salles(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT s.id, s.nom, t.type,
                      (SELECT group_concat(p.identifiant, ', ') FROM (SELECT identifiant FROM point_controle
                        WHERE salle_id = s.id ORDER BY identifiant) p) AS points,
                      (SELECT group_concat(id) FROM point_controle WHERE salle_id = s.id) AS points_ids,
                      (SELECT COUNT(*) FROM seance WHERE salle_id = s.id) AS seances
               FROM salle s LEFT JOIN salle_type t ON t.salle_id = s.id
               WHERE s.nom LIKE ? OR t.type LIKE ? ORDER BY s.nom""", (f"%{texte}%", f"%{texte}%"))

    def salle_par_nom(self, nom: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("SELECT id, nom FROM salle WHERE lower(nom) = lower(?) AND id IS NOT ?", (nom, sauf_id))

    def seances_de_la_salle(self, id_salle: int) -> list[sqlite3.Row]:
        return self._lire(
            f"""SELECT s.jour, s.heure_debut, s.heure_fin, m.nom AS matiere, l.nom AS groupe
               FROM seance s JOIN matiere m ON m.id = s.matiere_id JOIN liste l ON l.id = s.liste_id
               WHERE s.salle_id = ? ORDER BY {ORDRE_JOURS}, s.heure_debut""", (id_salle,))

    def enregistrer_salle(self, acteur: CompteResponsable, id_salle: int | None, nom: str, type_: str, points: list[int]) -> int:
        """Crée (id_salle None) ou modifie la salle, son type et la liste exacte de ses points de contrôle."""
        with self._transaction() as cx:
            if id_salle is None:
                id_salle = cx.execute("INSERT INTO salle(nom) VALUES (?)", (nom,)).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE salle SET nom = ? WHERE id = ?", (nom, id_salle))
                action = "modification"
            cx.execute("INSERT INTO salle_type(salle_id, type) VALUES (?, ?) ON CONFLICT(salle_id) DO UPDATE SET type = excluded.type",
                       (id_salle, type_))
            marques = ",".join("?" * len(points))
            cx.execute(f"UPDATE point_controle SET salle_id = NULL WHERE salle_id = ? AND id NOT IN ({marques})", (id_salle, *points))
            cx.execute(f"UPDATE point_controle SET salle_id = ? WHERE id IN ({marques})", (id_salle, *points))
            noms = [r[0] for r in cx.execute(f"SELECT identifiant FROM point_controle WHERE id IN ({marques}) ORDER BY identifiant", points)]
            tracer(cx, acteur, action, "salle", f"{nom} ({type_}) ; points : {', '.join(noms) or 'aucun'}")
            return id_salle

    def supprimer_salle(self, acteur: CompteResponsable, id_salle: int) -> None:
        with self._transaction() as cx:
            nom = cx.execute("SELECT nom FROM salle WHERE id = ?", (id_salle,)).fetchone()
            cx.execute("DELETE FROM salle WHERE id = ?", (id_salle,))      # séances : RESTRICT ; points : libérés
            tracer(cx, acteur, "suppression", "salle", nom[0] if nom else str(id_salle))

    # ---------- points de contrôle -----------------------------------------------------------------
    def lister_points(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT p.id, p.identifiant, p.description, p.salle_id, s.nom AS salle, p.actif
               FROM point_controle p LEFT JOIN salle s ON s.id = p.salle_id
               WHERE p.identifiant LIKE ? OR COALESCE(p.description, '') LIKE ? OR COALESCE(s.nom, '') LIKE ?
               ORDER BY p.identifiant""", (f"%{texte}%",) * 3)

    def point(self, id_point: int) -> sqlite3.Row | None:
        return self._un("SELECT id, identifiant, description, salle_id, actif, cle_hash FROM point_controle WHERE id = ?", (id_point,))

    def point_par_identifiant(self, identifiant: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("SELECT id, identifiant, salle_id, actif, cle_hash FROM point_controle WHERE lower(identifiant) = lower(?) AND id IS NOT ?",
                        (identifiant, sauf_id))

    def creer_point(self, acteur: CompteResponsable, identifiant: str, description: str, cle_hash: str) -> int:
        with self._transaction() as cx:
            id_ = cx.execute("INSERT INTO point_controle(identifiant, description, cle_hash) VALUES (?,?,?)",
                             (identifiant, description or None, cle_hash)).lastrowid
            tracer(cx, acteur, "création", "point de contrôle", identifiant)
            return id_

    def modifier_point(self, acteur: CompteResponsable, id_point: int, identifiant: str, description: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE point_controle SET identifiant = ?, description = ? WHERE id = ?", (identifiant, description or None, id_point))
            tracer(cx, acteur, "modification", "point de contrôle", identifiant)

    def changer_etat_point(self, acteur: CompteResponsable, id_point: int, actif: bool) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE point_controle SET actif = ? WHERE id = ?", (int(actif), id_point))
            ident = cx.execute("SELECT identifiant FROM point_controle WHERE id = ?", (id_point,)).fetchone()[0]
            tracer(cx, acteur, "activation" if actif else "désactivation", "point de contrôle", ident)

    def changer_cle_point(self, acteur: CompteResponsable, id_point: int, cle_hash: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE point_controle SET cle_hash = ? WHERE id = ?", (cle_hash, id_point))
            ident = cx.execute("SELECT identifiant FROM point_controle WHERE id = ?", (id_point,)).fetchone()[0]
            tracer(cx, acteur, "nouvelle clé", "point de contrôle", ident)

    def supprimer_point(self, acteur: CompteResponsable, id_point: int) -> None:
        with self._transaction() as cx:
            ident = cx.execute("SELECT identifiant FROM point_controle WHERE id = ?", (id_point,)).fetchone()
            cx.execute("DELETE FROM point_controle WHERE id = ?", (id_point,))
            tracer(cx, acteur, "suppression", "point de contrôle", ident[0] if ident else str(id_point))

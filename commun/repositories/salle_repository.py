"""Accès SQL aux salles et aux points de contrôle (UC24, UC25)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import GROUPES_DE_LA_SEANCE, Depot
from commun.repositories.historique_repository import tracer

_POINT = """SELECT p.idpoint AS id, p.nom AS identifiant, p.localisation AS description, p.idsalle AS salle_id, s.nom AS salle,
                   p.statut = 'ACTIF' AS actif, p.cleauthentification AS cle_hash
            FROM pointcontrole p LEFT JOIN salle s USING(idsalle)"""


class SalleRepository(Depot):
    # ---------- salles ------------------------------------------------------------------------------
    def lister_salles(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT s.idsalle AS id, s.nom, s.type,
                      (SELECT group_concat(nom, ', ') FROM (SELECT p.nom FROM pointcontrole p WHERE p.idsalle = s.idsalle ORDER BY p.nom)) AS points,
                      (SELECT group_concat(idpoint) FROM pointcontrole p WHERE p.idsalle = s.idsalle) AS points_ids,
                      (SELECT COUNT(*) FROM seance x WHERE x.idsalle = s.idsalle) AS seances
               FROM salle s WHERE s.nom LIKE ? OR s.type LIKE ? ORDER BY s.nom""", (f"%{texte}%", f"%{texte}%"))

    def salle_par_nom(self, nom: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("SELECT idsalle AS id, nom FROM salle WHERE lower(nom) = lower(?) AND idsalle IS NOT ?", (nom, sauf_id))

    def seances_de_la_salle(self, id_salle: int) -> list[sqlite3.Row]:
        """De la plus récente à la plus ancienne."""
        return self._lire(
            f"""SELECT s.date, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin, m.nom AS matiere,
                       {GROUPES_DE_LA_SEANCE} AS groupe
                FROM seance s JOIN matiere m USING(idmatiere) WHERE s.idsalle = ? ORDER BY s.date DESC, s.heuredebut DESC""", (id_salle,))

    def passages(self, *, salle: int | None = None, point: int | None = None) -> int:
        """Lignes du journal des accès (immuable) qui désignent cette salle ou ce point."""
        return self._un("SELECT COUNT(*) FROM tentativeacces WHERE idsalle = ? OR idpoint = ?", (salle, point))[0]

    def enregistrer_salle(self, acteur: CompteResponsable, id_salle: int | None, nom: str, type_: str, points: list[int]) -> int:
        """Crée (id_salle None) ou modifie la salle et la liste exacte de ses points de contrôle."""
        with self._transaction() as cx:
            if id_salle is None:
                id_salle = cx.execute("INSERT INTO salle(nom, type) VALUES (?, ?)", (nom, type_)).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE salle SET nom = ?, type = ? WHERE idsalle = ?", (nom, type_, id_salle))
                action = "modification"
            marques = ",".join("?" * len(points))
            cx.execute(f"UPDATE pointcontrole SET idsalle = NULL WHERE idsalle = ? AND idpoint NOT IN ({marques})", (id_salle, *points))
            cx.execute(f"UPDATE pointcontrole SET idsalle = ? WHERE idpoint IN ({marques})", (id_salle, *points))
            noms = [r[0] for r in cx.execute(f"SELECT nom FROM pointcontrole WHERE idpoint IN ({marques}) ORDER BY nom", points)]
            tracer(cx, acteur, action, "salle", f"{nom} ({type_}) ; points : {', '.join(noms) or 'aucun'}")
            return id_salle

    def supprimer_salle(self, acteur: CompteResponsable, id_salle: int) -> None:
        with self._transaction() as cx:
            nom = cx.execute("SELECT nom FROM salle WHERE idsalle = ?", (id_salle,)).fetchone()
            cx.execute("UPDATE pointcontrole SET idsalle = NULL WHERE idsalle = ?", (id_salle,))
            cx.execute("DELETE FROM salle WHERE idsalle = ?", (id_salle,))
            tracer(cx, acteur, "suppression", "salle", nom[0] if nom else str(id_salle))

    # ---------- points de contrôle -----------------------------------------------------------------
    def lister_points(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(f"""{_POINT} WHERE p.nom LIKE ? OR COALESCE(p.localisation, '') LIKE ? OR COALESCE(s.nom, '') LIKE ?
                              ORDER BY p.nom""", (f"%{texte}%",) * 3)

    def point(self, id_point: int) -> sqlite3.Row | None:
        return self._un(f"{_POINT} WHERE p.idpoint = ?", (id_point,))

    def point_par_identifiant(self, identifiant: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un(f"{_POINT} WHERE lower(p.nom) = lower(?) AND p.idpoint IS NOT ?", (identifiant, sauf_id))

    def creer_point(self, acteur: CompteResponsable, identifiant: str, description: str, cle_hash: str) -> int:
        with self._transaction() as cx:
            id_ = cx.execute("INSERT INTO pointcontrole(nom, localisation, statut, cleauthentification) VALUES (?, ?, 'ACTIF', ?)",
                             (identifiant, description or None, cle_hash)).lastrowid
            tracer(cx, acteur, "création", "point de contrôle", identifiant)
            return id_

    def _modifier(self, acteur: CompteResponsable, id_point: int, action: str, colonnes: dict) -> None:
        with self._transaction() as cx:
            cx.execute(f"UPDATE pointcontrole SET {', '.join(f'{c} = ?' for c in colonnes)} WHERE idpoint = ?", (*colonnes.values(), id_point))
            nom = cx.execute("SELECT nom FROM pointcontrole WHERE idpoint = ?", (id_point,)).fetchone()[0]
            tracer(cx, acteur, action, "point de contrôle", nom)

    def modifier_point(self, acteur: CompteResponsable, id_point: int, identifiant: str, description: str) -> None:
        self._modifier(acteur, id_point, "modification", {"nom": identifiant, "localisation": description or None})

    def changer_etat_point(self, acteur: CompteResponsable, id_point: int, actif: bool) -> None:
        self._modifier(acteur, id_point, "activation" if actif else "désactivation", {"statut": "ACTIF" if actif else "DESACTIVE"})

    def changer_cle_point(self, acteur: CompteResponsable, id_point: int, cle_hash: str) -> None:
        self._modifier(acteur, id_point, "nouvelle clé", {"cleauthentification": cle_hash})

    def supprimer_point(self, acteur: CompteResponsable, id_point: int) -> None:
        with self._transaction() as cx:
            nom = cx.execute("SELECT nom FROM pointcontrole WHERE idpoint = ?", (id_point,)).fetchone()
            cx.execute("DELETE FROM pointcontrole WHERE idpoint = ?", (id_point,))
            tracer(cx, acteur, "suppression", "point de contrôle", nom[0] if nom else str(id_point))

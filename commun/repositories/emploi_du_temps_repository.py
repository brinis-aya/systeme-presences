"""Emplois du temps pour l'administrateur (UC28) : consultation filtrée et import, jamais de saisie une par une."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

_ENSEIGNANTS = """SELECT p.idpersonne AS id, u.login AS username, p.email, p.prenom || ' ' || p.nom AS nom
                  FROM enseignant e JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF'
                  ORDER BY p.nom, p.prenom"""


class EmploiDuTempsRepository(Depot):
    def lister(self, groupe_id: str = "", enseignant_id: str = "", salle_id: str = "", du: str = "", au: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT s.idseance AS id, s.date, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin,
                      m.nom AS matiere, s.type, s.etat, p.prenom || ' ' || p.nom AS enseignant, sa.nom AS salle,
                      (SELECT group_concat(g, ', ') FROM (SELECT l.nom || ' (' || n.libelle || ' / ' || sp.libelle || ')' AS g
                         FROM seanceliste sl JOIN liste l USING(idliste) JOIN niveau n USING(idniveau) JOIN specialite sp USING(idspecialite)
                         WHERE sl.idseance = s.idseance ORDER BY l.nom)) AS groupe
               FROM seance s JOIN matiere m USING(idmatiere) JOIN personne p ON p.idpersonne = s.idenseignant JOIN salle sa USING(idsalle)
               WHERE (? = '' OR EXISTS (SELECT 1 FROM seanceliste sl WHERE sl.idseance = s.idseance AND sl.idliste = ?))
                 AND (? = '' OR s.idenseignant = ?) AND (? = '' OR s.idsalle = ?) AND (? = '' OR s.date >= ?) AND (? = '' OR s.date <= ?)
               ORDER BY s.date, s.heuredebut, sa.nom""",
            (groupe_id, groupe_id, enseignant_id, enseignant_id, salle_id, salle_id, du, du, au, au))

    def choix(self, table: str) -> list[sqlite3.Row]:
        requetes = {"groupe": "SELECT idliste AS id, nom FROM liste ORDER BY nom", "enseignant": _ENSEIGNANTS,
                    "salle": "SELECT idsalle AS id, nom FROM salle ORDER BY nom"}
        return self._lire(requetes[table])

    def references(self) -> dict[str, list[sqlite3.Row]]:
        """Tout ce qu'une ligne importée peut désigner, pour la vérifier sans requête par ligne."""
        return {
            "matiere": self._lire("SELECT idmatiere AS id, nom FROM matiere"),
            "enseignant": self._lire(_ENSEIGNANTS),
            "salle": self._lire("SELECT idsalle AS id, nom FROM salle"),
            "groupe": self._lire("SELECT idliste AS id, nom FROM liste"),
            "seance": self._lire("""SELECT s.date, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin, s.type,
                                           s.idenseignant AS enseignant_id, s.idmatiere AS matiere_id, s.idsalle AS salle_id,
                                           (SELECT group_concat(idliste) FROM seanceliste sl WHERE sl.idseance = s.idseance) AS groupes FROM seance s"""),
        }

    def importer(self, acteur: CompteResponsable, seances: list[dict]) -> int:
        with self._transaction() as cx:
            for s in seances:
                id_ = cx.execute("""INSERT INTO seance(date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
                                    VALUES (:date, :heure_debut || ':00', :heure_fin || ':00', :type, :enseignant_id, :salle_id, :matiere_id)""",
                                 {k: v for k, v in s.items() if k not in ("groupes", "libelle")}).lastrowid
                cx.executemany("INSERT INTO seanceliste(idseance, idliste) VALUES (?, ?)", [(id_, g) for g in s["groupes"]])
            tracer(cx, acteur, "import", "emploi du temps", f"{len(seances)} séance(s)")
        return len(seances)

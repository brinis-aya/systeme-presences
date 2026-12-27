"""SQL de l'emploi du temps du Responsable (séances datées et leurs groupes), sur le schéma commun."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

_SEANCES = """SELECT s.idseance AS id, s.date, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin,
       s.type, s.etat, s.idmatiere AS matiere_id, s.idenseignant AS enseignant_id, s.idsalle AS salle_id,
       m.nom AS matiere, p.prenom || ' ' || p.nom AS enseignant, sa.nom AS salle,
       (SELECT group_concat(idliste) FROM seanceliste sl WHERE sl.idseance = s.idseance) AS groupes_ids,
       (SELECT group_concat(l.nom, ', ') FROM seanceliste sl JOIN liste l USING(idliste) WHERE sl.idseance = s.idseance) AS groupe,
       (EXISTS (SELECT 1 FROM presence x WHERE x.idseance = s.idseance)
        OR EXISTS (SELECT 1 FROM tentativeacces x WHERE x.idseance = s.idseance)
        OR EXISTS (SELECT 1 FROM procesverbal x WHERE x.idseance = s.idseance)
        OR EXISTS (SELECT 1 FROM notification x WHERE x.idseance = s.idseance)) AS utilisee
FROM seance s JOIN matiere m USING(idmatiere) JOIN personne p ON p.idpersonne = s.idenseignant JOIN salle sa USING(idsalle)"""


class SeancesRepository(Depot):
    def entre(self, debut: str, fin: str) -> list[sqlite3.Row]:
        return self._lire(f"{_SEANCES} WHERE s.date BETWEEN ? AND ? ORDER BY s.date, s.heuredebut, sa.nom", (debut, fin))

    def seance(self, id_: int) -> sqlite3.Row | None:
        return self._un(f"{_SEANCES} WHERE s.idseance = ?", (id_,))

    def choix(self, quoi: str) -> list[sqlite3.Row]:
        sql = {"matiere": "SELECT idmatiere AS id, nom FROM matiere ORDER BY nom",
               "salle": "SELECT idsalle AS id, nom FROM salle ORDER BY nom",
               "groupe": "SELECT idliste AS id, nom FROM liste ORDER BY nom",
               "enseignant": """SELECT p.idpersonne AS id, p.prenom || ' ' || p.nom AS nom FROM enseignant e
                                JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne)
                                WHERE u.statut = 'ACTIF' ORDER BY p.nom, p.prenom"""}
        return self._lire(sql[quoi])

    def enregistrer(self, acteur: CompteResponsable, s: dict, id_: int | None, resume: str) -> None:
        champs = (s["date"], s["heure_debut"] + ":00", s["heure_fin"] + ":00", s["type"],
                  s["enseignant_id"], s["salle_id"], s["matiere_id"])
        with self._transaction() as cx:
            if id_ is None:
                id_ = cx.execute("INSERT INTO seance(date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere) "
                                 "VALUES (?, ?, ?, ?, ?, ?, ?)", champs).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE seance SET date = ?, heuredebut = ?, heurefin = ?, type = ?, idenseignant = ?, "
                           "idsalle = ?, idmatiere = ? WHERE idseance = ?", (*champs, id_))
                cx.execute("DELETE FROM seanceliste WHERE idseance = ?", (id_,))
                action = "modification"
            cx.executemany("INSERT INTO seanceliste(idseance, idliste) VALUES (?, ?)", [(id_, g) for g in s["groupes"]])
            tracer(cx, acteur, action, "séance", resume)

    def supprimer(self, acteur: CompteResponsable, id_: int, resume: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM seanceliste WHERE idseance = ?", (id_,))
            cx.execute("DELETE FROM seance WHERE idseance = ?", (id_,))
            tracer(cx, acteur, "suppression", "séance", resume)

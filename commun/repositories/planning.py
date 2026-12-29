"""Génération des séances datées (table seance) à partir de la semaine type (table planning)."""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta

from commun.database.connexion import connecter

JOURS = ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi")   # rang depuis le dimanche


def occupee(cx: sqlite3.Connection, date: str, debut: str, fin: str, salle: int, enseignant: int, liste: int) -> bool:
    """Une séance datée utilise-t-elle déjà la salle, l'enseignant ou le groupe sur ce créneau (RG-11) ?"""
    return cx.execute(
        """SELECT 1 FROM seance s WHERE s.date = ? AND substr(s.heuredebut, 1, 5) < ? AND substr(s.heurefin, 1, 5) > ?
             AND (s.idsalle = ? OR s.idenseignant = ?
                  OR EXISTS (SELECT 1 FROM seanceliste sl WHERE sl.idseance = s.idseance AND sl.idliste = ?))""",
        (date, fin, debut, salle, enseignant, liste)).fetchone() is not None


def generer(cx: sqlite3.Connection, instant: datetime) -> int:
    """Crée les séances manquantes de la semaine en cours et de la suivante. Sans effet si déjà fait.

    Les séances déjà terminées ne sont jamais créées après coup.
    """
    if not cx.execute("SELECT 1 FROM sqlite_master WHERE name = 'planning'").fetchone():
        return 0                                     # base pas encore mise à jour
    jour = instant.date()
    dimanche = jour - timedelta(days=(jour.weekday() + 1) % 7)
    limite = instant.strftime("%Y-%m-%d %H:%M")
    lignes = cx.execute("""SELECT g.idplanning, g.jour, g.heuredebut, g.heurefin, g.type, g.idenseignant,
                                  g.idmatiere, g.idsalle, g.idliste
                           FROM planning g JOIN utilisateur u ON u.idpersonne = g.idenseignant
                           WHERE u.statut = 'ACTIF'""").fetchall()
    creees = 0
    for semaine in (dimanche, dimanche + timedelta(weeks=1)):
        for planning, nom_jour, debut, fin, type_, enseignant, matiere, salle, liste in map(tuple, lignes):
            date = (semaine + timedelta(days=JOURS.index(nom_jour))).isoformat()
            if f"{date} {fin}" <= limite:
                continue
            if cx.execute("SELECT 1 FROM seanceplanning WHERE idplanning = ? AND semaine = ?",
                          (planning, semaine.isoformat())).fetchone():
                continue
            if occupee(cx, date, debut, fin, salle, enseignant, liste):
                continue
            seance = cx.execute("INSERT INTO seance(date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (date, debut + ":00", fin + ":00", type_, enseignant, salle, matiere)).lastrowid
            cx.execute("INSERT INTO seanceliste(idseance, idliste) VALUES (?, ?)", (seance, liste))
            cx.execute("INSERT INTO seanceplanning VALUES (?, ?, ?)", (seance, planning, semaine.isoformat()))
            creees += 1
    return creees


def generer_seances(instant: datetime | None = None) -> int:
    """Appel au démarrage d'une application : une base absente ou occupée ne doit pas l'empêcher de démarrer."""
    try:
        cx = connecter()
        try:
            with cx:
                return generer(cx, instant or datetime.now())
        finally:
            cx.close()
    except Exception:
        logging.getLogger(__name__).exception("Génération des séances de la semaine impossible")
        return 0

"""Accès SQL du serveur local : décisions d'accès (EF-01 à EF-08), présences (EF-09 à EF-15), échéances (EF-16, EF-17).
Les règles sont dans serveur_local/services ; ici uniquement des lectures et des écritures en transaction."""
from __future__ import annotations

import sqlite3
from datetime import datetime

from commun.repositories.planning import generer
from commun.repositories.agent_repository import PERSONNES
from commun.repositories.base import GROUPES_DE_LA_SEANCE, Depot, duree

_SEANCE = f"""SELECT s.idseance AS id, s.date, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin,
                     s.heurearriveeenseignant AS arrivee, s.etat, m.nom || ' ' || s.type AS libelle, p.prenom || ' ' || p.nom AS enseignant,
                     COALESCE({GROUPES_DE_LA_SEANCE}, '') AS groupe, sa.nom AS salle
              FROM seance s JOIN matiere m USING(idmatiere) JOIN personne p ON p.idpersonne = s.idenseignant JOIN salle sa USING(idsalle)"""
# étudiants attendus à la séance ? : une seule fois chacun, même membres de deux groupes
_ATTENDUS = """SELECT DISTINCT a.idetudiant FROM seanceliste sl JOIN appartenance a USING(idliste)
               JOIN utilisateur u ON u.idpersonne = a.idetudiant WHERE u.statut = 'ACTIF' AND sl.idseance = ?"""
_RESPONSABLES = "SELECT r.idpersonne FROM responsabledepartement r JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF' ORDER BY r.idpersonne"
_POINT = """SELECT p.idpoint AS id, p.nom AS identifiant, p.statut = 'ACTIF' AS actif, p.idsalle AS salle_id, s.nom AS salle
            FROM pointcontrole p LEFT JOIN salle s USING(idsalle)"""


class ServeurLocalRepository(Depot):
    # ---------- lectures pour la décision ---------------------------------------------------------------
    def generer_seances(self, instant: datetime) -> None:
        with self._transaction() as cx:
            generer(cx, instant)

    def seuils(self) -> sqlite3.Row | None:
        """shortcut: seuils du premier responsable qui en a réglé ; à relier au département quand il y en aura plusieurs."""
        return self._un(f"SELECT * FROM seuil WHERE idresponsable IN ({_RESPONSABLES}) ORDER BY idresponsable LIMIT 1")

    def point(self, id_: int) -> sqlite3.Row | None:
        return self._un(f"{_POINT} WHERE p.idpoint = ?", (id_,))

    def points(self) -> list[sqlite3.Row]:
        return self._lire(f"{_POINT} ORDER BY s.nom, p.nom")

    def badge(self, uid: str) -> sqlite3.Row | None:
        """Badge portant cet UID ; type / id / personne sont vides si le badge est désactivé ou le compte supprimé."""
        return self._un(f"""SELECT b.idbadge, p.type, p.id, p.personne FROM badge b
                            LEFT JOIN ({PERSONNES}) p ON p.id = b.idpersonne AND b.statut = 'ACTIF' WHERE b.uid = ?""", (uid,))

    def badges_actifs(self) -> list[sqlite3.Row]:
        return self._lire(f"SELECT p.type, p.id, p.personne, b.uid FROM badge b JOIN ({PERSONNES}) p ON p.id = b.idpersonne "
                          "WHERE b.statut = 'ACTIF' ORDER BY p.type, p.personne")

    def seances_du_jour(self, date: str, *, salle_id: int | None = None, enseignant_id: int | None = None,
                        etudiant_id: int | None = None) -> list[sqlite3.Row]:
        return self._lire(
            f"""{_SEANCE} WHERE s.date = ? AND (? IS NULL OR s.idsalle = ?) AND (? IS NULL OR s.idenseignant = ?)
                AND (? IS NULL OR EXISTS (SELECT 1 FROM seanceliste sl JOIN appartenance a USING(idliste)
                                          WHERE sl.idseance = s.idseance AND a.idetudiant = ?))
                ORDER BY s.heuredebut""",
            (date, salle_id, salle_id, enseignant_id, enseignant_id, etudiant_id, etudiant_id))

    def presence(self, seance_id: int, etudiant_id: int) -> sqlite3.Row | None:
        return self._un("SELECT * FROM presence WHERE idseance = ? AND idetudiant = ?", (seance_id, etudiant_id))

    def derniere_entree(self, etudiant_id: int, date: str, salle_id: int) -> sqlite3.Row | None:
        """Présence de l'étudiant entré ce jour dans cette salle, pour le badgeage de sortie."""
        return self._un("""SELECT p.*, s.date AS date_seance, s.heurefin AS fin_seance FROM presence p JOIN seance s USING(idseance)
                           WHERE p.idetudiant = ? AND s.date = ? AND s.idsalle = ? AND p.heureentree IS NOT NULL
                           ORDER BY p.heureentree DESC LIMIT 1""", (etudiant_id, date, salle_id))

    def enseignant_entre(self, seance_id: int, enseignant_id: int, instant: str) -> bool:
        """Entrée au journal, y compris pour une séance « Enseignant absent » qui n'a pas d'heure d'arrivée."""
        return self._un("""SELECT COUNT(*) FROM tentativeacces t JOIN badge b USING(idbadge)
                           WHERE t.idseance = ? AND b.idpersonne = ? AND t.decision = 'AUTORISE' AND t.dateheure <= ?""",
                        (seance_id, enseignant_id, instant))[0] > 0

    def entrees_avant(self, seance_id: int, limite: str) -> int:
        return self._un("SELECT COUNT(*) FROM presence WHERE idseance = ? AND heureentree <= ?", (seance_id, limite))[0]

    def effectif(self, seance_id: int) -> int:
        return self._un(f"SELECT COUNT(*) FROM ({_ATTENDUS})", (seance_id,))[0]

    def nombre_responsables(self) -> int:
        return self._un(f"SELECT COUNT(*) FROM ({_RESPONSABLES})")[0]

    # ---------- écritures : le passage et sa trace dans la même transaction ------------------------------
    def enregistrer_tentative(self, tentative: dict, *, arrivee: bool = False, entree: tuple[int, str] | None = None) -> None:
        """tentative : colonnes de tentativeacces. arrivee : l'enseignant ouvre la séance. entree : (étudiant, statut)."""
        with self._transaction() as cx:
            cx.execute("""INSERT INTO tentativeacces(uid, dateheure, decision, motif, idbadge, idsalle, idpoint, idseance)
                          VALUES (:uid, :dateheure, :decision, :motif, :idbadge, :idsalle, :idpoint, :idseance)""", tentative)
            if arrivee:                                                   # le premier badgeage est retenu
                cx.execute("UPDATE seance SET heurearriveeenseignant = ?, etat = 'OUVERTE' WHERE idseance = ? AND heurearriveeenseignant IS NULL",
                           (tentative["dateheure"][11:], tentative["idseance"]))
            if entree:
                cx.execute("INSERT OR IGNORE INTO presence(heureentree, statut, idetudiant, idseance) VALUES (?, ?, ?, ?)",
                           (tentative["dateheure"], entree[1], entree[0], tentative["idseance"]))

    def enregistrer_sortie(self, presence: sqlite3.Row, instant: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE presence SET heuresortie = ?, dureeeffective = ? WHERE idpresence = ? AND heuresortie IS NULL",
                       (instant, duree(presence["heureentree"], instant), presence["idpresence"]))

    # ---------- échéances (idempotentes : relancées à chaque tic d'horloge) ------------------------------
    @staticmethod
    def _notifier(cx: sqlite3.Connection, type_: str, seance_id: int, instant: str, contenu: str) -> None:
        """Une notification par responsable actif (idresponsable est obligatoire)."""
        cx.execute(f"""INSERT INTO notification(contenu, dateenvoi, type, statut, idseance, idresponsable)
                       SELECT ?, ?, ?, 'NON_TRAITEE', ?, idpersonne FROM ({_RESPONSABLES})""", (contenu, instant, type_, seance_id))

    def marquer_enseignant_absent(self, seance_id: int, instant: str, message: str) -> None:
        with self._transaction() as cx:
            if cx.execute("UPDATE seance SET etat = 'ENSEIGNANT_ABSENT' WHERE idseance = ? AND etat = 'PLANIFIEE'", (seance_id,)).rowcount:
                self._notifier(cx, "ENSEIGNANT_ABSENT", seance_id, instant, message)

    def creer_pv(self, seance_id: int, instant: str, description: str, message: str) -> None:
        """Un PV par séance, attribué au premier responsable actif ; sans responsable, il sera créé dès qu'il y en aura un."""
        with self._transaction() as cx:
            if cx.execute(f"""INSERT OR IGNORE INTO procesverbal(datecreation, description, type, idseance, idresponsable)
                              SELECT ?, ?, 'ABSENCE_COLLECTIVE', ?, idpersonne FROM ({_RESPONSABLES} LIMIT 1)""",
                          (instant, description, seance_id)).rowcount:
                self._notifier(cx, "ABSENCE_COLLECTIVE", seance_id, instant, message)

    def pv_existe(self, seance_id: int) -> bool:
        return self._un("SELECT COUNT(*) FROM procesverbal WHERE idseance = ? AND type = 'ABSENCE_COLLECTIVE'", (seance_id,))[0] > 0

    def marquer_absents(self, seance_id: int) -> None:
        """Limite d'entrée dépassée : les étudiants attendus sans présence sont absents (EF-12)."""
        with self._transaction() as cx:
            cx.execute(f"INSERT OR IGNORE INTO presence(statut, idetudiant, idseance) SELECT 'ABSENT', idetudiant, ? FROM ({_ATTENDUS})",
                       (seance_id, seance_id))

    def terminer(self, seance_id: int) -> None:
        """Fin de séance : les étudiants attendus sans présence sont absents (EF-12)."""
        with self._transaction() as cx:
            cx.execute(f"INSERT OR IGNORE INTO presence(statut, idetudiant, idseance) SELECT 'ABSENT', idetudiant, ? FROM ({_ATTENDUS})",
                       (seance_id, seance_id))
            cx.execute("UPDATE seance SET etat = 'TERMINEE' WHERE idseance = ?", (seance_id,))

    # ---------- consultation (simulateur) ------------------------------------------------------------------
    def presences(self, seance_id: int) -> list[sqlite3.Row]:
        """Tous les étudiants attendus, badgés ou non."""
        return self._lire(f"""SELECT p.prenom || ' ' || p.nom AS etudiant, pr.heureentree, pr.heuresortie, pr.statut
                              FROM ({_ATTENDUS}) x JOIN personne p ON p.idpersonne = x.idetudiant
                              LEFT JOIN presence pr ON pr.idetudiant = x.idetudiant AND pr.idseance = ? ORDER BY p.nom, p.prenom""", (seance_id, seance_id))

    def notifications(self, limite: int = 50) -> list[sqlite3.Row]:
        return self._lire("""SELECT dateenvoi, type, contenu FROM notification GROUP BY idseance, type
                             ORDER BY MAX(idnotification) DESC LIMIT ?""", (limite,))

    def passages(self, point_id: int, limite: int = 50) -> list[sqlite3.Row]:
        return self._lire("""SELECT t.dateheure, t.uid, t.decision, t.motif, p.prenom || ' ' || p.nom AS personne FROM tentativeacces t
                             LEFT JOIN badge b USING(idbadge) LEFT JOIN personne p USING(idpersonne)
                             WHERE t.idpoint = ? ORDER BY t.idacces DESC LIMIT ?""", (point_id, limite))

"""Accès SQL du serveur local : décisions d'accès (EF-01 à EF-08), présences (EF-09 à EF-15), échéances (EF-16, EF-17).
Les règles sont dans serveur_local/services ; ici uniquement des lectures et des écritures en transaction."""
from __future__ import annotations

import sqlite3

from commun.repositories.agent_repository import _A_LUI, _PERSONNES
from commun.repositories.base import Depot

_SEANCE = """SELECT s.id, s.jour, s.heure_debut, s.heure_fin, s.salle_id, s.liste_id, s.enseignant_id,
                    m.nom || ' ' || t.valeur AS libelle, e.prenom || ' ' || e.nom AS enseignant, l.nom AS groupe, sa.nom AS salle
             FROM seance s JOIN matiere m ON m.id = s.matiere_id JOIN type_seance t ON t.id = s.type_id
             JOIN enseignant e ON e.id = s.enseignant_id JOIN liste l ON l.id = s.liste_id JOIN salle sa ON sa.id = s.salle_id"""


class ServeurLocalRepository(Depot):
    # ---------- lectures pour la décision ---------------------------------------------------------------
    def point(self, id_: int) -> sqlite3.Row | None:
        return self._un("""SELECT p.id, p.identifiant, p.actif, p.salle_id, s.nom AS salle
                           FROM point_controle p LEFT JOIN salle s ON s.id = p.salle_id WHERE p.id = ?""", (id_,))

    def points(self) -> list[sqlite3.Row]:
        return self._lire("""SELECT p.id, p.identifiant, p.actif, p.salle_id, s.nom AS salle
                             FROM point_controle p LEFT JOIN salle s ON s.id = p.salle_id ORDER BY s.nom, p.identifiant""")

    def porteur(self, uid: str) -> sqlite3.Row | None:
        """Personne au badge actif portant ce UID (RG-01), comptes archivés exclus."""
        return self._un(f"SELECT p.type, p.id, p.personne FROM badge b JOIN ({_PERSONNES}) p ON {_A_LUI.format(b='b')} "
                        "WHERE b.uid = ? AND b.actif = 1", (uid,))

    def uid_connu(self, uid: str) -> bool:
        return self._un("SELECT 1 FROM badge WHERE uid = ?", (uid,)) is not None

    def badges_actifs(self) -> list[sqlite3.Row]:
        return self._lire(f"SELECT p.type, p.id, p.personne, b.uid FROM badge b JOIN ({_PERSONNES}) p ON {_A_LUI.format(b='b')} "
                          "WHERE b.actif = 1 ORDER BY p.type, p.personne")

    def seances_du_jour(self, jour: str, *, salle_id: int | None = None, enseignant_id: int | None = None,
                        etudiant_id: int | None = None) -> list[sqlite3.Row]:
        return self._lire(
            f"""{_SEANCE} WHERE s.jour = ? AND (? IS NULL OR s.salle_id = ?) AND (? IS NULL OR s.enseignant_id = ?)
                AND (? IS NULL OR s.liste_id IN (SELECT liste_id FROM liste_etudiant WHERE etudiant_id = ?))
                ORDER BY s.heure_debut""",
            (jour, salle_id, salle_id, enseignant_id, enseignant_id, etudiant_id, etudiant_id))

    def seance_jour(self, seance_id: int, date: str) -> sqlite3.Row | None:
        return self._un("SELECT * FROM seance_jour WHERE seance_id = ? AND date_seance = ?", (seance_id, date))

    def pointage(self, seance_id: int, date: str, etudiant_id: int) -> sqlite3.Row | None:
        return self._un("SELECT * FROM pointage WHERE seance_id = ? AND date_seance = ? AND etudiant_id = ?",
                        (seance_id, date, etudiant_id))

    def derniere_entree(self, etudiant_id: int, date: str, salle_id: int) -> sqlite3.Row | None:
        """Pointage d'entrée de l'étudiant aujourd'hui dans cette salle, pour le badgeage de sortie."""
        return self._un("""SELECT p.* FROM pointage p JOIN seance s ON s.id = p.seance_id
                           WHERE p.etudiant_id = ? AND p.date_seance = ? AND s.salle_id = ? AND p.entree IS NOT NULL
                           ORDER BY p.entree DESC LIMIT 1""", (etudiant_id, date, salle_id))

    def entrees_avant(self, seance_id: int, date: str, limite: str) -> int:
        return self._un("SELECT COUNT(*) FROM pointage WHERE seance_id = ? AND date_seance = ? AND entree <= ?",
                        (seance_id, date, limite))[0]

    def effectif(self, liste_id: int) -> int:
        return self._un("SELECT COUNT(*) FROM liste_etudiant le JOIN etudiant_actif e ON e.id = le.etudiant_id WHERE le.liste_id = ?",
                        (liste_id,))[0]

    # ---------- écritures : le passage et sa trace dans la même transaction ------------------------------
    def enregistrer_passage(self, journal: dict, *, arrivee: tuple[int, str, str] | None = None,
                            entree: tuple[int, str, int, str, str] | None = None,
                            sortie: tuple[int, str, int, str] | None = None) -> None:
        """journal : colonnes de journal_acces. arrivee : (seance_id, date, instant).
        entree : (seance_id, date, etudiant_id, instant, statut). sortie : (seance_id, date, etudiant_id, instant)."""
        with self._transaction() as cx:
            cx.execute("""INSERT INTO journal_acces(horodatage, uid, type_personne, personne_id, personne, salle_id, salle,
                                                    point_controle_id, sens, decision, motif)
                          VALUES (:horodatage, :uid, :type_personne, :personne_id, :personne, :salle_id, :salle,
                                  :point_controle_id, :sens, :decision, :motif)""", journal)
            if arrivee:
                cx.execute("INSERT OR IGNORE INTO seance_jour(seance_id, date_seance) VALUES (?, ?)", arrivee[:2])
                cx.execute("UPDATE seance_jour SET enseignant_arrive_le = ? WHERE seance_id = ? AND date_seance = ? "
                           "AND enseignant_arrive_le IS NULL", (arrivee[2], *arrivee[:2]))
            if entree:
                cx.execute("INSERT OR IGNORE INTO seance_jour(seance_id, date_seance) VALUES (?, ?)", entree[:2])
                cx.execute("INSERT OR IGNORE INTO pointage(seance_id, date_seance, etudiant_id, entree, statut) VALUES (?,?,?,?,?)", entree)
            if sortie:
                cx.execute("UPDATE pointage SET sortie = ? WHERE seance_id = ? AND date_seance = ? AND etudiant_id = ? AND sortie IS NULL",
                           (sortie[3], *sortie[:3]))

    # ---------- échéances (idempotentes : relancées à chaque tic d'horloge) ------------------------------
    def marquer_enseignant_absent(self, seance_id: int, date: str, instant: str, message: str) -> None:
        with self._transaction() as cx:
            cx.execute("INSERT OR IGNORE INTO seance_jour(seance_id, date_seance) VALUES (?, ?)", (seance_id, date))
            cx.execute("UPDATE seance_jour SET etat = 'enseignant_absent' WHERE seance_id = ? AND date_seance = ?", (seance_id, date))
            cx.execute("INSERT OR IGNORE INTO notification(horodatage, type, seance_id, date_seance, message) "
                       "VALUES (?, 'enseignant_absent', ?, ?, ?)", (instant, seance_id, date, message))

    def creer_pv(self, pv: dict, message: str) -> None:
        with self._transaction() as cx:
            cx.execute("""INSERT OR IGNORE INTO pv_absence(horodatage, seance_id, date_seance, seance, enseignant, groupe, salle,
                                                         enseignant_arrive_le, effectif)
                          VALUES (:horodatage, :seance_id, :date_seance, :seance, :enseignant, :groupe, :salle,
                                  :enseignant_arrive_le, :effectif)""", pv)
            cx.execute("INSERT OR IGNORE INTO notification(horodatage, type, seance_id, date_seance, message) "
                       "VALUES (?, 'pv_absence_collective', ?, ?, ?)", (pv["horodatage"], pv["seance_id"], pv["date_seance"], message))

    def marquer_absents(self, seance_id: int, date: str, liste_id: int) -> None:
        with self._transaction() as cx:
            cx.execute("""INSERT OR IGNORE INTO pointage(seance_id, date_seance, etudiant_id, statut)
                          SELECT ?, ?, le.etudiant_id, 'absent' FROM liste_etudiant le
                          JOIN etudiant_actif e ON e.id = le.etudiant_id WHERE le.liste_id = ?""", (seance_id, date, liste_id))

    def marquer_sorties_non_badgees(self, seance_id: int, date: str) -> None:
        with self._transaction() as cx:
            cx.execute("""UPDATE pointage SET statut = 'sortie_non_badgee' WHERE seance_id = ? AND date_seance = ?
                          AND entree IS NOT NULL AND sortie IS NULL AND statut IN ('present', 'en_retard')""", (seance_id, date))

    # ---------- consultation (simulateur) ------------------------------------------------------------------
    def pointages(self, seance_id: int, date: str, liste_id: int) -> list[sqlite3.Row]:
        """Tous les étudiants du groupe, badgés ou non."""
        return self._lire("""SELECT e.id, e.prenom || ' ' || e.nom AS etudiant, p.entree, p.sortie, p.statut
                             FROM liste_etudiant le JOIN etudiant_actif e ON e.id = le.etudiant_id
                             LEFT JOIN pointage p ON p.etudiant_id = e.id AND p.seance_id = ? AND p.date_seance = ?
                             WHERE le.liste_id = ? ORDER BY e.nom, e.prenom""", (seance_id, date, liste_id))

    def notifications(self, limite: int = 50) -> list[sqlite3.Row]:
        return self._lire("SELECT horodatage, type, message FROM notification ORDER BY id DESC LIMIT ?", (limite,))

    def passages(self, point_id: int, limite: int = 50) -> list[sqlite3.Row]:
        return self._lire("""SELECT horodatage, personne, uid, sens, decision, motif FROM journal_acces
                             WHERE point_controle_id = ? ORDER BY id DESC LIMIT ?""", (point_id, limite))

"""Accès SQL aux comptes gérés par l'administrateur (UC20) : étudiants, enseignants, responsables.

Suppression (conflit 6) : le compte passe à SUPPRIME et son badge est désactivé ; rien n'est effacé, l'historique reste lisible.
"""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import maintenant
from commun.repositories.compte_repository import CompteRepository, creer_utilisateur
from commun.repositories.historique_repository import tracer

_BADGE = "(SELECT uid FROM badge b WHERE b.idpersonne = p.idpersonne AND b.statut = 'ACTIF') AS badge"


def desactiver_badge(cx: sqlite3.Connection, id_personne: int) -> str | None:
    """Désactive le badge actif de la personne ; retourne son UID (None s'il n'y en avait pas)."""
    b = cx.execute("SELECT idbadge, uid FROM badge WHERE idpersonne = ? AND statut = 'ACTIF'", (id_personne,)).fetchone()
    if b is None:
        return None
    cx.execute("UPDATE badge SET statut = 'DESACTIVE', datedesactivation = ? WHERE idbadge = ?", (maintenant()[:10], b["idbadge"]))
    return b["uid"]


class UtilisateurRepository(CompteRepository):
    # ---------- référentiels pour les filtres et formulaires ------------------------------------------------
    def niveaux(self) -> list[sqlite3.Row]:
        return self._lire("SELECT idniveau AS id, libelle AS nom FROM niveau ORDER BY libelle")

    def specialites(self) -> list[sqlite3.Row]:
        return self._lire("SELECT idspecialite AS id, libelle AS nom FROM specialite ORDER BY libelle")

    def groupes(self) -> list[sqlite3.Row]:
        return self._lire("""SELECT l.idliste AS id, l.nom, n.libelle AS niveau, s.libelle AS specialite
                             FROM liste l JOIN niveau n USING(idniveau) JOIN specialite s USING(idspecialite) ORDER BY l.nom""")

    # ---------- écriture commune aux trois rôles ----------------------------------------------------------
    def _enregistrer(self, cx: sqlite3.Connection, id_: int | None, login: str, v: dict, mot_de_passe_hache: str | None) -> tuple[int, str]:
        if id_ is None:
            return creer_utilisateur(cx, login, mot_de_passe_hache, v["nom"], v["prenom"], v["email"]), "création"
        cx.execute("UPDATE personne SET nom = ?, prenom = ?, email = ? WHERE idpersonne = ?", (v["nom"], v["prenom"], v["email"], id_))
        cx.execute("UPDATE utilisateur SET login = ? WHERE idpersonne = ?", (login, id_))
        return id_, "modification"

    def supprimer(self, acteur: CompteResponsable, objet: str, id_: int) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET statut = 'SUPPRIME' WHERE idpersonne = ?", (id_,))
            uid = desactiver_badge(cx, id_)
            tracer(cx, acteur, "suppression", objet, self._libelle(cx, id_) + (f" ; badge {uid} désactivé" if uid else ""))

    def changer_mot_de_passe(self, acteur: CompteResponsable, objet: str, id_: int, mot_de_passe_hache: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET motdepassehash = ?, tentativesechouees = 0, dateblocage = NULL WHERE idpersonne = ?", (mot_de_passe_hache, id_))
            tracer(cx, acteur, "nouveau mot de passe", objet, self._libelle(cx, id_))

    @staticmethod
    def _libelle(cx: sqlite3.Connection, id_: int) -> str:
        r = cx.execute("SELECT u.login, p.prenom, p.nom FROM utilisateur u JOIN personne p USING(idpersonne) WHERE idpersonne = ?", (id_,)).fetchone()
        return f"{r[0]} – {r[1]} {r[2]}".strip()

    # ---------- étudiants ------------------------------------------------------------------------------
    def lister_etudiants(self, texte: str = "", niveau_id: str = "", specialite_id: str = "", groupe_id: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            f"""SELECT p.idpersonne AS id, e.matricule, p.nom, p.prenom, p.email,
                       (SELECT group_concat(DISTINCT v.niveau) FROM vueetudiant v WHERE v.idetudiant = p.idpersonne) AS niveau,
                       (SELECT group_concat(DISTINCT v.specialite) FROM vueetudiant v WHERE v.idetudiant = p.idpersonne) AS specialite,
                       (SELECT group_concat(nom, ', ') FROM (SELECT l.nom FROM appartenance a JOIN liste l USING(idliste)
                                                             WHERE a.idetudiant = p.idpersonne ORDER BY l.nom)) AS groupes,
                       (SELECT min(idliste) FROM appartenance a WHERE a.idetudiant = p.idpersonne) AS groupe_id,
                       {_BADGE}, instr(u.motdepassehash, '$') > 0 AS a_mot_de_passe
                FROM etudiant e JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne)
                WHERE u.statut = 'ACTIF'
                  AND (e.matricule LIKE ? OR p.nom LIKE ? OR p.prenom LIKE ? OR (p.prenom || ' ' || p.nom) LIKE ?)
                  AND EXISTS (SELECT 1 FROM (SELECT 1) LEFT JOIN appartenance a ON a.idetudiant = p.idpersonne LEFT JOIN liste l USING(idliste)
                              WHERE (? = '' OR l.idniveau = ?) AND (? = '' OR l.idspecialite = ?) AND (? = '' OR l.idliste = ?))
                ORDER BY p.nom, p.prenom""",
            (motif, motif, motif, motif, niveau_id, niveau_id, specialite_id, specialite_id, groupe_id, groupe_id))

    def enregistrer_etudiant(self, acteur: CompteResponsable, id_: int | None, v: dict, groupe_id: int, mot_de_passe_hache: str | None) -> int:
        """Crée ou modifie ; retire l'étudiant des groupes d'un autre niveau ou d'une autre spécialité (conflit 11)."""
        with self._transaction() as cx:
            id_, action = self._enregistrer(cx, id_, v["matricule"], v, mot_de_passe_hache)
            cx.execute("INSERT INTO etudiant(idpersonne, matricule) VALUES (?, ?) ON CONFLICT(idpersonne) DO UPDATE SET matricule = excluded.matricule",
                       (id_, v["matricule"]))
            cx.execute("""DELETE FROM appartenance WHERE idetudiant = ? AND idliste NOT IN (SELECT l.idliste FROM liste l
                          JOIN liste choisi ON choisi.idniveau = l.idniveau AND choisi.idspecialite = l.idspecialite WHERE choisi.idliste = ?)""", (id_, groupe_id))
            cx.execute("INSERT OR IGNORE INTO appartenance(idetudiant, idliste) VALUES (?, ?)", (id_, groupe_id))
            tracer(cx, acteur, action, "étudiant", self._libelle(cx, id_))
            return id_

    # ---------- enseignants ------------------------------------------------------------------------------
    def lister_enseignants(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            f"""SELECT p.idpersonne AS id, p.nom, p.prenom, p.email, u.login AS username, e.grade,
                       (SELECT COUNT(*) FROM seance s WHERE s.idenseignant = p.idpersonne) AS seances,
                       (SELECT COUNT(*) FROM seance s WHERE s.idenseignant = p.idpersonne AND s.etat = 'PLANIFIEE') AS seances_planifiees, {_BADGE}
                FROM enseignant e JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne)
                WHERE u.statut = 'ACTIF' AND (p.nom LIKE ? OR p.prenom LIKE ? OR p.email LIKE ? OR u.login LIKE ? OR (p.prenom || ' ' || p.nom) LIKE ?)
                ORDER BY p.nom, p.prenom""", (motif,) * 5)

    def enregistrer_enseignant(self, acteur: CompteResponsable, id_: int | None, v: dict, mot_de_passe_hache: str | None) -> int:
        with self._transaction() as cx:
            id_, action = self._enregistrer(cx, id_, v["username"], v, mot_de_passe_hache)
            cx.execute("INSERT INTO enseignant(idpersonne, grade) VALUES (?, ?) ON CONFLICT(idpersonne) DO UPDATE SET grade = excluded.grade",
                       (id_, v.get("grade") or None))
            tracer(cx, acteur, action, "enseignant", self._libelle(cx, id_))
            return id_

    # ---------- responsables -----------------------------------------------------------------------------
    def lister_responsables(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire("""SELECT p.idpersonne AS id, u.login AS username, p.nom, p.prenom, p.email
                             FROM responsabledepartement r JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne)
                             WHERE u.statut = 'ACTIF' AND (u.login LIKE ? OR p.nom LIKE ? OR p.prenom LIKE ? OR COALESCE(p.email, '') LIKE ?)
                             ORDER BY u.login""", (motif,) * 4)

    def enregistrer_responsable(self, acteur: CompteResponsable, id_: int | None, v: dict, mot_de_passe_hache: str | None) -> int:
        with self._transaction() as cx:
            id_, action = self._enregistrer(cx, id_, v["username"], v, mot_de_passe_hache)
            cx.execute("INSERT OR IGNORE INTO responsabledepartement VALUES (?)", (id_,))
            tracer(cx, acteur, action, "responsable", self._libelle(cx, id_))
            return id_

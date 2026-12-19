"""Accès SQL aux comptes gérés par l'administrateur (UC20) : étudiants, enseignants, responsables.

Suppression : un étudiant ou un enseignant qui a un historique (présences, séances) est archivé
(etudiant_archive / enseignant_archive) au lieu d'être effacé, car les clés étrangères d'origine sont en
ON DELETE CASCADE et effaceraient cet historique.
"""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot, maintenant
from commun.repositories.historique_repository import tracer


def _desactiver_badges(cx: sqlite3.Connection, colonne: str, id_: int) -> None:
    cx.execute(f"UPDATE badge SET actif = 0, desactive_le = ?, motif_desactivation = 'compte supprimé' WHERE {colonne} = ? AND actif = 1",
               (maintenant(), id_))


class UtilisateurRepository(Depot):
    # ---------- référentiels pour les formulaires ---------------------------------------------------------
    def niveaux(self) -> list[sqlite3.Row]:
        return self._lire("SELECT id, nom FROM niveau ORDER BY nom")

    def specialites(self) -> list[sqlite3.Row]:
        return self._lire("SELECT id, nom FROM specialite ORDER BY nom")

    def groupes(self) -> list[sqlite3.Row]:
        return self._lire("""SELECT l.id, l.nom, l.niveau_id, l.specialite_id, n.nom AS niveau, s.nom AS specialite
                             FROM liste l JOIN niveau n ON n.id = l.niveau_id JOIN specialite s ON s.id = l.specialite_id ORDER BY l.nom""")

    # ---------- étudiants ------------------------------------------------------------------------------
    def lister_etudiants(self, texte: str = "", niveau_id: str = "", specialite_id: str = "", groupe_id: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT e.id, e.matricule, e.nom, e.prenom, e.niveau_id, n.nom AS niveau, e.specialite_id, s.nom AS specialite,
                      (SELECT group_concat(l.nom, ', ') FROM liste_etudiant le JOIN liste l ON l.id = le.liste_id WHERE le.etudiant_id = e.id) AS groupes,
                      (SELECT min(liste_id) FROM liste_etudiant le WHERE le.etudiant_id = e.id) AS groupe_id,
                      (SELECT uid FROM badge b WHERE b.etudiant_id = e.id AND b.actif = 1) AS badge,
                      EXISTS (SELECT 1 FROM etudiant_compte c WHERE c.etudiant_id = e.id) AS a_compte
               FROM etudiant_actif e JOIN niveau n ON n.id = e.niveau_id JOIN specialite s ON s.id = e.specialite_id
               WHERE (e.matricule LIKE ? OR e.nom LIKE ? OR e.prenom LIKE ? OR (e.prenom || ' ' || e.nom) LIKE ?)
                 AND (? = '' OR e.niveau_id = ?) AND (? = '' OR e.specialite_id = ?)
                 AND (? = '' OR EXISTS (SELECT 1 FROM liste_etudiant le WHERE le.etudiant_id = e.id AND le.liste_id = ?))
               ORDER BY e.nom, e.prenom""",
            (motif, motif, motif, motif, niveau_id, niveau_id, specialite_id, specialite_id, groupe_id, groupe_id))

    def etudiant_par_matricule(self, matricule: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("""SELECT e.id, EXISTS (SELECT 1 FROM etudiant_archive a WHERE a.etudiant_id = e.id) AS archive
                           FROM etudiant e WHERE e.matricule = ? AND e.id IS NOT ?""", (matricule, sauf_id))

    def enregistrer_etudiant(self, acteur: CompteResponsable, id_: int | None, v: dict, groupe_id: int | None,
                             mot_de_passe_hache: str | None) -> int:
        """Crée ou modifie ; retire l'étudiant des groupes d'un autre niveau / d'une autre spécialité (RG-12)."""
        with self._transaction() as cx:
            champs = (v["matricule"], v["nom"], v["prenom"], v["niveau_id"], v["specialite_id"])
            if id_ is None:
                id_ = cx.execute("INSERT INTO etudiant(matricule, nom, prenom, niveau_id, specialite_id) VALUES (?,?,?,?,?)", champs).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE etudiant SET matricule = ?, nom = ?, prenom = ?, niveau_id = ?, specialite_id = ? WHERE id = ?", (*champs, id_))
                action = "modification"
            cx.execute("""DELETE FROM liste_etudiant WHERE etudiant_id = ? AND liste_id IN
                          (SELECT id FROM liste WHERE niveau_id <> ? OR specialite_id <> ?)""", (id_, v["niveau_id"], v["specialite_id"]))
            if groupe_id:
                cx.execute("INSERT OR IGNORE INTO liste_etudiant(liste_id, etudiant_id) VALUES (?, ?)", (groupe_id, id_))
            if mot_de_passe_hache:
                cx.execute("INSERT INTO etudiant_compte(etudiant_id, mot_de_passe) VALUES (?, ?) "
                           "ON CONFLICT(etudiant_id) DO UPDATE SET mot_de_passe = excluded.mot_de_passe", (id_, mot_de_passe_hache))
            tracer(cx, acteur, action, "étudiant", f"{v['matricule']} – {v['prenom']} {v['nom']}")
            return id_

    def changer_mot_de_passe_etudiant(self, acteur: CompteResponsable, id_: int, mot_de_passe_hache: str) -> None:
        with self._transaction() as cx:
            cx.execute("INSERT INTO etudiant_compte(etudiant_id, mot_de_passe) VALUES (?, ?) "
                       "ON CONFLICT(etudiant_id) DO UPDATE SET mot_de_passe = excluded.mot_de_passe", (id_, mot_de_passe_hache))
            m = cx.execute("SELECT matricule FROM etudiant WHERE id = ?", (id_,)).fetchone()
            tracer(cx, acteur, "nouveau mot de passe", "étudiant", m[0] if m else str(id_))

    def supprimer_etudiant(self, acteur: CompteResponsable, id_: int) -> bool:
        """Retourne True si l'étudiant a été archivé (historique de présences conservé), False s'il a été effacé."""
        with self._transaction() as cx:
            e = cx.execute("SELECT matricule, prenom, nom FROM etudiant WHERE id = ?", (id_,)).fetchone()
            historique = cx.execute("SELECT EXISTS (SELECT 1 FROM presence WHERE etudiant_id = ?)", (id_,)).fetchone()[0]
            if historique:
                cx.execute("INSERT OR IGNORE INTO etudiant_archive(etudiant_id, archive_le) VALUES (?, ?)", (id_, maintenant()))
                cx.execute("DELETE FROM liste_etudiant WHERE etudiant_id = ?", (id_,))
                cx.execute("DELETE FROM etudiant_compte WHERE etudiant_id = ?", (id_,))
                _desactiver_badges(cx, "etudiant_id", id_)
            else:
                cx.execute("DELETE FROM etudiant WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "étudiant",
                   f"{e[0]} – {e[1]} {e[2]}" + (" (archivé : présences conservées)" if historique else "") if e else str(id_))
            return bool(historique)

    # ---------- enseignants ------------------------------------------------------------------------------
    def lister_enseignants(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT e.id, e.nom, e.prenom, e.email, e.username,
                      (SELECT COUNT(*) FROM seance WHERE enseignant_id = e.id) AS seances,
                      (SELECT uid FROM badge b WHERE b.enseignant_id = e.id AND b.actif = 1) AS badge
               FROM enseignant_actif e
               WHERE e.nom LIKE ? OR e.prenom LIKE ? OR e.email LIKE ? OR e.username LIKE ? OR (e.prenom || ' ' || e.nom) LIKE ?
               ORDER BY e.nom, e.prenom""", (motif,) * 5)

    def enseignant_existant(self, email: str, username: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("SELECT id, email, username FROM enseignant WHERE (email = ? OR username = ?) AND id IS NOT ?", (email, username, sauf_id))

    def enregistrer_enseignant(self, acteur: CompteResponsable, id_: int | None, v: dict, mot_de_passe_hache: str | None) -> int:
        with self._transaction() as cx:
            champs = (v["nom"], v["prenom"], v["email"], v["username"])
            if id_ is None:
                id_ = cx.execute("INSERT INTO enseignant(nom, prenom, email, username, mot_de_passe) VALUES (?,?,?,?,?)",
                                 (*champs, mot_de_passe_hache)).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE enseignant SET nom = ?, prenom = ?, email = ?, username = ? WHERE id = ?", (*champs, id_))
                action = "modification"
            tracer(cx, acteur, action, "enseignant", f"{v['username']} – {v['prenom']} {v['nom']}")
            return id_

    def supprimer_enseignant(self, acteur: CompteResponsable, id_: int) -> bool:
        """True : archivé (il a des séances, que la suppression effacerait en cascade) ; False : effacé."""
        with self._transaction() as cx:
            e = cx.execute("SELECT username FROM enseignant WHERE id = ?", (id_,)).fetchone()
            historique = cx.execute("SELECT EXISTS (SELECT 1 FROM seance WHERE enseignant_id = ?)", (id_,)).fetchone()[0]
            if historique:
                cx.execute("INSERT OR IGNORE INTO enseignant_archive(enseignant_id, archive_le) VALUES (?, ?)", (id_, maintenant()))
                # mot de passe invalidé : la connexion est refusée même par un code qui ignorerait enseignant_archive
                cx.execute("UPDATE enseignant SET mot_de_passe = 'compte_archive' WHERE id = ?", (id_,))
                _desactiver_badges(cx, "enseignant_id", id_)
            else:
                cx.execute("DELETE FROM enseignant WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "enseignant", (e[0] if e else str(id_)) + (" (archivé : séances conservées)" if historique else ""))
            return bool(historique)

    # ---------- responsables -----------------------------------------------------------------------------
    def lister_responsables(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire("""SELECT id, username, nom, prenom, email FROM responsable
                             WHERE username LIKE ? OR COALESCE(nom, '') LIKE ? OR COALESCE(prenom, '') LIKE ? OR COALESCE(email, '') LIKE ?
                             ORDER BY username""", (motif,) * 4)

    def responsable_par_username(self, username: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("SELECT id FROM responsable WHERE lower(username) = lower(?) AND id IS NOT ?", (username, sauf_id))

    def enregistrer_responsable(self, acteur: CompteResponsable, id_: int | None, v: dict, mot_de_passe_hache: str | None) -> int:
        with self._transaction() as cx:
            champs = (v["username"], v["nom"] or None, v["prenom"] or None, v["email"] or None)
            if id_ is None:
                id_ = cx.execute("INSERT INTO responsable(username, nom, prenom, email, mot_de_passe) VALUES (?,?,?,?,?)",
                                 (*champs, mot_de_passe_hache)).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE responsable SET username = ?, nom = ?, prenom = ?, email = ? WHERE id = ?", (*champs, id_))
                action = "modification"
            tracer(cx, acteur, action, "responsable", v["username"])
            return id_

    def supprimer_responsable(self, acteur: CompteResponsable, id_: int) -> None:
        with self._transaction() as cx:
            u = cx.execute("SELECT username FROM responsable WHERE id = ?", (id_,)).fetchone()
            cx.execute("DELETE FROM responsable WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "responsable", u[0] if u else str(id_))

    # ---------- mots de passe (enseignant, responsable) ------------------------------------------------------
    def changer_mot_de_passe(self, acteur: CompteResponsable, table: str, id_: int, mot_de_passe_hache: str) -> None:
        if table not in ("enseignant", "responsable"):
            raise ValueError(f"Table non autorisée : {table}")
        with self._transaction() as cx:
            cx.execute(f"UPDATE {table} SET mot_de_passe = ? WHERE id = ?", (mot_de_passe_hache, id_))
            u = cx.execute(f"SELECT username FROM {table} WHERE id = ?", (id_,)).fetchone()
            tracer(cx, acteur, "nouveau mot de passe", table, u[0] if u else str(id_))

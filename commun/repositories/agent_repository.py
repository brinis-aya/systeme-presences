"""Accès SQL aux agents de service (UC21) et aux badges RFID (UC22, UC23)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot, maintenant
from commun.repositories.historique_repository import tracer

COLONNE_PORTEUR = {"etudiant": "etudiant_id", "enseignant": "enseignant_id", "agent": "agent_id"}

# Toutes les personnes qui badgent, avec leur badge actif (comptes archivés exclus).
_PERSONNES = """
    SELECT 'etudiant' AS type, e.id, e.prenom || ' ' || e.nom AS personne, e.matricule AS reference FROM etudiant_actif e
    UNION ALL SELECT 'enseignant', e.id, e.prenom || ' ' || e.nom, e.username FROM enseignant_actif e
    UNION ALL SELECT 'agent', a.id, a.prenom || ' ' || a.nom, COALESCE(a.fonction, 'agent') FROM agent a"""
# le badge {b} appartient à la personne p
_A_LUI = ("((p.type = 'etudiant' AND {b}.etudiant_id = p.id) OR (p.type = 'enseignant' AND {b}.enseignant_id = p.id) "
          "OR (p.type = 'agent' AND {b}.agent_id = p.id))")


def _inserer_badge(cx: sqlite3.Connection, type_: str, id_: int, uid: str) -> None:
    colonne = COLONNE_PORTEUR[type_]
    cx.execute(f"UPDATE badge SET actif = 0, desactive_le = ?, motif_desactivation = 'remplacé' WHERE {colonne} = ? AND actif = 1",
               (maintenant(), id_))
    cx.execute(f"INSERT INTO badge(uid, {colonne}, associe_le) VALUES (?, ?, ?)", (uid, id_, maintenant()))


class AgentRepository(Depot):
    # ---------- agents --------------------------------------------------------------------------------
    def lister_agents(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT a.id, a.nom, a.prenom, a.telephone, a.fonction,
                      (SELECT uid FROM badge b WHERE b.agent_id = a.id AND b.actif = 1) AS badge
               FROM agent a WHERE a.nom LIKE ? OR a.prenom LIKE ? OR COALESCE(a.fonction, '') LIKE ? OR COALESCE(a.telephone, '') LIKE ?
               ORDER BY a.nom, a.prenom""", (motif,) * 4)

    def agent_existant(self, nom: str, prenom: str, telephone: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("""SELECT id FROM agent WHERE lower(nom) = lower(?) AND lower(prenom) = lower(?)
                           AND COALESCE(telephone, '') = ? AND id IS NOT ?""", (nom, prenom, telephone, sauf_id))

    def enregistrer_agent(self, acteur: CompteResponsable, id_: int | None, v: dict) -> int:
        with self._transaction() as cx:
            champs = (v["nom"], v["prenom"], v.get("telephone") or None, v.get("fonction") or None)
            if id_ is None:
                id_ = cx.execute("INSERT INTO agent(nom, prenom, telephone, fonction) VALUES (?,?,?,?)", champs).lastrowid
                action = "création"
            else:
                cx.execute("UPDATE agent SET nom = ?, prenom = ?, telephone = ?, fonction = ? WHERE id = ?", (*champs, id_))
                action = "modification"
            tracer(cx, acteur, action, "agent", f"{v['prenom']} {v['nom']}")
            return id_

    def importer_agents(self, acteur: CompteResponsable, agents: list[dict]) -> int:
        with self._transaction() as cx:
            for v in agents:
                id_ = cx.execute("INSERT INTO agent(nom, prenom, telephone, fonction) VALUES (?,?,?,?)",
                                 (v["nom"], v["prenom"], v.get("telephone") or None, v.get("fonction") or None)).lastrowid
                if v.get("uid"):
                    _inserer_badge(cx, "agent", id_, v["uid"])
            tracer(cx, acteur, "import", "agent", f"{len(agents)} agent(s) : " + ", ".join(f"{v['prenom']} {v['nom']}" for v in agents))
        return len(agents)

    def supprimer_agent(self, acteur: CompteResponsable, id_: int) -> bool:
        with self._transaction() as cx:
            a = cx.execute("SELECT prenom, nom FROM agent WHERE id = ?", (id_,)).fetchone()
            if a is None:
                return False
            cx.execute("DELETE FROM agent WHERE id = ?", (id_,))          # ses badges partent avec lui ; le journal garde ses passages
            tracer(cx, acteur, "suppression", "agent", f"{a[0]} {a[1]}")
            return True

    # ---------- badges --------------------------------------------------------------------------------
    def personnes(self, texte: str = "", type_: str = "", etat: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            f"""SELECT p.type, p.id, p.personne, p.reference, b.uid AS badge, b.associe_le,
                       (SELECT COUNT(*) FROM badge x WHERE x.actif = 0 AND {_A_LUI.format(b="x")}) AS anciens
                FROM ({_PERSONNES}) p LEFT JOIN badge b ON b.actif = 1 AND {_A_LUI.format(b="b")}
                WHERE (p.personne LIKE ? OR p.reference LIKE ? OR COALESCE(b.uid, '') LIKE ?)
                  AND (? = '' OR p.type = ?)
                  AND (? = '' OR (? = 'avec' AND b.uid IS NOT NULL) OR (? = 'sans' AND b.uid IS NULL))
                ORDER BY p.personne""",
            (motif, motif, motif, type_, type_, etat, etat, etat))

    def porteur_du_uid(self, uid: str) -> sqlite3.Row | None:
        """Personne qui porte ce UID sur un badge actif (RG-01)."""
        return self._un(f"""SELECT p.type, p.id, p.personne FROM badge b JOIN ({_PERSONNES}) p
                            ON {_A_LUI.format(b="b")}
                            WHERE b.uid = ? AND b.actif = 1""", (uid,))

    def uid_actif(self, uid: str) -> bool:
        return self._un("SELECT 1 FROM badge WHERE uid = ? AND actif = 1", (uid,)) is not None

    def uid_declare_perdu(self, uid: str) -> bool:
        return self._un("SELECT 1 FROM badge WHERE uid = ? AND motif_desactivation = 'perdu'", (uid,)) is not None

    def associer(self, acteur: CompteResponsable, type_: str, id_: int, uid: str, libelle: str) -> None:
        with self._transaction() as cx:
            _inserer_badge(cx, type_, id_, uid)
            tracer(cx, acteur, "association", "badge", f"{uid} -> {libelle} ({type_})")

    def desactiver(self, acteur: CompteResponsable, type_: str, id_: int, libelle: str, motif: str = "perdu") -> str | None:
        """Désactive le badge actif de la personne ; retourne son UID (None s'il n'y en avait pas)."""
        colonne = COLONNE_PORTEUR[type_]
        with self._transaction() as cx:
            b = cx.execute(f"SELECT id, uid FROM badge WHERE {colonne} = ? AND actif = 1", (id_,)).fetchone()
            if b is None:
                return None
            cx.execute("UPDATE badge SET actif = 0, desactive_le = ?, motif_desactivation = ? WHERE id = ?", (maintenant(), motif, b["id"]))
            tracer(cx, acteur, "désactivation", "badge", f"{b['uid']} de {libelle} ({motif})")
            return b["uid"]

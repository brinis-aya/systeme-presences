"""Accès SQL aux agents de service (UC21) et aux badges RFID (UC22, UC23)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot, maintenant
from commun.repositories.compte_repository import creer_personne
from commun.repositories.historique_repository import tracer
from commun.repositories.utilisateur_repository import desactiver_badge

# Toutes les personnes qui badgent (comptes supprimés exclus) ; leur badge : badge.idpersonne = id.
PERSONNES = """
    SELECT 'etudiant' AS type, p.idpersonne AS id, p.prenom || ' ' || p.nom AS personne, e.matricule AS reference
    FROM etudiant e JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF'
    UNION ALL SELECT 'enseignant', p.idpersonne, p.prenom || ' ' || p.nom, u.login
    FROM enseignant e JOIN personne p USING(idpersonne) JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF'
    UNION ALL SELECT 'agent', p.idpersonne, p.prenom || ' ' || p.nom, COALESCE(p.telephone, '')
    FROM agentservice a JOIN personne p USING(idpersonne)"""


def _associer(cx: sqlite3.Connection, id_: int, uid: str) -> None:
    """Badge neuf (remplace le badge actif) ou réactivation d'un ancien badge de la même personne (conflit 10)."""
    if cx.execute("UPDATE badge SET statut = 'ACTIF', datedesactivation = NULL WHERE uid = ? AND idpersonne = ?", (uid, id_)).rowcount:
        return
    desactiver_badge(cx, id_)
    cx.execute("INSERT INTO badge(uid, dateattribution, statut, idpersonne) VALUES (?, ?, 'ACTIF', ?)", (uid, maintenant()[:10], id_))


class AgentRepository(Depot):
    # ---------- agents --------------------------------------------------------------------------------
    def lister_agents(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT p.idpersonne AS id, p.nom, p.prenom, p.telephone,
                      (SELECT uid FROM badge b WHERE b.idpersonne = p.idpersonne AND b.statut = 'ACTIF') AS badge
               FROM agentservice a JOIN personne p USING(idpersonne)
               WHERE p.nom LIKE ? OR p.prenom LIKE ? OR COALESCE(p.telephone, '') LIKE ? ORDER BY p.nom, p.prenom""", (motif,) * 3)

    def agent_existant(self, nom: str, prenom: str, telephone: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un("""SELECT p.idpersonne AS id FROM agentservice a JOIN personne p USING(idpersonne)
                           WHERE lower(p.nom) = lower(?) AND lower(p.prenom) = lower(?)
                             AND COALESCE(p.telephone, '') = ? AND p.idpersonne IS NOT ?""", (nom, prenom, telephone, sauf_id))

    @staticmethod
    def _creer(cx: sqlite3.Connection, v: dict) -> int:
        id_ = creer_personne(cx, v["nom"], v["prenom"], telephone=v.get("telephone"))
        cx.execute("INSERT INTO agentservice VALUES (?)", (id_,))
        return id_

    def enregistrer_agent(self, acteur: CompteResponsable, id_: int | None, v: dict) -> int:
        with self._transaction() as cx:
            if id_ is None:
                id_, action = self._creer(cx, v), "création"
            else:
                cx.execute("UPDATE personne SET nom = ?, prenom = ?, telephone = ? WHERE idpersonne = ?", (v["nom"], v["prenom"], v.get("telephone") or None, id_))
                action = "modification"
            tracer(cx, acteur, action, "agent", f"{v['prenom']} {v['nom']}")
            return id_

    def importer_agents(self, acteur: CompteResponsable, agents: list[dict]) -> int:
        with self._transaction() as cx:
            for v in agents:
                id_ = self._creer(cx, v)
                if v.get("uid"):
                    _associer(cx, id_, v["uid"])
            tracer(cx, acteur, "import", "agent", f"{len(agents)} agent(s) : " + ", ".join(f"{v['prenom']} {v['nom']}" for v in agents))
        return len(agents)

    def supprimer_agent(self, acteur: CompteResponsable, id_: int) -> bool:
        """La personne et son badge (désactivé) restent : le journal des accès les désigne."""
        with self._transaction() as cx:
            if not cx.execute("DELETE FROM agentservice WHERE idpersonne = ?", (id_,)).rowcount:
                return False
            desactiver_badge(cx, id_)
            p = cx.execute("SELECT prenom, nom FROM personne WHERE idpersonne = ?", (id_,)).fetchone()
            tracer(cx, acteur, "suppression", "agent", f"{p[0]} {p[1]}")
            return True

    # ---------- badges --------------------------------------------------------------------------------
    def personnes(self, texte: str = "", type_: str = "", etat: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            f"""SELECT p.type, p.id, p.personne, p.reference, b.uid AS badge, b.dateattribution AS associe_le,
                       (SELECT group_concat(uid, ', ') FROM badge x WHERE x.statut = 'DESACTIVE' AND x.idpersonne = p.id) AS anciens
                FROM ({PERSONNES}) p LEFT JOIN badge b ON b.statut = 'ACTIF' AND b.idpersonne = p.id
                WHERE (p.personne LIKE ? OR p.reference LIKE ? OR COALESCE(b.uid, '') LIKE ?)
                  AND (? = '' OR p.type = ?)
                  AND (? = '' OR (? = 'avec' AND b.uid IS NOT NULL) OR (? = 'sans' AND b.uid IS NULL))
                ORDER BY p.personne""",
            (motif, motif, motif, type_, type_, etat, etat, etat))

    def badge(self, uid: str) -> sqlite3.Row | None:
        """Badge portant cet UID (unique, actif ou non) et la personne à qui il a été attribué, même supprimée."""
        return self._un("""SELECT b.statut = 'ACTIF' AS actif, b.idpersonne AS id, p.prenom || ' ' || p.nom AS personne
                           FROM badge b JOIN personne p USING(idpersonne) WHERE b.uid = ?""", (uid,))

    def badge_actif(self, id_: int) -> str | None:
        r = self._un("SELECT uid FROM badge WHERE idpersonne = ? AND statut = 'ACTIF'", (id_,))
        return r[0] if r else None

    def associer(self, acteur: CompteResponsable, type_: str, id_: int, uid: str, libelle: str) -> None:
        with self._transaction() as cx:
            _associer(cx, id_, uid)
            tracer(cx, acteur, "association", "badge", f"{uid} -> {libelle} ({type_})")

    def desactiver(self, acteur: CompteResponsable, id_: int, libelle: str, motif: str = "perdu") -> str | None:
        with self._transaction() as cx:
            uid = desactiver_badge(cx, id_)
            if uid:
                tracer(cx, acteur, "désactivation", "badge", f"{uid} de {libelle} ({motif})")
            return uid

"""SQL du Responsable : listes d'étudiants (et leurs membres) et matières, sur le schéma commun.

Chaque écriture est faite dans une transaction et tracée dans historiqueaction.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer
from commun.repositories.planning import JOURS, generer

_ACTIFS = "etudiant e JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne) WHERE u.statut = 'ACTIF'"
_ETUDIANT = "e.idpersonne AS id, e.matricule, p.nom, p.prenom"
# identifiant affiché dans le formulaire -> (graphie de l'écran, valeur de la base)
TYPES = {1: ("COUR", "COURS"), 2: ("TD", "TD"), 3: ("TP", "TP")}
_ENSEIGNANTS = """SELECT p.idpersonne AS id, u.login AS username, p.email, p.prenom || ' ' || p.nom AS nom
                  FROM enseignant e JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne)
                  WHERE u.statut = 'ACTIF' ORDER BY p.nom, p.prenom"""


class PedagogieRepository(Depot):
    def choix(self, quoi: str) -> list:
        if quoi == "type":
            return [{"id": i, "nom": ecran} for i, (ecran, _) in TYPES.items()]
        sql = {"enseignant": _ENSEIGNANTS,
               "salle": "SELECT idsalle AS id, nom FROM salle ORDER BY nom",
               "groupe": "SELECT idliste AS id, nom FROM liste ORDER BY nom",
               "niveau": "SELECT idniveau AS id, libelle AS nom FROM niveau ORDER BY libelle",
               "specialite": "SELECT idspecialite AS id, libelle AS nom FROM specialite ORDER BY libelle",
               "matiere": "SELECT idmatiere AS id, nom FROM matiere ORDER BY nom"}
        return self._lire(sql[quoi])

    # ---------- listes ----------
    def lister_groupes(self, texte: str = "", niveau_id: int | None = None,
                       specialite_id: int | None = None) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT l.idliste AS id, l.nom, l.idniveau AS niveau_id, l.idspecialite AS specialite_id,
                      n.libelle AS niveau, sp.libelle AS specialite,
                      (SELECT COUNT(*) FROM appartenance a JOIN utilisateur u ON u.idpersonne = a.idetudiant
                        WHERE a.idliste = l.idliste AND u.statut = 'ACTIF') AS effectif,
                      (SELECT COUNT(*) FROM seanceliste sl WHERE sl.idliste = l.idliste) AS seances
               FROM liste l JOIN niveau n USING(idniveau) JOIN specialite sp USING(idspecialite)
               WHERE l.nom LIKE ? AND (? IS NULL OR l.idniveau = ?) AND (? IS NULL OR l.idspecialite = ?)
               ORDER BY l.nom""",
            (f"%{texte}%", niveau_id, niveau_id, specialite_id, specialite_id))

    def groupe(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT idliste AS id, nom FROM liste WHERE idliste = ?", (id_,))

    def nom_groupe_pris(self, nom: str, sauf_id: int | None = None) -> bool:
        return self._un("SELECT 1 FROM liste WHERE lower(nom) = lower(?) AND idliste IS NOT ?", (nom, sauf_id)) is not None

    def utilisations_groupe(self, id_: int) -> tuple[int, int]:
        """(séances, rapports). Le schéma commun n'a pas de table de rapports."""
        return self._un("SELECT (SELECT COUNT(*) FROM seanceliste WHERE idliste = ?) "
                        "+ (SELECT COUNT(*) FROM planning WHERE idliste = ?)", (id_, id_))[0], 0

    def creer_groupe(self, acteur: CompteResponsable, nom: str, niveau_id: int, specialite_id: int) -> int:
        with self._transaction() as cx:
            id_ = cx.execute("INSERT INTO liste(nom, idniveau, idspecialite) VALUES (?, ?, ?)",
                             (nom, niveau_id, specialite_id)).lastrowid
            tracer(cx, acteur, "création", "liste", nom)
            return id_

    def modifier_groupe(self, acteur: CompteResponsable, id_: int, nom: str, niveau_id: int, specialite_id: int) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE liste SET nom = ?, idniveau = ?, idspecialite = ? WHERE idliste = ?",
                       (nom, niveau_id, specialite_id, id_))
            tracer(cx, acteur, "modification", "liste", nom)

    def supprimer_groupe(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM appartenance WHERE idliste = ?", (id_,))
            cx.execute("DELETE FROM liste WHERE idliste = ?", (id_,))
            tracer(cx, acteur, "suppression", "liste", nom)

    # ---------- membres ----------
    def membres(self, liste_id: int) -> list[sqlite3.Row]:
        return self._lire(f"SELECT {_ETUDIANT} FROM {_ACTIFS} AND e.idpersonne IN "
                          "(SELECT idetudiant FROM appartenance WHERE idliste = ?) ORDER BY p.nom, p.prenom", (liste_id,))

    def hors_groupe(self, liste_id: int) -> list[sqlite3.Row]:
        return self._lire(f"SELECT {_ETUDIANT} FROM {_ACTIFS} AND e.idpersonne NOT IN "
                          "(SELECT idetudiant FROM appartenance WHERE idliste = ?) ORDER BY p.nom, p.prenom", (liste_id,))

    def etudiant(self, id_: int) -> sqlite3.Row | None:
        return self._un(f"SELECT {_ETUDIANT} FROM {_ACTIFS} AND e.idpersonne = ?", (id_,))

    def etudiants_par_matricule(self) -> dict[str, int]:
        return {r["matricule"]: r["id"] for r in self._lire(f"SELECT {_ETUDIANT} FROM {_ACTIFS}")}

    def est_membre(self, liste_id: int, etudiant_id: int) -> bool:
        return self._un("SELECT 1 FROM appartenance WHERE idliste = ? AND idetudiant = ?",
                        (liste_id, etudiant_id)) is not None

    def ajouter_membres(self, acteur: CompteResponsable, liste_id: int, etudiant_ids: list[int], detail: str) -> None:
        with self._transaction() as cx:
            cx.executemany("INSERT INTO appartenance(idliste, idetudiant) VALUES (?, ?)",
                           [(liste_id, e) for e in etudiant_ids])
            tracer(cx, acteur, "ajout membres", "liste", detail)

    def retirer_membre(self, acteur: CompteResponsable, liste_id: int, etudiant_id: int, detail: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM appartenance WHERE idliste = ? AND idetudiant = ?", (liste_id, etudiant_id))
            tracer(cx, acteur, "retrait membre", "liste", detail)

    # ---------- matières ----------
    def lister_matieres(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT m.idmatiere AS id, m.nom,
                      (SELECT COUNT(*) FROM seance s WHERE s.idmatiere = m.idmatiere) AS seances
               FROM matiere m WHERE m.nom LIKE ? ORDER BY m.nom""", (f"%{texte}%",))

    def matiere(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT idmatiere AS id, nom FROM matiere WHERE idmatiere = ?", (id_,))

    def nom_matiere_pris(self, nom: str, sauf_id: int | None = None) -> bool:
        return self._un("SELECT 1 FROM matiere WHERE lower(nom) = lower(?) AND idmatiere IS NOT ?",
                        (nom, sauf_id)) is not None

    def utilisations_matiere(self, id_: int) -> tuple[int, int]:
        return self._un("SELECT (SELECT COUNT(*) FROM seance WHERE idmatiere = ?) "
                        "+ (SELECT COUNT(*) FROM planning WHERE idmatiere = ?)", (id_, id_))[0], 0

    def creer_matieres(self, acteur: CompteResponsable, noms: list[str], action: str = "création") -> int:
        with self._transaction() as cx:
            cx.executemany("INSERT INTO matiere(nom) VALUES (?)", [(n,) for n in noms])
            tracer(cx, acteur, action, "matière", ", ".join(noms) if len(noms) < 6 else f"{len(noms)} matière(s)")
        return len(noms)

    def modifier_matiere(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE matiere SET nom = ? WHERE idmatiere = ?", (nom, id_))
            tracer(cx, acteur, "modification", "matière", nom)

    def supprimer_matiere(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM matiere WHERE idmatiere = ?", (id_,))
            tracer(cx, acteur, "suppression", "matière", nom)

    # ---------- emploi du temps : semaine type (table planning) -----------------------------------------
    def lister_seances(self, *, groupe_id: int | None = None, enseignant_id: int | None = None,
                       salle_id: int | None = None, matiere_id: int | None = None,
                       niveau_id: int | None = None) -> list[sqlite3.Row]:
        ordre = " ".join(f"WHEN '{j}' THEN {i}" for i, j in enumerate(JOURS))
        return self._lire(
            f"""SELECT g.idplanning AS id, g.jour, g.heuredebut AS heure_debut, g.heurefin AS heure_fin,
                       g.idenseignant AS enseignant_id, g.idmatiere AS matiere_id, g.idsalle AS salle_id,
                       CASE g.type WHEN 'COURS' THEN 1 WHEN 'TD' THEN 2 ELSE 3 END AS type_id, g.idliste AS liste_id,
                       m.nom AS matiere, CASE g.type WHEN 'COURS' THEN 'COUR' ELSE g.type END AS type,
                       p.prenom || ' ' || p.nom AS enseignant, l.nom AS groupe, l.idniveau AS niveau_id,
                       n.libelle AS niveau, sp.libelle AS specialite, sa.nom AS salle
                FROM planning g JOIN matiere m USING(idmatiere) JOIN personne p ON p.idpersonne = g.idenseignant
                JOIN liste l USING(idliste) JOIN niveau n USING(idniveau) JOIN specialite sp USING(idspecialite)
                JOIN salle sa USING(idsalle)
                WHERE (? IS NULL OR g.idliste = ?) AND (? IS NULL OR g.idenseignant = ?)
                  AND (? IS NULL OR g.idsalle = ?) AND (? IS NULL OR g.idmatiere = ?) AND (? IS NULL OR l.idniveau = ?)
                ORDER BY CASE g.jour {ordre} END, g.heuredebut, sa.nom""",
            (groupe_id, groupe_id, enseignant_id, enseignant_id, salle_id, salle_id,
             matiere_id, matiere_id, niveau_id, niveau_id))

    def seance(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT * FROM planning WHERE idplanning = ?", (id_,))

    @staticmethod
    def _retirer_seances_a_venir(cx: sqlite3.Connection, planning: int, instant: datetime) -> None:
        """Supprime les séances générées qui n'ont pas commencé et n'ont aucun enregistrement."""
        ids = [r[0] for r in cx.execute(
            """SELECT s.idseance FROM seance s JOIN seanceplanning x USING(idseance)
               WHERE x.idplanning = ? AND s.etat = 'PLANIFIEE' AND s.date || ' ' || substr(s.heuredebut, 1, 5) > ?
                 AND NOT EXISTS (SELECT 1 FROM presence z WHERE z.idseance = s.idseance)
                 AND NOT EXISTS (SELECT 1 FROM tentativeacces z WHERE z.idseance = s.idseance)
                 AND NOT EXISTS (SELECT 1 FROM procesverbal z WHERE z.idseance = s.idseance)
                 AND NOT EXISTS (SELECT 1 FROM notification z WHERE z.idseance = s.idseance)""",
            (planning, instant.strftime("%Y-%m-%d %H:%M")))]
        for id_ in ids:
            cx.execute("DELETE FROM seanceplanning WHERE idseance = ?", (id_,))
            cx.execute("DELETE FROM seanceliste WHERE idseance = ?", (id_,))
            cx.execute("DELETE FROM seance WHERE idseance = ?", (id_,))

    @staticmethod
    def _controler_seances_datees(cx: sqlite3.Connection, v: dict, planning: int | None, instant: datetime) -> None:
        """Refuse un créneau déjà pris par une séance datée à venir qui ne vient pas de cette ligne."""
        rangs = JOURS.index(v["jour"])
        for date, in cx.execute(
                """SELECT s.date FROM seance s LEFT JOIN seanceplanning x USING(idseance)
                   WHERE x.idplanning IS NOT ? AND (x.idplanning IS NULL) AND s.date >= ?
                     AND substr(s.heuredebut, 1, 5) < ? AND substr(s.heurefin, 1, 5) > ?
                     AND (s.idsalle = ? OR s.idenseignant = ?
                          OR EXISTS (SELECT 1 FROM seanceliste sl WHERE sl.idseance = s.idseance AND sl.idliste = ?))""",
                (planning, instant.date().isoformat(), v["heure_fin"], v["heure_debut"],
                 v["salle_id"], v["enseignant_id"], v["liste_id"])).fetchall():
            if (datetime.fromisoformat(date).weekday() + 1) % 7 == rangs:
                raise ErreurMetier("Conflit : une séance datée occupe déjà ce créneau le "
                                   f"{datetime.fromisoformat(date):%d/%m/%Y} (salle, enseignant ou groupe).")

    def _ecrire(self, cx: sqlite3.Connection, v: dict, planning: int | None) -> int:
        instant = datetime.now()
        self._controler_seances_datees(cx, v, planning, instant)
        champs = (v["jour"], v["heure_debut"], v["heure_fin"], TYPES[v["type_id"]][1], v["enseignant_id"],
                  v["matiere_id"], v["salle_id"], v["liste_id"])
        if planning is None:
            return cx.execute("INSERT INTO planning(jour, heuredebut, heurefin, type, idenseignant, idmatiere, idsalle, idliste) "
                              "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", champs).lastrowid
        self._retirer_seances_a_venir(cx, planning, instant)
        cx.execute("UPDATE planning SET jour = ?, heuredebut = ?, heurefin = ?, type = ?, idenseignant = ?, "
                   "idmatiere = ?, idsalle = ?, idliste = ? WHERE idplanning = ?", (*champs, planning))
        return planning

    def creer_seance(self, acteur: CompteResponsable, valeurs: dict, resume: str) -> int:
        with self._transaction() as cx:
            id_ = self._ecrire(cx, valeurs, None)
            generer(cx, datetime.now())
            tracer(cx, acteur, "création", "séance", resume)
            return id_

    def modifier_seance(self, acteur: CompteResponsable, id_: int, valeurs: dict, resume: str) -> None:
        with self._transaction() as cx:
            self._ecrire(cx, valeurs, id_)
            generer(cx, datetime.now())
            tracer(cx, acteur, "modification", "séance", resume)

    def supprimer_seance(self, acteur: CompteResponsable, id_: int, resume: str) -> None:
        with self._transaction() as cx:
            self._retirer_seances_a_venir(cx, id_, datetime.now())
            cx.execute("DELETE FROM seanceplanning WHERE idplanning = ?", (id_,))
            cx.execute("DELETE FROM planning WHERE idplanning = ?", (id_,))
            tracer(cx, acteur, "suppression", "séance", resume)

    def importer_seances(self, acteur: CompteResponsable, seances: list[dict]) -> int:
        with self._transaction() as cx:
            for v in seances:
                self._ecrire(cx, v, None)
            generer(cx, datetime.now())
            tracer(cx, acteur, "import", "emploi du temps", f"{len(seances)} séance(s)")
        return len(seances)

    def references_import(self) -> dict:
        return {"matiere": self._lire("SELECT idmatiere AS id, nom FROM matiere"),
                "type": [{"id": i, "valeur": ecran} for i, (ecran, _) in TYPES.items()],
                "enseignant": self._lire(_ENSEIGNANTS),
                "salle": self._lire("SELECT idsalle AS id, nom FROM salle"),
                "groupe": self._lire("SELECT idliste AS id, nom FROM liste")}

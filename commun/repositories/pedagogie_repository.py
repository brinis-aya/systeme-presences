"""SQL du Responsable pour la pédagogie : groupes (table liste) et leurs membres, matières, séances de l'emploi du temps.

Chaque écriture est faite dans une transaction et tracée dans historique_action (même transaction).
"""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import ORDRE_JOURS, Depot
from commun.repositories.historique_repository import tracer

ROLE = "responsable"


class PedagogieRepository(Depot):
    # ---------- groupes -------------------------------------------------------------------------------
    def lister_groupes(self, texte: str = "", niveau_id: int | None = None, specialite_id: int | None = None) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT l.id, l.nom, l.niveau_id, l.specialite_id, n.nom AS niveau, sp.nom AS specialite,
                      (SELECT COUNT(*) FROM liste_etudiant le JOIN etudiant_actif e ON e.id = le.etudiant_id
                        WHERE le.liste_id = l.id) AS effectif,
                      (SELECT COUNT(*) FROM seance s WHERE s.liste_id = l.id) AS seances
               FROM liste l JOIN niveau n ON n.id = l.niveau_id JOIN specialite sp ON sp.id = l.specialite_id
               WHERE l.nom LIKE ? AND (? IS NULL OR l.niveau_id = ?) AND (? IS NULL OR l.specialite_id = ?)
               ORDER BY l.nom""",
            (f"%{texte}%", niveau_id, niveau_id, specialite_id, specialite_id))

    def groupe(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT id, nom, niveau_id, specialite_id FROM liste WHERE id = ?", (id_,))

    def nom_groupe_pris(self, nom: str, sauf_id: int | None = None) -> bool:
        return self._un("SELECT id FROM liste WHERE lower(nom) = lower(?) AND id IS NOT ?", (nom, sauf_id)) is not None

    def utilisations_groupe(self, id_: int) -> tuple[int, int]:
        """(séances de l'emploi du temps, rapports de présence) qui référencent le groupe."""
        r = self._un("SELECT (SELECT COUNT(*) FROM seance WHERE liste_id = ?), (SELECT COUNT(*) FROM rapport WHERE liste_id = ?)",
                     (id_, id_))
        return r[0], r[1]

    def creer_groupe(self, acteur: CompteResponsable, nom: str, niveau_id: int, specialite_id: int) -> int:
        with self._transaction() as cx:
            id_ = cx.execute("INSERT INTO liste(nom, niveau_id, specialite_id) VALUES (?, ?, ?)",
                             (nom, niveau_id, specialite_id)).lastrowid
            tracer(cx, acteur, "création", "groupe", nom, role=ROLE)
            return id_

    def modifier_groupe(self, acteur: CompteResponsable, id_: int, nom: str, niveau_id: int, specialite_id: int) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE liste SET nom = ?, niveau_id = ?, specialite_id = ? WHERE id = ?",
                       (nom, niveau_id, specialite_id, id_))
            tracer(cx, acteur, "modification", "groupe", nom, role=ROLE)

    def supprimer_groupe(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM liste WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "groupe", nom, role=ROLE)

    # ---------- membres d'un groupe ------------------------------------------------------------------
    def membres(self, liste_id: int) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT e.id, e.matricule, e.nom, e.prenom FROM liste_etudiant le
               JOIN etudiant_actif e ON e.id = le.etudiant_id WHERE le.liste_id = ? ORDER BY e.nom, e.prenom""", (liste_id,))

    def hors_groupe(self, liste_id: int) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT id, matricule, nom, prenom FROM etudiant_actif
               WHERE id NOT IN (SELECT etudiant_id FROM liste_etudiant WHERE liste_id = ?) ORDER BY nom, prenom""", (liste_id,))

    def etudiant(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT id, matricule, nom, prenom FROM etudiant_actif WHERE id = ?", (id_,))

    def etudiants_par_matricule(self) -> dict[str, int]:
        return {r["matricule"]: r["id"] for r in self._lire("SELECT id, matricule FROM etudiant_actif")}

    def est_membre(self, liste_id: int, etudiant_id: int) -> bool:
        return self._un("SELECT 1 FROM liste_etudiant WHERE liste_id = ? AND etudiant_id = ?", (liste_id, etudiant_id)) is not None

    def ajouter_membres(self, acteur: CompteResponsable, liste_id: int, etudiant_ids: list[int], detail: str) -> None:
        with self._transaction() as cx:
            cx.executemany("INSERT INTO liste_etudiant(liste_id, etudiant_id) VALUES (?, ?)",
                           [(liste_id, e) for e in etudiant_ids])
            tracer(cx, acteur, "ajout membres", "groupe", detail, role=ROLE)

    def retirer_membre(self, acteur: CompteResponsable, liste_id: int, etudiant_id: int, detail: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM liste_etudiant WHERE liste_id = ? AND etudiant_id = ?", (liste_id, etudiant_id))
            tracer(cx, acteur, "retrait membre", "groupe", detail, role=ROLE)

    # ---------- matières -----------------------------------------------------------------------------
    def lister_matieres(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT m.id, m.nom, (SELECT COUNT(*) FROM seance s WHERE s.matiere_id = m.id) AS seances
               FROM matiere m WHERE m.nom LIKE ? ORDER BY m.nom""", (f"%{texte}%",))

    def matiere(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT id, nom FROM matiere WHERE id = ?", (id_,))

    def nom_matiere_pris(self, nom: str, sauf_id: int | None = None) -> bool:
        return self._un("SELECT id FROM matiere WHERE lower(nom) = lower(?) AND id IS NOT ?", (nom, sauf_id)) is not None

    def utilisations_matiere(self, id_: int) -> tuple[int, int]:
        r = self._un("SELECT (SELECT COUNT(*) FROM seance WHERE matiere_id = ?), (SELECT COUNT(*) FROM rapport WHERE matiere_id = ?)",
                     (id_, id_))
        return r[0], r[1]

    def creer_matieres(self, acteur: CompteResponsable, noms: list[str], action: str = "création") -> int:
        with self._transaction() as cx:
            cx.executemany("INSERT INTO matiere(nom) VALUES (?)", [(n,) for n in noms])
            tracer(cx, acteur, action, "matière", ", ".join(noms) if len(noms) < 6 else f"{len(noms)} matière(s)", role=ROLE)
        return len(noms)

    def modifier_matiere(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE matiere SET nom = ? WHERE id = ?", (nom, id_))
            tracer(cx, acteur, "modification", "matière", nom, role=ROLE)

    def supprimer_matiere(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM matiere WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "matière", nom, role=ROLE)

    # ---------- séances (emploi du temps) -----------------------------------------------------------
    def lister_seances(self, *, groupe_id: int | None = None, enseignant_id: int | None = None, salle_id: int | None = None,
                       matiere_id: int | None = None, niveau_id: int | None = None) -> list[sqlite3.Row]:
        return self._lire(
            f"""SELECT s.id, s.jour, s.heure_debut, s.heure_fin, s.enseignant_id, s.matiere_id, s.salle_id, s.type_id, s.liste_id,
                       m.nom AS matiere, t.valeur AS type, e.prenom || ' ' || e.nom AS enseignant, l.nom AS groupe,
                       l.niveau_id, n.nom AS niveau, sp.nom AS specialite, sa.nom AS salle
                FROM seance s JOIN matiere m ON m.id = s.matiere_id JOIN type_seance t ON t.id = s.type_id
                JOIN enseignant e ON e.id = s.enseignant_id JOIN liste l ON l.id = s.liste_id
                JOIN niveau n ON n.id = l.niveau_id JOIN specialite sp ON sp.id = l.specialite_id
                JOIN salle sa ON sa.id = s.salle_id
                WHERE (? IS NULL OR s.liste_id = ?) AND (? IS NULL OR s.enseignant_id = ?) AND (? IS NULL OR s.salle_id = ?)
                  AND (? IS NULL OR s.matiere_id = ?) AND (? IS NULL OR l.niveau_id = ?)
                ORDER BY {ORDRE_JOURS}, s.heure_debut, sa.nom""",
            (groupe_id, groupe_id, enseignant_id, enseignant_id, salle_id, salle_id,
             matiere_id, matiere_id, niveau_id, niveau_id))

    def seance(self, id_: int) -> sqlite3.Row | None:
        return self._un("SELECT * FROM seance WHERE id = ?", (id_,))

    def creer_seance(self, acteur: CompteResponsable, valeurs: dict, resume: str) -> int:
        with self._transaction() as cx:
            id_ = cx.execute(
                "INSERT INTO seance(jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id) "
                "VALUES (:jour, :heure_debut, :heure_fin, :enseignant_id, :matiere_id, :salle_id, :type_id, :liste_id)",
                valeurs).lastrowid
            tracer(cx, acteur, "création", "séance", resume, role=ROLE)
            return id_

    def modifier_seance(self, acteur: CompteResponsable, id_: int, valeurs: dict, resume: str) -> None:
        with self._transaction() as cx:
            cx.execute(
                "UPDATE seance SET jour = :jour, heure_debut = :heure_debut, heure_fin = :heure_fin, enseignant_id = :enseignant_id, "
                "matiere_id = :matiere_id, salle_id = :salle_id, type_id = :type_id, liste_id = :liste_id WHERE id = :id",
                {**valeurs, "id": id_})
            tracer(cx, acteur, "modification", "séance", resume, role=ROLE)

    def supprimer_seance(self, acteur: CompteResponsable, id_: int, resume: str) -> None:
        with self._transaction() as cx:
            cx.execute("DELETE FROM seance WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", "séance", resume, role=ROLE)

    def importer_seances(self, acteur: CompteResponsable, seances: list[dict]) -> int:
        with self._transaction() as cx:
            cx.executemany(
                "INSERT INTO seance(jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id) "
                "VALUES (:jour, :heure_debut, :heure_fin, :enseignant_id, :matiere_id, :salle_id, :type_id, :liste_id)", seances)
            tracer(cx, acteur, "import", "emploi du temps", f"{len(seances)} séance(s) importée(s)", role=ROLE)
        return len(seances)

    # ---------- référentiels pour les listes déroulantes et les imports ------------------------------
    def choix(self, nom: str) -> list[sqlite3.Row]:
        requetes = {
            "groupe": "SELECT id, nom FROM liste ORDER BY nom",
            "enseignant": "SELECT id, prenom || ' ' || nom AS nom FROM enseignant_actif ORDER BY nom, prenom",
            "salle": "SELECT id, nom FROM salle ORDER BY nom",
            "matiere": "SELECT id, nom FROM matiere ORDER BY nom",
            "type": "SELECT id, valeur AS nom FROM type_seance ORDER BY valeur",
            "niveau": "SELECT id, nom FROM niveau ORDER BY nom",
            "specialite": "SELECT id, nom FROM specialite ORDER BY nom",
        }
        return self._lire(requetes[nom])

    def references_import(self) -> dict[str, list[sqlite3.Row]]:
        return {
            "matiere": self._lire("SELECT id, nom FROM matiere"),
            "type": self._lire("SELECT id, valeur FROM type_seance"),
            "enseignant": self._lire("SELECT id, username, email, prenom || ' ' || nom AS nom FROM enseignant_actif"),
            "salle": self._lire("SELECT id, nom FROM salle"),
            "groupe": self._lire("SELECT id, nom FROM liste"),
        }

"""Emplois du temps pour l'administrateur (UC28) : consultation filtrée et import, jamais de saisie une par une."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import ORDRE_JOURS, Depot
from commun.repositories.historique_repository import tracer


class EmploiDuTempsRepository(Depot):
    def lister(self, groupe_id: str = "", enseignant_id: str = "", salle_id: str = "") -> list[sqlite3.Row]:
        return self._lire(
            f"""SELECT s.id, s.jour, s.heure_debut, s.heure_fin, m.nom AS matiere, t.valeur AS type,
                       e.prenom || ' ' || e.nom AS enseignant, l.nom AS groupe, n.nom AS niveau, sp.nom AS specialite, sa.nom AS salle
                FROM seance s JOIN matiere m ON m.id = s.matiere_id JOIN type_seance t ON t.id = s.type_id
                JOIN enseignant e ON e.id = s.enseignant_id JOIN liste l ON l.id = s.liste_id
                JOIN niveau n ON n.id = l.niveau_id JOIN specialite sp ON sp.id = l.specialite_id JOIN salle sa ON sa.id = s.salle_id
                WHERE (? = '' OR s.liste_id = ?) AND (? = '' OR s.enseignant_id = ?) AND (? = '' OR s.salle_id = ?)
                ORDER BY {ORDRE_JOURS}, s.heure_debut, sa.nom""",
            (groupe_id, groupe_id, enseignant_id, enseignant_id, salle_id, salle_id))

    def choix(self, table: str) -> list[sqlite3.Row]:
        requetes = {
            "groupe": "SELECT id, nom FROM liste ORDER BY nom",
            "enseignant": "SELECT id, prenom || ' ' || nom AS nom FROM enseignant_actif ORDER BY nom, prenom",
            "salle": "SELECT id, nom FROM salle ORDER BY nom",
        }
        return self._lire(requetes[table])

    def references(self) -> dict[str, list[sqlite3.Row]]:
        """Tout ce qu'une ligne importée peut désigner, pour la vérifier sans requête par ligne."""
        return {
            "matiere": self._lire("SELECT id, nom FROM matiere"),
            "type": self._lire("SELECT id, valeur AS nom FROM type_seance"),
            "enseignant": self._lire("SELECT id, username, email, prenom || ' ' || nom AS nom FROM enseignant_actif"),
            "salle": self._lire("SELECT id, nom FROM salle"),
            "groupe": self._lire("SELECT id, nom FROM liste"),
            "seance": self._lire("SELECT jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id FROM seance"),
        }

    def importer(self, acteur: CompteResponsable, seances: list[dict]) -> int:
        with self._transaction() as cx:
            cx.executemany(
                "INSERT INTO seance(jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id) "
                "VALUES (:jour, :heure_debut, :heure_fin, :enseignant_id, :matiere_id, :salle_id, :type_id, :liste_id)", seances)
            tracer(cx, acteur, "import", "emploi du temps", f"{len(seances)} séance(s)")
        return len(seances)

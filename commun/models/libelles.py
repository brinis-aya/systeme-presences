"""Libellés affichés des codes stockés en base (contraintes CHECK de schema.sql)."""

TYPES_SALLE = {"AMPHITHEATRE": "Amphithéâtre", "TD": "TD", "TP": "TP"}
STATUTS = {"PRESENT": "Présent", "EN_RETARD": "En retard", "ABSENT": "Absent", "SORTIE_NON_BADGEE": "Sortie non badgée"}
ETATS_SEANCE = {"PLANIFIEE": "Planifiée", "OUVERTE": "Ouverte", "ENSEIGNANT_ABSENT": "Enseignant absent", "TERMINEE": "Terminée"}
MOTIFS_REFUS = {"CARTE_INVALIDE": "Carte invalide", "CARTE_DESACTIVEE": "Carte désactivée", "COURS_NON_PROGRAMME": "Cours non programmé",
                "ENSEIGNANT_NON_ARRIVE": "Enseignant non arrivé",
                "RETARD_DEPASSE": "Retard dépassé"}

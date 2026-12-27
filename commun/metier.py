"""Éléments partagés par les services des deux applications : erreur métier, aperçu d'import (UC05), champs."""
from __future__ import annotations

from dataclasses import dataclass, field


class ErreurMetier(ValueError):
    """Refus d'une règle de gestion ; le message est affiché tel quel (cause + action à faire, EU-03)."""


@dataclass
class Apercu:
    """Résultat de la vérification d'un fichier importé, avant confirmation (UC05 étapes 4 à 6)."""
    valides: list[dict] = field(default_factory=list)
    erreurs: list[str] = field(default_factory=list)       # « Ligne 3 : ... » : non importées (A2)
    ignorees: list[str] = field(default_factory=list)      # déjà existantes : ignorées sans doublon (A3)


def obligatoire(valeurs: dict, *cles_libelles: tuple[str, str]) -> None:
    manquants = [libelle for cle, libelle in cles_libelles if not str(valeurs.get(cle) or "").strip()]
    if manquants:
        raise ErreurMetier("Champ(s) obligatoire(s) manquant(s) : " + ", ".join(manquants) + ".")


def nettoyer(valeurs: dict) -> dict:
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in valeurs.items()}

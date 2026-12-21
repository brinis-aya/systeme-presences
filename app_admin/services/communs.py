"""Éléments partagés par les services de l'administrateur : erreur métier, aperçu d'import (UC05), champs."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date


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


def lire_date(texte: str, libelle: str) -> str:
    """'' ou une date AAAA-MM-JJ / JJ/MM/AAAA -> 'AAAA-MM-JJ'."""
    texte = (texte or "").strip()
    if not texte:
        return ""
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", texte) or re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", texte)
    try:
        if m is None:
            raise ValueError
        a, b, c = (int(x) for x in m.groups())
        return (date(a, b, c) if len(m.group(1)) == 4 else date(c, b, a)).isoformat()
    except ValueError:
        raise ErreurMetier(f"{libelle} invalide : utilisez le format JJ/MM/AAAA (ex. 05/01/2027).") from None


def lire_periode(du: str, au: str) -> tuple[str, str]:
    du, au = lire_date(du, "Date de début"), lire_date(au, "Date de fin")
    if du and au and du > au:
        raise ErreurMetier("La date de début est après la date de fin : corrigez la période.")
    return du, au


def date_fr(iso: str) -> str:
    """'2027-01-04' -> '04/01/2027'."""
    return "/".join(reversed(iso.split("-")))


def nettoyer(valeurs: dict) -> dict:
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in valeurs.items()}

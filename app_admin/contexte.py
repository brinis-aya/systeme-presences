"""Contexte d'une session Administrateur transmis aux écrans : compte connecté (traçabilité EF-33) et activité (ES-05)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from commun.models.compte import CompteAdministrateur


@dataclass
class ContexteAdmin:
    compte: CompteAdministrateur
    toucher: Callable[[], None] = field(default=lambda: None)   # signale une activité (repousse l'expiration)

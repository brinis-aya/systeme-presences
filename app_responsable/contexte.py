"""Contexte d'une session Responsable transmis aux écrans : compte connecté et signal d'activité."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from commun.models.compte import CompteResponsable


@dataclass
class ContexteResponsable:
    compte: CompteResponsable
    toucher: Callable[[], None] = field(default=lambda: None)

"""Thème des espaces Enseignant et Responsable : couleurs et images de la maquette."""
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"

VIOLET, VIOLET_FONCE, ENCRE = "#6D4FD6", "#4B39A8", "#1F1A4E"
MENU_HAUT = "#2A2266"
FOND, CARTE, BORD, DOUX = "#F3F1FD", "#FFFFFF", "#E4E0F8", "#6B66A0"
PALE = "#EFEBFD"
VERT, ORANGE, ROUGE, BLEU = "#35BE7E", "#F7B23B", "#EA4458", "#3F82F4"


def image(nom: str) -> bytes:
    return (ASSETS / nom).read_bytes()

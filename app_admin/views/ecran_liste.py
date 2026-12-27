"""Écran générique : déplacé dans commun/utils/ecran_liste.py (partagé avec l'application Responsable).

Ce module reste pour que les imports existants de l'application Administrateur continuent de fonctionner."""
from commun.utils.ecran_liste import (  # noqa: F401
    LIGNES_AFFICHEES_MAX, MSG_INATTENDU, Action, Champ, Colonne, ConfigImport, ConfigListe, ContexteEcran,
    EcranListe, EcranOnglets, Filtre, Formulaire, MessageDialogue,
)

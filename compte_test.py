"""Donne un mot de passe de TEST à « enseignant_test » dans presences_test.db.

Usage, à la racine du projet : python compte_test.py
"""
from commun.database.connexion import connecter
from commun.utils.securite import hacher_mot_de_passe

LOGIN, MOT_DE_PASSE = "enseignant_test", "Test1234"

cx = connecter("presences_test.db")
try:
    with cx:
        n = cx.execute("UPDATE utilisateur SET motdepassehash = ? WHERE login = ?",
                       (hacher_mot_de_passe(MOT_DE_PASSE), LOGIN)).rowcount
finally:
    cx.close()
print(f"Compte prêt : {LOGIN} / {MOT_DE_PASSE}" if n else f"Compte « {LOGIN} » introuvable")
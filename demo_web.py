"""Démo statique pour GitHub Pages : l'application Responsable tourne dans le navigateur (Pyodide).

Chaque visiteur a sa propre base SQLite, en mémoire de son navigateur, remplie de données fictives
(commun/database/demo.sql). Connexion : demo / demo. Rien n'est partagé ni conservé.
    flet publish demo_web.py   (voir README, section « Démo en ligne »)
"""
import os
import tempfile
from pathlib import Path

os.environ.setdefault("PRESENCES_DB", str(Path(tempfile.gettempdir()) / "presences_demo.db"))

import hashlib  # noqa: E402
import hmac  # noqa: E402

if not hasattr(hashlib, "pbkdf2_hmac"):
    # shortcut: Pyodide n'a pas OpenSSL, donc pas de pbkdf2_hmac ; version Python pure (RFC 8018), lente mais suffisante pour la démo
    def _pbkdf2_hmac(nom, mdp, sel, iterations, dklen=None):
        taille = hashlib.new(nom).digest_size
        dklen = dklen or taille
        cle = b""
        for i in range(1, -(-dklen // taille) + 1):
            u = t = hmac.new(mdp, sel + i.to_bytes(4, "big"), nom).digest()
            for _ in range(iterations - 1):
                u = hmac.new(mdp, u, nom).digest()
                t = bytes(a ^ b for a, b in zip(t, u))
            cle += t
        return cle[:dklen]

    hashlib.pbkdf2_hmac = _pbkdf2_hmac

import flet as ft  # noqa: E402

from app_responsable.main import main  # noqa: E402
from commun.database.connexion import chemin_base, connecter  # noqa: E402
from commun.database.init_db import creer_base  # noqa: E402
from commun.repositories.responsable_repository import ResponsableRepository  # noqa: E402
from commun.utils.securite import hacher_mot_de_passe  # noqa: E402


def preparer_demo() -> None:
    chemin = chemin_base()
    if chemin.exists():
        return
    try:
        creer_base(chemin)
    except RuntimeError:
        pass  # shortcut: pas de mode WAL dans le navigateur ; inutile pour une base locale à un seul visiteur
    cx = connecter(chemin)
    try:
        cx.executescript((Path(__file__).parent / "commun" / "database" / "demo.sql").read_text(encoding="utf-8"))
    finally:
        cx.close()
    # Peu d'itérations : mot de passe public de démo, et le calcul est lent dans le navigateur.
    ResponsableRepository(lambda: connecter(chemin)).creer_si_aucun("demo", hacher_mot_de_passe("demo", iterations=1000))


preparer_demo()

if __name__ == "__main__":
    ft.run(main)

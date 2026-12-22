"""Bout en bout : vrai serveur Flet + vrai client WebSocket + copie de la base migrée.

Vérifie le comportement observable par un navigateur (textes affichés, enchaînement des écrans).
Ne vérifie PAS le rendu visuel (couleurs, alignements) : cela se contrôle à l'œil.
"""
import asyncio
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

pytest.importorskip("websockets")
pytest.importorskip("msgpack")
from commun.database.connexion import CHEMIN_PAR_DEFAUT, RACINE, connecter  # noqa: E402
from commun.database.mise_a_jour import mettre_a_jour  # noqa: E402
from commun.repositories.responsable_repository import ResponsableRepository  # noqa: E402
from commun.utils.securite import hacher_mot_de_passe  # noqa: E402
from tests.client_web import ouvrir  # noqa: E402

pytestmark = pytest.mark.skipif(not CHEMIN_PAR_DEFAUT.exists(), reason="data/presences.db absente")


@pytest.fixture(scope="module")
def serveur(tmp_path_factory):
    copie = tmp_path_factory.mktemp("e2e") / "presences.db"
    shutil.copy(CHEMIN_PAR_DEFAUT, copie)
    mettre_a_jour(copie)
    cx = connecter(copie)                          # la conversion a pu renommer le responsable (même identifiant que l'administrateur)
    cx.execute("UPDATE utilisateur SET login = 'autre' WHERE login = 'admin' AND idpersonne NOT IN (SELECT idpersonne FROM responsabledepartement)")
    cx.commit()
    ResponsableRepository(lambda: connecter(copie)).creer_si_aucun("admin", hacher_mot_de_passe("admin"))
    cx.execute("UPDATE utilisateur SET login = 'admin' WHERE idpersonne = (SELECT MIN(idpersonne) FROM responsabledepartement)")
    cx.execute("UPDATE personne SET nom = 'admin' WHERE idpersonne = (SELECT MIN(idpersonne) FROM responsabledepartement)")
    cx.commit()
    cx.close()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-m", "app_responsable", "--sans-navigateur", "--port", str(port)], cwd=RACINE,
                            env={**os.environ, "PRESENCES_DB": str(copie)}, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(60):
        try:
            if urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).status == 200:
                break
        except Exception:
            time.sleep(0.5)
    else:
        proc.kill()
        pytest.fail("le serveur Flet n'a pas démarré")
    yield port
    proc.terminate()
    erreurs = proc.stderr.read().decode("utf-8", "replace")
    assert "Traceback" not in erreurs, erreurs


def lancer(coro):
    return asyncio.run(coro)


SECTIONS_ATTENDUES = [
    ("etudiants", "Gestion des étudiants"), ("enseignants", "Gestion des enseignants"), ("listes", "Gestion des listes"),
    ("emplois_du_temps", "Gestion des emplois du temps"), ("matieres", "Gestion des matières"), ("salles", "Gestion des salles"),
    ("niveaux_specialites", "Gestion des niveaux et spécialités"), ("rapports", "Consultation des rapports"), ("tableau_de_bord", "Tableau de bord"),
]


async def _scenario(port):
    c = await ouvrir(port)
    vus = await c.lire(2.5)
    assert "Bienvenue" in vus
    champs, bouton = sorted(c.trouver("TextField")), c.bouton("Se connecter")
    assert len(champs) == 2 and bouton is not None

    async def essayer(user, mdp, attente=1.5):
        await c.saisir(champs[0], user)
        await c.saisir(champs[1], mdp)
        await c.clic(bouton)
        return await c.lire(attente)

    assert "Veuillez remplir tous les champs" in await essayer("", "")
    assert "Nom d'utilisateur ou mot de passe incorrect" in await essayer("admin", "faux")
    assert "Nom d'utilisateur ou mot de passe incorrect" in await essayer("pirate", "admin")
    vus = await essayer("admin", "admin", attente=3.5)          # le message puis l'écran suivant, quelle que soit la vitesse du poste
    assert "Connexion réussie!" in vus
    assert "Tableau de bord" in vus and "Vue d'ensemble du système" in vus and "Responsable" in vus and "admin" in vus
    assert "Total étudiants" in vus and "Salles libres" in vus and "Activité récente" in vus      # le tableau de bord réel est affiché

    # navigation : chaque section affiche son titre et son écran
    for cle, titre in SECTIONS_ATTENDUES:
        await c.clic(c.par_cle(f"nav-{cle}"))
        vus = await c.lire(1.0)
        if cle == "tableau_de_bord":
            assert titre in vus and "Total étudiants" in vus and "Accès rapide" in vus, (cle, titre)
        else:
            assert titre in vus and "Cette section sera migrée à une prochaine étape." in vus, (cle, titre)

    # sidebar : replier puis déplier ne casse pas la navigation
    await c.clic(c.par_cle("bouton-menu"))
    await c.lire(0.8)
    await c.clic(c.par_cle("nav-salles"))
    assert "Gestion des salles" in await c.lire(1.0)
    await c.clic(c.par_cle("bouton-menu"))
    await c.lire(0.8)

    # déconnexion : Annuler garde la session, OK ramène à la connexion
    await c.clic(c.par_cle("bouton-deconnexion"))
    assert "Êtes-vous sûr de vouloir vous déconnecter ?" in await c.lire(1.2)
    await c.clic(c.bouton("Annuler") or c.par_cle("annuler"))
    assert "Bienvenue" not in await c.lire(1.0)
    await c.clic(c.par_cle("nav-deconnexion"))
    assert "Êtes-vous sûr de vouloir vous déconnecter ?" in await c.lire(1.2)
    await c.clic(c.bouton("OK"))
    assert "Bienvenue" in await c.lire(1.5)
    await c.ws.close()


def test_parcours_complet_connexion_navigation_deconnexion(serveur):
    lancer(_scenario(serveur))


async def _mobile(port):
    c = await ouvrir(port, 500)
    await c.lire(2.5)
    champs = sorted(c.trouver("TextField"))
    await c.saisir(champs[0], "admin")
    await c.saisir(champs[1], "admin")
    await c.clic(c.bouton("Se connecter"))
    vus = await c.lire(3.5)
    assert "Tableau de bord" in vus and "Vue d'ensemble du système" not in vus      # sous-titre masqué sur mobile
    assert c.par_cle("tiroir") is None or "Étudiants" not in vus                   # tiroir fermé au départ
    await c.clic(c.par_cle("bouton-menu"))
    vus = await c.lire(1.0)
    assert "Étudiants" in vus and "Niveaux et spécialités" in vus                  # tiroir ouvert : libellés visibles
    await c.clic(c.par_cle("nav-salles"))
    assert "Gestion des salles" in await c.lire(1.2)
    await c.ws.close()


def test_navigation_mobile_avec_tiroir(serveur):
    lancer(_mobile(serveur))


async def _responsive(port, largeur):
    c = await ouvrir(port, largeur)
    vus = await c.lire(2.5)
    await c.ws.close()
    return vus


@pytest.mark.parametrize("largeur,panneau", [(1400, True), (900, True), (500, False)])
def test_panneau_de_marque_selon_la_largeur(serveur, largeur, panneau):
    vus = lancer(_responsive(serveur, largeur))
    assert "Bienvenue" in vus and ("Espace Responsable" in vus) is panneau

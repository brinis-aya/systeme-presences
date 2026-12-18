"""Construit la démo statique (GitHub Pages) SANS les données réelles.

    python scripts/publier_demo.py DOSSIER_SORTIE
Copie uniquement app_responsable/, commun/ (sans la migration) et demo_web.py dans un dossier temporaire,
puis lance `flet publish`. Ne jamais lancer `flet publish` à la racine : data/presences.db serait embarquée.
Pousser ensuite DOSSIER_SORTIE sur la branche main du dépôt public brinis-aya/systeme-presences-demo.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sortie = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    ignorer = shutil.ignore_patterns("__pycache__", "migration")
    for dossier in ("app_responsable", "commun"):
        shutil.copytree(RACINE / dossier, Path(tmp) / dossier, ignore=ignorer)
    shutil.copy(RACINE / "demo_web.py", tmp)
    (Path(tmp) / "requirements.txt").write_text("")  # flet est ajouté par `flet publish`
    subprocess.run(["flet", "publish", "demo_web.py", "--distpath", str(sortie), "--base-url", "systeme-presences-demo",
                    "--route-url-strategy", "hash", "--app-name", "Système de présences (démo)"], cwd=tmp, check=True)
(sortie / ".nojekyll").write_text("")
print(f"Démo construite dans {sortie}")

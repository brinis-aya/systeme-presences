"""Export Excel et PDF de la liste des étudiants d'un groupe."""

from datetime import datetime
from typing import Sequence

from app_enseignant.models.etudiants import Etudiant
from commun.utils import export


def nom_fichier(groupe: str, extension: str) -> str:
    """Construit un nom de fichier pour la liste des étudiants."""
    nom = export.nom_fichier(groupe, extension, "etudiants")

    if nom == "etudiants_export." + extension.lstrip("."):
        return "etudiants_groupe." + extension.lstrip(".")

    return nom


def informations_groupe(etudiants: Sequence[Etudiant]) -> str:
    """Retourne le niveau et la spécialité des étudiants."""
    if not etudiants:
        return ""

    niveaux = " / ".join(sorted({e.niveau for e in etudiants}))
    specialites = " / ".join(sorted({e.specialite for e in etudiants}))

    return f"Niveau : {niveaux}  •  Spécialité : {specialites}"


def exporter_excel(
    groupe: str,
    etudiants: Sequence[Etudiant],
    maintenant: datetime | None = None,
) -> bytes:
    """Exporte tous les étudiants du groupe en Excel."""
    lignes = [(e.matricule, e.nom, e.prenom) for e in etudiants]

    return export.exporter_excel(
        f"Liste des étudiants — {groupe}",
        ("Matricule", "Nom", "Prénom"),
        lignes,
        infos=[informations_groupe(etudiants)] if etudiants else [],
        unite="étudiant(s)",
        numeroter=True,
        maintenant=maintenant,
        nom_feuille="Étudiants",
        largeurs=(18, 26, 26),
        colonnes_centrees=(0,),
    )


def exporter_pdf(
    groupe: str,
    etudiants: Sequence[Etudiant],
    maintenant: datetime | None = None,
) -> bytes:
    """Exporte tous les étudiants du groupe en PDF."""
    lignes = [(e.matricule, e.nom, e.prenom) for e in etudiants]

    return export.exporter_pdf(
        f"Liste des étudiants — {groupe}",
        ("Matricule", "Nom", "Prénom"),
        lignes,
        infos=[informations_groupe(etudiants)] if etudiants else [],
        unite="étudiant(s)",
        numeroter=True,
        maintenant=maintenant,
        largeurs_relatives=(3.6, 6.0, 6.1),
        colonnes_centrees=(0,),
        pied_de_page=export.NOM_SYSTEME,
    )

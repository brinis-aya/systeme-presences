"""Export de la fiche de présence d'une séance (Excel et PDF), à partir de l'export commun.

Aucun accès à la base ni à l'écran : on donne une FichePresence, on reçoit les octets du fichier.
"""

from __future__ import annotations

from datetime import datetime

from app_enseignant.models.fiche_presence import (
    ABSENT, NON_EVALUE, PRESENT, RETARD, CellulePresence, FichePresence, LigneEtudiant,
)
from commun.utils import export

ENTETES_FIXES = ("Matricule", "Nom", "Prénom")
ENTETES_TOTAUX = ("P", "R", "A", "Taux")
LEGENDE = (
    "P = présent • R = retard • A = absent • "
    "S = sortie non badgée • — = non évalué (exclu du taux). Les sorties non badgées et les retards "
    "comptent dans le taux de présence."
)

def date_courte(date: str) -> str:
    """'2026-10-05' -> '05/10/2026' (la valeur est renvoyée telle quelle si elle n'a pas ce format)."""
    try:
        return datetime.strptime(date[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return date


def texte_cellule(cellule: CellulePresence) -> str:
    if cellule.statut == NON_EVALUE:
        return "—"
    if cellule.statut == PRESENT:
        return "P"
    if cellule.statut == RETARD:
        return f"R {cellule.minutes_retard}'" if cellule.minutes_retard else "R"
    if cellule.statut == "sortie_non_badgee":
        return "S"
    if cellule.statut == ABSENT:
        return "A"
    raise ValueError(f"Statut inconnu : {cellule.statut}")


def texte_taux(ligne: LigneEtudiant) -> str:
    taux = ligne.taux_presence
    return "—" if taux is None else f"{taux:g}".replace(".", ",") + " %"


def entete_date(date: str) -> str:
    """'2026-10-05' -> '05/10\\n2026' : deux lignes pour que beaucoup de dates tiennent sur la page."""
    complete = date_courte(date)
    return f"{complete[:5]}\n{complete[6:]}" if len(complete) == 10 else complete


def entete_colonne(fiche: FichePresence, colonne) -> str:
    """L'heure remplace l'année quand deux séances ont lieu le même jour."""
    if sum(c.date == colonne.date for c in fiche.colonnes) > 1:
        return f"{date_courte(colonne.date)[:5]}\n{colonne.heure}"
    return entete_date(colonne.date)


def entetes(fiche: FichePresence) -> list[str]:
    return [*ENTETES_FIXES, *(entete_colonne(fiche, c) for c in fiche.colonnes), *ENTETES_TOTAUX]


def lignes(fiche: FichePresence) -> list[tuple[str, ...]]:
    return [
        (
            l.matricule, l.nom, l.prenom,
            *(texte_cellule(c) for c in l.cellules),
            str(l.nb_present), str(l.nb_retard), str(l.nb_absent), texte_taux(l),
        )
        for l in fiche.lignes
    ]


def titre(fiche: FichePresence) -> str:
    s = fiche.seance
    return f"Fiche de présence — {s.matiere} ({s.type_seance}) — {s.groupe}"


def resume_creneaux(fiche: FichePresence) -> str:
    """Un seul créneau : « Dimanche 08:00–09:30 • Salle A » ; plusieurs : « Dim 08:00–09:30, Lun 08:00–09:30… »."""
    s = fiche.seance
    if len(s.creneaux) <= 1:
        return f"{s.jour} {s.heure_debut}–{s.heure_fin}  •  Salle {s.salle}"
    return ", ".join(f"{c.jour[:3]} {c.heure_debut}–{c.heure_fin}" for c in s.creneaux)


def informations(fiche: FichePresence) -> list[str]:
    s = fiche.seance
    creneaux = resume_creneaux(fiche)
    if len(s.creneaux) > 1:
        creneaux = f"{len(s.creneaux)} créneaux par semaine : {creneaux}"
    return [creneaux, LEGENDE]


def nom_fichier(fiche: FichePresence, extension: str) -> str:
    s = fiche.seance
    return export.nom_fichier(f"{s.matiere}_{s.type_seance}_{s.groupe}", extension, "presences")


def _parametres(fiche: FichePresence, maintenant: datetime | None) -> dict:
    return dict(infos=informations(fiche), unite="étudiant(s)", numeroter=True, maintenant=maintenant)


def _centrees(fiche: FichePresence) -> tuple[int, ...]:
    """Colonnes centrées : toutes sauf Matricule, Nom et Prénom (matricule, dates et totaux)."""
    return (0, *range(3, 3 + len(fiche.colonnes) + len(ENTETES_TOTAUX)))


def exporter_excel(fiche: FichePresence, maintenant: datetime | None = None) -> bytes:
    nb_dates = len(fiche.colonnes)
    largeurs = (16, 24, 22, *([11] * nb_dates), 6, 6, 6, 9)
    return export.exporter_excel(
        titre(fiche), entetes(fiche), lignes(fiche), nom_feuille="Présences",
        largeurs=largeurs, colonnes_centrees=_centrees(fiche), **_parametres(fiche, maintenant),
    )


def exporter_pdf(fiche: FichePresence, maintenant: datetime | None = None) -> bytes:
    nb_dates = len(fiche.colonnes)
    poids = (5.6, 3.6, 3.8, *([2.5] * nb_dates), 1.2, 1.2, 1.2, 3.0)
    return export.exporter_pdf(
        titre(fiche), entetes(fiche), lignes(fiche), largeurs_relatives=poids,
        colonnes_centrees=_centrees(fiche), paysage=True, pied_de_page=export.NOM_SYSTEME,
        **_parametres(fiche, maintenant),
    )
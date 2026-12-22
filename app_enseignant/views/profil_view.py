"""Profil enseignant en lecture seule."""
import flet as ft

from app_enseignant.services.profil_service import ProfilService
from commun.utils.composants import section
from commun.utils.theme import Couleurs, Espaces


def creer_profil(page: ft.Page, id_enseignant: int) -> ft.Control:
    profil = ProfilService().obtenir_profil(id_enseignant)
    if profil is None:
        return ft.Text("Profil enseignant introuvable.", color=Couleurs.TEXTE_DOUX)

    def ligne(libelle, valeur):
        return ft.Row(
            wrap=True, spacing=Espaces.M,
            controls=[
                ft.Text(libelle, color=Couleurs.TEXTE_DOUX, width=150),
                ft.Text(str(valeur) if valeur not in (None, "") else "Non renseigné",
                        color=Couleurs.TEXTE, weight=ft.FontWeight.W_600),
            ],
        )

    informations = ft.Column(spacing=Espaces.M, controls=[
        ligne("Nom", profil["nom"]),
        ligne("Prénom", profil["prenom"]),
        ligne("E-mail", profil["email"]),
        ligne("Téléphone", profil["telephone"]),
    ])
    professionnel = ft.Column(spacing=Espaces.M, controls=[
        ligne("Grade", profil["grade"]),
        ligne("Séances marquées absent", profil["seances_absent"]),
    ])
    return ft.Column(
        expand=True, scroll=ft.ScrollMode.AUTO, spacing=Espaces.L,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            section("Informations personnelles", ft.Icons.PERSON_OUTLINE, informations),
            section("Informations professionnelles", ft.Icons.SCHOOL_OUTLINED, professionnel),
        ],
    )

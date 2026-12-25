"""Simulateur RFID : un point de contrôle virtuel branché sur le serveur local (EF-01 à EF-17).

Usage :  python -m serveur_local.simulateur [--port 8552] [--sans-navigateur] [--base-reelle]
Le journal des accès et les PV sont définitifs (RG-14) : le simulateur refuse la base réelle data/presences.db
sauf avec --base-reelle. Utilisez une copie : $env:PRESENCES_DB = "$env:TEMP\\essai.db".
"""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timedelta

import flet as ft

from commun.database.connexion import CHEMIN_PAR_DEFAUT, chemin_base, exiger_format_courant
from commun.utils.composants import afficher_bandeau, bandeau_message, etat_vide, pastille, section
from commun.utils.theme import Couleurs, Espaces, Rayons, appliquer_theme
from serveur_local.services.serveur_local_service import Decision, ServeurLocal

LED = {"vert": Couleurs.SUCCES, "rouge": Couleurs.DANGER, "orange": Couleurs.AVERTISSEMENT}
COULEUR_STATUT = {"Présent": Couleurs.SUCCES, "En retard": Couleurs.AVERTISSEMENT, "Absent": Couleurs.DANGER,
                  "Sortie non badgée": Couleurs.ACCENT}


def lire_instant(date: str, heure: str) -> datetime:
    return datetime.strptime(f"{date.strip()} {heure.strip()}", "%Y-%m-%d %H:%M")


class Simulateur:
    def __init__(self, page: ft.Page, serveur: ServeurLocal | None = None):
        self.page, self.serveur = page, serveur or ServeurLocal()
        instant = datetime.now()
        self.point = ft.Dropdown(label="Point de contrôle", width=380, on_select=lambda e: self.rafraichir())
        self.sens = ft.RadioGroup(value="entree", content=ft.Row([ft.Radio(value="entree", label="Lecteur d'entrée"),
                                                                ft.Radio(value="sortie", label="Lecteur de sortie")]))
        self.badge = ft.Dropdown(label="Badge présenté", width=380, editable=True, enable_filter=True)
        self.uid = ft.TextField(label="… ou UID tapé (carte inconnue, désactivée)", width=380, dense=True)
        self.date = ft.TextField(label="Date (AAAA-MM-JJ)", value=instant.strftime("%Y-%m-%d"), width=170, dense=True,
                                 on_submit=lambda e: self.horloge_changee())
        self.heure = ft.TextField(label="Heure (HH:MM)", value=instant.strftime("%H:%M"), width=120, dense=True,
                                  on_submit=lambda e: self.horloge_changee())
        self.bandeau = bandeau_message()
        self.led = ft.Container(width=26, height=26, border_radius=13, bgcolor=Couleurs.TEXTE_DOUX)
        self.ecran_l1 = ft.Text("En attente d'un badge", size=20, weight=ft.FontWeight.BOLD, color=Couleurs.BLANC)
        self.ecran_l2 = ft.Text("", size=14, color="#CBD5E1")
        self.porte = ft.Text("Porte fermée", size=13, color="#94A3B8")
        self.zone_seance = ft.Column(spacing=Espaces.S)
        self.zone_passages = ft.Column(spacing=4)
        self.zone_notifications = ft.Column(spacing=6)

    # ---------- actions ----------
    def instant(self) -> datetime | None:
        try:
            return lire_instant(self.date.value, self.heure.value)
        except ValueError:
            afficher_bandeau(self.bandeau, "Date ou heure invalide : format AAAA-MM-JJ et HH:MM (ex. 2027-01-04 et 08:05).", succes=False)
            self.page.update()
            return None

    def avancer(self, minutes: int | None) -> None:
        instant = datetime.now() if minutes is None else self.instant()
        if instant is None:
            return
        instant += timedelta(minutes=minutes or 0)
        self.date.value, self.heure.value = instant.strftime("%Y-%m-%d"), instant.strftime("%H:%M")
        self.horloge_changee()

    def horloge_changee(self) -> None:
        instant = self.instant()
        if instant is not None:
            self.serveur.traiter_echeances(instant)      # le serveur local surveille les échéances en continu
            self.rafraichir()

    def presenter(self) -> None:
        instant = self.instant()
        uid = (self.uid.value or "").strip() or (self.badge.value or "")
        if instant is None:
            return
        if not self.point.value or not uid:
            afficher_bandeau(self.bandeau, "Choisissez un point de contrôle et un badge (ou tapez un UID).", succes=False)
            self.page.update()
            return
        self.afficher(self.serveur.badger(int(self.point.value), uid, self.sens.value, instant))
        self.uid.value = ""
        self.rafraichir()

    def afficher(self, d: Decision) -> None:
        self.led.bgcolor = LED[d.led]
        self.ecran_l1.value = d.message
        self.ecran_l2.value = " — ".join(x for x in (d.personne, d.motif) if x)
        self.porte.value = "Porte déverrouillée" if d.porte_ouverte else "Porte fermée"
        self.bandeau.visible = False

    # ---------- affichage ----------
    def rafraichir(self) -> None:
        points = self.serveur.points()
        self.point.options = [ft.DropdownOption(key=str(i), text=t) for i, t in points]
        if not self.point.value:
            self.point.value = next((str(i) for i, t in points if not t.endswith("(désactivé)")), None)
        self.badge.options = [ft.DropdownOption(key=u, text=t) for u, t in self.serveur.badges()]
        instant = self.instant()
        point_id = int(self.point.value) if self.point.value else None
        self.zone_seance.controls = self._seance(point_id, instant)
        passages = self.serveur.passages(point_id) if point_id else []
        self.zone_passages.controls = [self._passage(p) for p in passages] or [etat_vide(ft.Icons.NFC, "Aucune tentative sur ce point")]
        self.zone_notifications.controls = [
            ft.Text(f"{n['dateenvoi'][:16]}  {n['contenu']}", size=12,
                    color=Couleurs.DANGER if n["type"] == "ENSEIGNANT_ABSENT" else Couleurs.AVERTISSEMENT)
            for n in self.serveur.notifications()] or [etat_vide(ft.Icons.NOTIFICATIONS_NONE, "Aucune notification")]
        self.page.update()

    def _seance(self, point_id: int | None, instant: datetime | None) -> list[ft.Control]:
        s = self.serveur.seance_de_la_salle(point_id, instant) if point_id and instant else None
        if s is None:
            return [etat_vide(ft.Icons.EVENT_BUSY, "Aucune séance ce jour dans cette salle",
                              "Changez la date ou le point de contrôle.")]
        arrivee = ("Enseignant absent (notifié)" if s["enseignant_absent"] and not s["arrivee"]
                   else f"Enseignant arrivé à {s['arrivee']}" if s["arrivee"] else "Enseignant pas encore arrivé")
        entete = ft.Text(f"{s['libelle']} · {s['horaire']} · {s['groupe']} · {s['enseignant']}", weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)
        lignes = [ft.DataRow(cells=[ft.DataCell(ft.Text(e["etudiant"])), ft.DataCell(ft.Text(e["entree"])), ft.DataCell(ft.Text(e["sortie"])),
                                    ft.DataCell(pastille(e["statut"], COULEUR_STATUT.get(e["statut"], Couleurs.TEXTE_DOUX)) if e["statut"] != "—" else ft.Text("—"))])
                  for e in s["etudiants"]]
        tableau = ft.DataTable(columns=[ft.DataColumn(ft.Text(t, weight=ft.FontWeight.BOLD)) for t in ("Étudiant", "Entrée", "Sortie", "Statut")],
                               rows=lignes, heading_row_height=36, data_row_min_height=36, data_row_max_height=40,
                               column_spacing=14, horizontal_margin=6)
        return [entete, ft.Text(arrivee, size=13, color=Couleurs.TEXTE_DOUX), ft.Row([tableau], scroll=ft.ScrollMode.AUTO)]

    @staticmethod
    def _passage(p) -> ft.Control:
        couleur = Couleurs.SUCCES if p["decision"] == "AUTORISE" else Couleurs.DANGER
        return ft.Row(spacing=8, controls=[
            ft.Icon(ft.Icons.CONTACTLESS if p["decision"] == "AUTORISE" else ft.Icons.BLOCK, size=16, color=couleur),
            ft.Text(p["dateheure"][5:16], size=12, color=Couleurs.TEXTE_DOUX, width=90),
            ft.Text(p["personne"] or f"UID {p['uid']}", size=12, color=Couleurs.TEXTE, width=170, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
            ft.Text(p["motif"], size=12, color=couleur, expand=True),
        ])

    def construire(self) -> ft.Control:
        boitier = ft.Container(
            bgcolor=Couleurs.MARINE, border_radius=Rayons.GRAND, padding=Espaces.M, width=380,
            content=ft.Column(spacing=6, controls=[ft.Row([self.led, ft.Text("Afficheur du point de contrôle", size=12, color="#94A3B8")]),
                                                   self.ecran_l1, self.ecran_l2, self.porte]))
        horloge = ft.Row(wrap=True, spacing=6, controls=[
            ft.OutlinedButton(content=ft.Text(t), on_click=lambda e, m=m: self.avancer(m))
            for t, m in (("+1 min", 1), ("+5 min", 5), ("+15 min", 15), ("+1 h", 60), ("Maintenant", None))])
        gauche = section("Boîtier RFID", ft.Icons.NFC, ft.Column(spacing=Espaces.S, controls=[
            self.point, self.sens, self.badge, self.uid,
            ft.Text("Horloge simulée", weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
            ft.Row([self.date, self.heure, ft.IconButton(ft.Icons.CHECK, tooltip="Appliquer l'heure", on_click=lambda e: self.horloge_changee())]),
            horloge,
            ft.Button(content=ft.Text("Présenter le badge"), icon=ft.Icons.CONTACTLESS, on_click=lambda e: self.presenter(), height=44,
                      style=ft.ButtonStyle(bgcolor=Couleurs.PRIMAIRE, color=Couleurs.BLANC, icon_color=Couleurs.BLANC)),
            self.bandeau, boitier]))
        droite = ft.Column(expand=True, spacing=Espaces.M, scroll=ft.ScrollMode.AUTO, controls=[
            section("Séance dans la salle", ft.Icons.EVENT, self.zone_seance),
            section("Dernières tentatives d'accès", ft.Icons.HISTORY, self.zone_passages, hauteur_contenu=220),
            section("Notifications au responsable", ft.Icons.NOTIFICATIONS, self.zone_notifications, couleur=Couleurs.AVERTISSEMENT),
        ])
        titre = ft.Column(spacing=2, controls=[
            ft.Text("Simulateur RFID", size=24, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
            ft.Text(f"Serveur local branché sur {chemin_base()}", size=12, color=Couleurs.TEXTE_DOUX)])
        return ft.Container(padding=Espaces.L, expand=True, content=ft.Column(expand=True, spacing=Espaces.M, controls=[
            titre, ft.Row(expand=True, vertical_alignment=ft.CrossAxisAlignment.START, spacing=Espaces.M,
                          controls=[ft.Column([gauche], scroll=ft.ScrollMode.AUTO), droite])]))


def main(page: ft.Page) -> None:
    appliquer_theme(page, "Simulateur RFID")
    sim = Simulateur(page)
    page.add(sim.construire())
    sim.horloge_changee()


def lancer() -> None:
    p = argparse.ArgumentParser(description="Simulateur RFID (point de contrôle virtuel + serveur local)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8552)
    p.add_argument("--sans-navigateur", action="store_true")
    p.add_argument("--base-reelle", action="store_true", help="autoriser data/presences.db (passages et PV définitifs)")
    a = p.parse_args()
    if chemin_base().resolve() == CHEMIN_PAR_DEFAUT.resolve() and not a.base_reelle:
        raise SystemExit("Le simulateur écrit des passages et des PV définitifs : utilisez une copie de la base.\n"
                         '  $env:PRESENCES_DB = "$env:TEMP\\essai.db"; python -m serveur_local.simulateur\n'
                         "(ou ajoutez --base-reelle si vous le voulez vraiment)")
    exiger_format_courant()
    if a.sans_navigateur:
        os.environ["FLET_FORCE_WEB_SERVER"] = "true"
    ft.run(main, host=a.host, port=a.port, view=None if a.sans_navigateur else ft.AppView.WEB_BROWSER)


if __name__ == "__main__":
    lancer()

"""Serveur local : décision d'accès au badgeage et calcul des présences (EF-01 à EF-17, RG-01 à RG-10, UC06, UC08).

L'horloge est passée en paramètre (`instant`) : le simulateur fait avancer le temps, le futur serveur réel passera datetime.now().
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from app_admin.services.agent_service import normaliser_uid
from app_responsable.services.tableau_de_bord_service import jour_de
from commun.repositories.serveur_local_repository import ServeurLocalRepository


@dataclass(frozen=True)
class Seuils:
    """Seuils paramétrables (en minutes). shortcut: valeurs par défaut du cahier ; à lire en base quand le responsable pourra les régler."""
    retard: int = 15                 # EF-10 : au-delà, « En retard »
    avance_enseignant: int = 15      # EF-03 : l'enseignant entre 15 min avant le début
    enseignant_absent: int = 30      # EF-16
    salle_vide: int = 15             # EF-17 : après l'arrivée de l'enseignant
    sortie: int = 10                 # EF-15 : après la fin de la séance


@dataclass(frozen=True)
class Decision:
    """Ce que le point de contrôle affiche (EF-06, EF-07)."""
    message: str                     # « Accès autorisé », « Accès refusé », « Sortie enregistrée »
    motif: str = ""                  # Carte invalide, Carte désactivée, Cours non programmé, Enseignant non arrivé...
    porte_ouverte: bool = False
    led: str = "rouge"               # vert, rouge, orange (porte ouverte avec avertissement)
    personne: str = ""
    statut: str = ""                 # present, en_retard (entrée d'un étudiant)


REFUS_POINT = "Point de contrôle inconnu ou désactivé"
STATUTS = {"present": "Présent", "en_retard": "En retard", "absent": "Absent", "sortie_non_badgee": "Sortie non badgée"}


def _a(date: str, heure: str) -> datetime:
    return datetime.combine(datetime.fromisoformat(date).date(), time.fromisoformat(heure))


def _texte(instant: datetime) -> str:
    return instant.strftime("%Y-%m-%d %H:%M:%S")


def duree(debut: str, fin: str) -> str:
    minutes = int((datetime.fromisoformat(fin) - datetime.fromisoformat(debut)).total_seconds() // 60)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


class ServeurLocal:
    def __init__(self, repository: ServeurLocalRepository | None = None, seuils: Seuils = Seuils()):
        self._repo = repository or ServeurLocalRepository()
        self.seuils = seuils

    # ---------- badgeage ------------------------------------------------------------------------------
    def badger(self, point_id: int, uid: str, sens: str, instant: datetime) -> Decision:
        point = self._repo.point(point_id)
        if point is None or not point["actif"] or point["salle_id"] is None:
            return Decision("Accès refusé", REFUS_POINT, porte_ouverte=sens == "sortie")   # ES-06 : requête rejetée, rien n'est journalisé
        self.traiter_echeances(instant)
        uid = normaliser_uid(uid)
        porteur = self._repo.porteur(uid) if uid else None
        journal = {"horodatage": _texte(instant), "uid": uid or "?", "type_personne": None, "personne_id": None, "personne": None,
                   "salle_id": point["salle_id"], "salle": point["salle"], "point_controle_id": point["id"], "sens": sens}
        if porteur is None:
            motif = "Carte désactivée" if uid and self._repo.uid_connu(uid) else "Carte invalide"
            self._repo.enregistrer_passage(journal | {"decision": "refuse", "motif": motif})
            if sens == "sortie":       # EO-01 : la porte s'ouvre toujours de l'intérieur
                return Decision("Sortie", motif, porte_ouverte=True, led="orange")
            return Decision("Accès refusé", motif)
        journal |= {"type_personne": porteur["type"], "personne_id": porteur["id"], "personne": porteur["personne"]}
        if sens == "sortie":
            return self._sortie(point, porteur, journal, instant)
        return {"agent": self._entree_agent, "enseignant": self._entree_enseignant,
                "etudiant": self._entree_etudiant}[porteur["type"]](point, porteur, journal, instant)

    def _refuser(self, journal: dict, porteur, motif: str) -> Decision:
        self._repo.enregistrer_passage(journal | {"decision": "refuse", "motif": motif})
        return Decision("Accès refusé", motif, personne=porteur["personne"])

    def _entree_agent(self, point, porteur, journal: dict, instant: datetime) -> Decision:
        self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": "Agent de service"})       # EF-05
        return Decision("Accès autorisé", "Agent de service", True, "vert", porteur["personne"])

    def _entree_enseignant(self, point, porteur, journal: dict, instant: datetime) -> Decision:
        date = instant.date().isoformat()
        seance = next((s for s in self._repo.seances_du_jour(jour_de(instant), salle_id=point["salle_id"], enseignant_id=porteur["id"])
                       if _a(date, s["heure_debut"]) - timedelta(minutes=self.seuils.avance_enseignant) <= instant < _a(date, s["heure_fin"])),
                      None)
        if seance is None:
            return self._refuser(journal, porteur, "Cours non programmé")                                   # EF-03
        self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": seance["libelle"]},
                                       arrivee=(seance["id"], date, _texte(instant)))
        return Decision("Accès autorisé", f"{seance['libelle']} — {seance['groupe']}", True, "vert", porteur["personne"])

    def _entree_etudiant(self, point, porteur, journal: dict, instant: datetime) -> Decision:
        date = instant.date().isoformat()
        seances = [s for s in self._repo.seances_du_jour(jour_de(instant), salle_id=point["salle_id"], etudiant_id=porteur["id"])
                   if _a(date, s["heure_debut"]) - timedelta(minutes=self.seuils.avance_enseignant) <= instant < _a(date, s["heure_fin"])]
        if not seances:
            return self._refuser(journal, porteur, "Cours non programmé")                                   # EF-04
        seance = seances[0]
        jour = self._repo.seance_jour(seance["id"], date)
        if jour is None or jour["enseignant_arrive_le"] is None:
            return self._refuser(journal, porteur, "Enseignant non arrivé")                                 # RG-03
        deja = self._repo.pointage(seance["id"], date, porteur["id"])
        if deja is not None:                                                                                  # EF-13 : pas de doublon
            self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": "Présence déjà enregistrée"})
            return Decision("Accès autorisé", "Présence déjà enregistrée", True, "vert", porteur["personne"], deja["statut"])
        limite = _a(date, seance["heure_debut"]) + timedelta(minutes=self.seuils.retard)
        statut = "present" if instant <= limite else "en_retard"                                             # EF-10, EF-11
        self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": STATUTS[statut]},
                                       entree=(seance["id"], date, porteur["id"], _texte(instant), statut))
        return Decision("Accès autorisé", STATUTS[statut], True, "vert", porteur["personne"], statut)

    def _sortie(self, point, porteur, journal: dict, instant: datetime) -> Decision:
        if porteur["type"] != "etudiant":
            self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": "Sortie"})
            return Decision("Sortie enregistrée", "", True, "vert", porteur["personne"])
        p = self._repo.derniere_entree(porteur["id"], instant.date().isoformat(), point["salle_id"])
        if p is None:                                                                                         # UC06 A5
            motif = "Aucune entrée enregistrée"
        elif p["sortie"] is not None:                                                                         # UC06 A6
            motif = "Sortie déjà enregistrée"
        else:
            self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": "Sortie"},
                                           sortie=(p["seance_id"], p["date_seance"], porteur["id"], _texte(instant)))
            return Decision("Sortie enregistrée", f"Durée de présence : {duree(p['entree'], _texte(instant))}", True, "vert",
                            porteur["personne"])
        self._repo.enregistrer_passage(journal | {"decision": "autorise", "motif": motif})
        return Decision("Sortie", motif, True, "orange", porteur["personne"])                                # EO-01

    # ---------- échéances : à appeler à chaque tic d'horloge (idempotent) -------------------------------
    def traiter_echeances(self, instant: datetime) -> None:
        """shortcut: ne traite que la date de `instant` ; un serveur arrêté plusieurs jours devra rattraper les jours manqués."""
        date, maintenant = instant.date().isoformat(), _texte(instant)
        for s in self._repo.seances_du_jour(jour_de(instant)):
            debut, fin = _a(date, s["heure_debut"]), _a(date, s["heure_fin"])
            jour = self._repo.seance_jour(s["id"], date)
            arrivee = jour["enseignant_arrive_le"] if jour else None
            libelle = f"{s['libelle']} du {date} {s['heure_debut']}-{s['heure_fin']} ({s['groupe']}, salle {s['salle']})"
            if arrivee is None:
                if instant >= debut + timedelta(minutes=self.seuils.enseignant_absent) and (jour is None or jour["etat"] == "normale"):
                    self._repo.marquer_enseignant_absent(                                                     # EF-16
                        s["id"], date, maintenant, f"Enseignant absent : {s['enseignant']} n'a pas badgé — {libelle}.")
                continue                  # séance non tenue : pas d'absences ni de PV pour les étudiants
            limite_vide = datetime.fromisoformat(arrivee) + timedelta(minutes=self.seuils.salle_vide)
            if instant >= limite_vide and self._repo.entrees_avant(s["id"], date, _texte(limite_vide)) == 0:  # EF-17
                self._repo.creer_pv({"horodatage": maintenant, "seance_id": s["id"], "date_seance": date,
                                     "seance": f"{s['libelle']}, {s['jour']} {s['heure_debut']}-{s['heure_fin']}",
                                     "enseignant": s["enseignant"], "groupe": s["groupe"], "salle": s["salle"],
                                     "enseignant_arrive_le": arrivee, "effectif": self._repo.effectif(s["liste_id"])},
                                    f"PV d'absence collective : aucun étudiant présent 15 min après l'arrivée de l'enseignant — {libelle}.")
            if instant >= fin:
                self._repo.marquer_absents(s["id"], date, s["liste_id"])                                       # EF-12
            if instant >= fin + timedelta(minutes=self.seuils.sortie):
                self._repo.marquer_sorties_non_badgees(s["id"], date)                                          # EF-15

    # ---------- consultation pour le simulateur ---------------------------------------------------------
    def points(self) -> list[tuple[int, str]]:
        return [(r["id"], f"{r['identifiant']} — salle {r['salle'] or '(aucune)'}" + ("" if r["actif"] else " (désactivé)"))
                for r in self._repo.points()]

    def badges(self) -> list[tuple[str, str]]:
        types = {"etudiant": "Étudiant", "enseignant": "Enseignant", "agent": "Agent"}
        return [(r["uid"], f"{types[r['type']]} — {r['personne']} ({r['uid']})") for r in self._repo.badges_actifs()]

    def seance_de_la_salle(self, point_id: int, instant: datetime) -> dict | None:
        """Séance du jour dans la salle du point : celle en cours, sinon la prochaine, sinon la dernière."""
        point = self._repo.point(point_id)
        if point is None or point["salle_id"] is None:
            return None
        date = instant.date().isoformat()
        seances = self._repo.seances_du_jour(jour_de(instant), salle_id=point["salle_id"])
        if not seances:
            return None
        s = next((s for s in seances if instant < _a(date, s["heure_fin"]) + timedelta(minutes=self.seuils.sortie)), seances[-1])
        jour = self._repo.seance_jour(s["id"], date)
        return {"libelle": s["libelle"], "horaire": f"{s['heure_debut']} – {s['heure_fin']}", "enseignant": s["enseignant"],
                "groupe": s["groupe"], "arrivee": (jour["enseignant_arrive_le"] or "")[11:16] if jour else "",
                "enseignant_absent": bool(jour and jour["etat"] == "enseignant_absent"),
                "etudiants": [{"etudiant": r["etudiant"], "entree": (r["entree"] or "")[11:16], "sortie": (r["sortie"] or "")[11:16],
                               "statut": STATUTS.get(r["statut"], "—")} for r in self._repo.pointages(s["id"], date, s["liste_id"])]}

    def passages(self, point_id: int) -> list:
        return self._repo.passages(point_id)

    def notifications(self) -> list:
        return self._repo.notifications()

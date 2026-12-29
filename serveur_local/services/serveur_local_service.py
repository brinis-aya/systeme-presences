"""Serveur local : décision d'accès au badgeage et calcul des présences (EF-01 à EF-17, RG-01 à RG-10, UC06, UC08).

L'horloge est passée en paramètre (`instant`) : le simulateur fait avancer le temps, le futur serveur réel passera datetime.now().
Le journal `tentativeacces` contient les tentatives d'entrée (EF-08) et les sorties des enseignants (EF-15). La table n'a pas de
colonne « sens » : pour un enseignant, le premier badgeage autorisé d'une séance est son entrée, les suivants sont des sorties.
La sortie d'un étudiant est écrite dans `presence.heuresortie`.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from app_admin.services.agent_service import normaliser_uid
from commun.models.libelles import MOTIFS_REFUS, STATUTS
from commun.repositories.serveur_local_repository import ServeurLocalRepository


@dataclass(frozen=True)
class Seuils:
    """Seuils en minutes : valeurs du cahier, utilisées tant que le responsable n'a rien réglé dans la table `seuil`."""
    retard: int = 15                 # EF-10 : au-delà, « En retard »
    avance_enseignant: int = 15      # EF-03 : l'enseignant entre 15 min avant le début
    enseignant_absent: int = 30      # EF-16
    salle_vide: int = 30             # EF-17, et limite d'entrée des étudiants (EF-04, EF-24)
    sortie: int = 10                 # EF-15 : après la fin de la séance


@dataclass(frozen=True)
class Decision:
    """Ce que le point de contrôle affiche (EF-06, EF-07)."""
    message: str                     # « Accès autorisé », « Accès refusé », « Sortie enregistrée »
    motif: str = ""                  # Carte invalide, Carte désactivée, Cours non programmé, Enseignant non arrivé...
    porte_ouverte: bool = False
    led: str = "rouge"               # vert, rouge, orange (porte ouverte avec avertissement)
    personne: str = ""
    statut: str = ""                 # PRESENT, EN_RETARD (entrée d'un étudiant)


REFUS_POINT = "Point de contrôle inconnu ou désactivé"


def _a(date: str, heure: str) -> datetime:
    return datetime.combine(datetime.fromisoformat(date).date(), time.fromisoformat(heure))


def _texte(instant: datetime) -> str:
    return instant.strftime("%Y-%m-%d %H:%M:%S")


def duree(debut: str, fin: str) -> str:
    minutes = int((datetime.fromisoformat(fin) - datetime.fromisoformat(debut)).total_seconds() // 60)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


def limite_entree(seance, minutes: int) -> datetime:
    """Dernier instant d'une première entrée : après le début, ou après l'arrivée de l'enseignant si elle est plus tardive."""
    depart = max(_a(seance["date"], seance["heure_debut"]), _a(seance["date"], seance["arrivee"]))
    return depart + timedelta(minutes=minutes)


class ServeurLocal:
    def __init__(self, repository: ServeurLocalRepository | None = None):
        self._repo = repository or ServeurLocalRepository()

    @property
    def seuils(self) -> Seuils:
        s = self._repo.seuils()
        return Seuils(s["retard"], s["delaientreeenseignant"], s["absenceenseignant"], s["sallesansetudiant"], s["sortienonbadgee"]) if s else Seuils()

    # ---------- badgeage ------------------------------------------------------------------------------
    def badger(self, point_id: int, uid: str, sens: str, instant: datetime) -> Decision:
        point = self._repo.point(point_id)
        if point is None or not point["actif"] or point["salle_id"] is None:
            return Decision("Accès refusé", REFUS_POINT, porte_ouverte=sens == "sortie")   # ES-06 : requête rejetée, rien n'est journalisé
        self.traiter_echeances(instant)
        uid = normaliser_uid(uid)
        badge = self._repo.badge(uid) if uid else None
        tentative = {"uid": uid or "?", "dateheure": _texte(instant), "idbadge": badge["idbadge"] if badge else None,
                     "idsalle": point["salle_id"], "idpoint": point["id"], "idseance": None, "decision": "AUTORISE", "motif": None}
        if badge is None or badge["id"] is None:
            motif = "CARTE_DESACTIVEE" if badge else "CARTE_INVALIDE"
            if sens == "sortie":       # EO-01 : la porte s'ouvre toujours de l'intérieur
                return Decision("Sortie", MOTIFS_REFUS[motif], porte_ouverte=True, led="orange")
            return self._refuser(tentative, "", motif)
        if sens == "sortie":
            return self._sortie(point, badge, tentative, instant)
        return {"agent": self._entree_agent, "enseignant": self._entree_enseignant,
                "etudiant": self._entree_etudiant}[badge["type"]](point, badge, tentative, instant)

    def _refuser(self, tentative: dict, personne: str, motif: str) -> Decision:
        self._repo.enregistrer_tentative(tentative | {"decision": "REFUSE", "motif": motif})
        return Decision("Accès refusé", MOTIFS_REFUS[motif], personne=personne)

    def _seance_ouverte_a(self, instant: datetime, **filtres) -> dict | None:
        """Séance du jour dont la fenêtre d'accès (un peu avant le début, jusqu'à la fin) contient l'instant."""
        avance = timedelta(minutes=self.seuils.avance_enseignant)
        ouvertes = [s for s in self._repo.seances_du_jour(instant.date().isoformat(), **filtres)
                    if _a(s["date"], s["heure_debut"]) - avance <= instant < _a(s["date"], s["heure_fin"])]
        # une séance « Enseignant absent » ne doit pas masquer la suivante, déjà accessible
        return next((s for s in ouvertes if s["etat"] != "ENSEIGNANT_ABSENT"), ouvertes[0] if ouvertes else None)

    def _entree_agent(self, point, badge, tentative: dict, instant: datetime) -> Decision:
        self._repo.enregistrer_tentative(tentative)                                                          # EF-05
        return Decision("Accès autorisé", "Agent de service", True, "vert", badge["personne"])

    def _entree_enseignant(self, point, badge, tentative: dict, instant: datetime) -> Decision:
        seance = self._seance_ouverte_a(instant, salle_id=point["salle_id"], enseignant_id=badge["id"])
        if seance is None:
            return self._refuser(tentative, badge["personne"], "COURS_NON_PROGRAMME")                      # EF-03
        if seance["etat"] == "ENSEIGNANT_ABSENT":                                         # EF-03 : porte ouverte, séance non rouverte
            self._repo.enregistrer_tentative(tentative | {"idseance": seance["id"]})
            return Decision("Accès autorisé", "Séance marquée « Enseignant absent »", True, "orange", badge["personne"])
        self._repo.enregistrer_tentative(tentative | {"idseance": seance["id"]}, arrivee=True)
        return Decision("Accès autorisé", f"{seance['libelle']} — {seance['groupe']}", True, "vert", badge["personne"])

    def _entree_etudiant(self, point, badge, tentative: dict, instant: datetime) -> Decision:
        seance = self._seance_ouverte_a(instant, salle_id=point["salle_id"], etudiant_id=badge["id"])
        if seance is None:
            return self._refuser(tentative, badge["personne"], "COURS_NON_PROGRAMME")                      # EF-04
        tentative |= {"idseance": seance["id"]}
        if seance["arrivee"] is None:
            return self._refuser(tentative, badge["personne"], "ENSEIGNANT_NON_ARRIVE")                    # RG-03
        deja = self._repo.presence(seance["id"], badge["id"])
        entre = deja is not None and deja["heureentree"] is not None
        if not entre and (instant > limite_entree(seance, self.seuils.salle_vide)
                          or self._repo.pv_existe(seance["id"])):                                       # RG-10 : entrée fermée
            return self._refuser(tentative, badge["personne"], "RETARD_DEPASSE")                               # EF-11
        if deja is not None:                                                                                  # EF-13 : pas de doublon
            self._repo.enregistrer_tentative(tentative)
            return Decision("Accès autorisé", "Présence déjà enregistrée", True, "vert", badge["personne"], deja["statut"])
        limite = _a(seance["date"], seance["heure_debut"]) + timedelta(minutes=self.seuils.retard)
        statut = "PRESENT" if instant <= limite else "EN_RETARD"                                             # EF-10, EF-11
        self._repo.enregistrer_tentative(tentative, entree=(badge["id"], statut))
        return Decision("Accès autorisé", STATUTS[statut], True, "vert", badge["personne"], statut)

    def _sortie_enseignant(self, point, badge, tentative: dict, instant: datetime) -> Decision:
        """EF-15 : écrite au journal, seulement après une entrée (sinon elle serait relue comme une entrée)."""
        entrees = [s for s in self._repo.seances_du_jour(instant.date().isoformat(), salle_id=point["salle_id"], enseignant_id=badge["id"])
                   if self._repo.enseignant_entre(s["id"], badge["id"], _texte(instant))]
        delai = timedelta(minutes=self.seuils.sortie)
        seance = next((s for s in entrees if instant <= _a(s["date"], s["heure_fin"]) + delai), None)
        if seance is None:
            motif = "Délai de badgeage de sortie dépassé" if entrees else "Aucune entrée enregistrée"
            return Decision("Sortie", motif, True, "orange", badge["personne"])                               # EO-01
        self._repo.enregistrer_tentative(tentative | {"idseance": seance["id"]})
        return Decision("Sortie enregistrée", "", True, "vert", badge["personne"])

    def _sortie(self, point, badge, tentative: dict, instant: datetime) -> Decision:
        if badge["type"] == "enseignant":
            return self._sortie_enseignant(point, badge, tentative, instant)
        if badge["type"] != "etudiant":
            return Decision("Sortie", "", True, "vert", badge["personne"])
        p = self._repo.derniere_entree(badge["id"], instant.date().isoformat(), point["salle_id"])
        if p is None or p["heuresortie"] is not None:                                                         # UC06 A5, A6 ; EO-01
            return Decision("Sortie", "Sortie déjà enregistrée" if p else "Aucune entrée enregistrée", True, "orange", badge["personne"])
        if instant > _a(p["date_seance"], p["fin_seance"]) + timedelta(minutes=self.seuils.sortie):           # EF-15
            return Decision("Sortie", "Délai de badgeage de sortie dépassé", True, "orange", badge["personne"])
        self._repo.enregistrer_sortie(p, _texte(instant))
        return Decision("Sortie enregistrée", f"Durée de présence : {duree(p['heureentree'], _texte(instant))}", True, "vert", badge["personne"])

    # ---------- échéances : à appeler à chaque tic d'horloge (idempotent) -------------------------------
    def traiter_echeances(self, instant: datetime) -> None:
        """shortcut: ne traite que la date de `instant` ; un serveur arrêté plusieurs jours devra rattraper les jours manqués."""
        self._repo.generer_seances(instant)  # séances datées issues de la semaine type
        maintenant, seuils = _texte(instant), self.seuils
        for s in self._repo.seances_du_jour(instant.date().isoformat()):
            debut, fin = _a(s["date"], s["heure_debut"]), _a(s["date"], s["heure_fin"])
            libelle = f"{s['libelle']} du {s['date']} {s['heure_debut']}-{s['heure_fin']} ({s['groupe']}, salle {s['salle']})"
            if s["arrivee"] is None:
                if s["etat"] == "PLANIFIEE" and instant >= debut + timedelta(minutes=seuils.enseignant_absent):  # EF-16
                    self._repo.marquer_enseignant_absent(
                        s["id"], maintenant, f"Enseignant absent : {s['enseignant']} n'a pas badgé — {libelle}.")
                continue                  # séance non tenue : pas d'absences ni de PV pour les étudiants
            limite_vide = limite_entree(s, seuils.salle_vide)
            if instant >= limite_vide and self._repo.entrees_avant(s["id"], _texte(limite_vide)) == 0:            # EF-17
                self._repo.creer_pv(
                    s["id"], maintenant,
                    f"{libelle}. Enseignant : {s['enseignant']}, arrivé à {s['arrivee'][:5]}. {self._repo.effectif(s['id'])} étudiant(s) attendu(s), aucun présent.",
                    f"PV d'absence collective : aucun étudiant présent {seuils.salle_vide} min après "
                    f"{'l’arrivée de l’enseignant' if _a(s['date'], s['arrivee']) > debut else 'le début de la séance'} — {libelle}.")
                if s["etat"] != "TERMINEE":
                    self._repo.marquer_absents(s["id"])                                                        # EF-17
            if s["etat"] != "TERMINEE" and instant > limite_vide:
                self._repo.marquer_absents(s["id"])                                                            # EF-12
            if instant >= fin and s["etat"] != "TERMINEE":
                self._repo.terminer(s["id"])                                                                   # EF-12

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
        seances = self._repo.seances_du_jour(instant.date().isoformat(), salle_id=point["salle_id"])
        if not seances:
            return None
        s = next((s for s in seances if instant < _a(s["date"], s["heure_fin"]) + timedelta(minutes=self.seuils.sortie)), seances[-1])
        return {"libelle": s["libelle"], "horaire": f"{s['heure_debut']} – {s['heure_fin']}", "enseignant": s["enseignant"],
                "groupe": s["groupe"], "arrivee": (s["arrivee"] or "")[:5], "enseignant_absent": s["etat"] == "ENSEIGNANT_ABSENT",
                "etudiants": [{"etudiant": r["etudiant"], "entree": (r["heureentree"] or "")[11:16], "sortie": (r["heuresortie"] or "")[11:16],
                               "statut": STATUTS.get(r["statut"], "—")} for r in self._repo.presences(s["id"])]}

    def passages(self, point_id: int) -> list[dict]:
        return [dict(r) | {"motif": MOTIFS_REFUS.get(r["motif"], "Accès autorisé")} for r in self._repo.passages(point_id)]

    def notifications(self) -> list:
        return self._repo.notifications()

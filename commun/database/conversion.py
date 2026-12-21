"""Conversion d'une base à l'ancien format (migration/schema_v1.sql) vers le schéma courant (schema.sql).

Principe : la base d'origine est seulement lue ; tout est écrit dans une base neuve. Ce que le nouveau schéma ne peut
pas contenir n'est jamais abandonné en silence : c'est dit dans le compte rendu, et la sauvegarde garde l'original.
"""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from commun.repositories.base import duree
from commun.repositories.compte_repository import SANS_MOT_DE_PASSE, creer_personne, creer_utilisateur

JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")          # date.weekday()
TYPE_SALLE_PAR_DEFAUT = "TD"
TYPES_SALLE = {"Amphithéâtre": "AMPHITHEATRE", "TD": "TD", "TP": "TP"}
STATUTS = {"present": "PRESENT", "retard": "EN_RETARD", "en_retard": "EN_RETARD", "absent": "ABSENT", "sortie_non_badgee": "SORTIE_NON_BADGEE"}
MOTIFS = {"Carte invalide": "CARTE_INVALIDE", "Carte désactivée": "CARTE_DESACTIVEE", "Cours non programmé": "COURS_NON_PROGRAMME",
          "Enseignant non arrivé": "ENSEIGNANT_NON_ARRIVE"}


class Conversion:
    def __init__(self, source: sqlite3.Connection, cible: sqlite3.Connection, *, du: date, semaines: int = 1):
        self.src, self.cx, self.du, self.semaines = source, cible, du, semaines
        self.tables = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        self.compte_rendu: list[str] = []
        self.personnes: dict[tuple[str, int], int] = {}          # (ancienne table, ancien id) -> idpersonne
        self.seances: dict[tuple[int, str], int] = {}            # (ancienne séance hebdomadaire, date) -> idseance
        self.logins: set[str] = set()
        self.emails: set[str] = set()

    # ---------- outils --------------------------------------------------------------------------------
    def lire(self, table: str) -> list[sqlite3.Row]:
        return self.src.execute(f'SELECT * FROM "{table}"').fetchall() if table in self.tables else []

    def dire(self, message: str) -> None:
        self.compte_rendu.append(message)

    def perdus(self, table: str, nombre: int, raison: str) -> None:
        if nombre:
            self.dire(f"ATTENTION {table} : {nombre} ligne(s) non reprises ({raison}) ; elles restent dans la sauvegarde.")

    def _login(self, voulu: str, role: str) -> str:
        login, n = voulu, 1
        while login.lower() in self.logins:
            login, n = f"{voulu}_{role}" + (str(n) if n > 1 else ""), n + 1
        if login != voulu:
            self.dire(f"ATTENTION identifiant « {voulu} » porté par deux comptes : celui du rôle {role} devient « {login} » (même mot de passe).")
        self.logins.add(login.lower())
        return login

    def _email(self, email: str | None, qui: str) -> str | None:
        email = (email or "").strip().lower() or None
        if email in self.emails:
            self.dire(f"ATTENTION e-mail de {qui} déjà utilisé par un autre compte : laissé vide.")
            return None
        if email:
            self.emails.add(email)
        return email

    def _compte(self, table: str, role: str, r: sqlite3.Row, login: str, hache: str, archives: set[int]) -> int:
        login = self._login(login, role)
        id_ = creer_utilisateur(self.cx, login, hache, r["nom"] or login, r["prenom"] or "",
                                self._email(r["email"] if "email" in r.keys() else None, login),
                                statut="SUPPRIME" if r["id"] in archives else "ACTIF")
        self.personnes[table, r["id"]] = id_
        return id_

    # ---------- étapes --------------------------------------------------------------------------------
    def referentiels(self) -> None:
        for table, cle in (("niveau", "idniveau"), ("specialite", "idspecialite")):
            self.cx.executemany(f"INSERT INTO {table}({cle}, libelle) VALUES (?, ?)", [(r["id"], r["nom"]) for r in self.lire(table)])
        self.cx.executemany("INSERT INTO matiere(idmatiere, nom) VALUES (?, ?)", [(r["id"], r["nom"]) for r in self.lire("matiere")])
        types = {r["salle_id"]: TYPES_SALLE[r["type"]] for r in self.lire("salle_type")}
        for r in self.lire("salle"):
            if r["id"] not in types:
                self.dire(f"À VÉRIFIER salle « {r['nom']} » : type inconnu, mis à {TYPE_SALLE_PAR_DEFAUT} (page Salles pour corriger).")
            self.cx.execute("INSERT INTO salle(idsalle, nom, type) VALUES (?, ?, ?)", (r["id"], r["nom"], types.get(r["id"], TYPE_SALLE_PAR_DEFAUT)))
        self.cx.executemany("INSERT INTO liste(idliste, nom, idniveau, idspecialite) VALUES (?, ?, ?, ?)",
                            [(r["id"], r["nom"], r["niveau_id"], r["specialite_id"]) for r in self.lire("liste")])

    def comptes(self) -> None:
        # les administrateurs d'abord : en cas d'identifiant en double, c'est le leur qui est conservé
        for r in self.lire("administrateur"):
            self.cx.execute("INSERT INTO administrateur VALUES (?)", (self._compte("administrateur", "administrateur", r, r["username"], r["mot_de_passe"], set()),))
        for r in self.lire("responsable"):
            self.cx.execute("INSERT INTO responsabledepartement VALUES (?)", (self._compte("responsable", "responsable", r, r["username"], r["mot_de_passe"], set()),))
        archives = {r["enseignant_id"] for r in self.lire("enseignant_archive")}
        for r in self.lire("enseignant"):
            self.cx.execute("INSERT INTO enseignant(idpersonne) VALUES (?)", (self._compte("enseignant", "enseignant", r, r["username"], r["mot_de_passe"], archives),))
        archives = {r["etudiant_id"] for r in self.lire("etudiant_archive")}
        mots_de_passe = {r["etudiant_id"]: r["mot_de_passe"] for r in self.lire("etudiant_compte")}
        etudiants = self.lire("etudiant")
        for r in etudiants:
            id_ = self._compte("etudiant", "etudiant", r, r["matricule"], mots_de_passe.get(r["id"], SANS_MOT_DE_PASSE), archives)
            self.cx.execute("INSERT INTO etudiant(idpersonne, matricule) VALUES (?, ?)", (id_, r["matricule"]))
        sans = sum(r["id"] not in mots_de_passe for r in etudiants)
        if sans:
            self.dire(f"À FAIRE {sans} étudiant(s) sans mot de passe : bouton « Nouveau mot de passe » de la page Utilisateurs.")
        sans = self.cx.execute("SELECT COUNT(*) FROM utilisateur u JOIN personne p USING(idpersonne) WHERE p.email IS NULL").fetchone()[0]
        if sans:
            self.dire(f"À FAIRE {sans} compte(s) sans e-mail (obligatoire, conflit 14) : à compléter dans la page Utilisateurs.")

    def groupes(self) -> None:
        """Le niveau et la spécialité d'un étudiant ne viennent plus que de ses groupes (vueetudiant)."""
        liens = self.lire("liste_etudiant")
        self.cx.executemany("INSERT INTO appartenance(idetudiant, idliste) VALUES (?, ?)",
                            [(self.personnes["etudiant", r["etudiant_id"]], r["liste_id"]) for r in liens])
        classe_du_groupe = {r["id"]: (r["niveau_id"], r["specialite_id"]) for r in self.lire("liste")}
        classes: dict[int, set] = {}
        for r in liens:
            classes.setdefault(r["etudiant_id"], set()).add(classe_du_groupe[r["liste_id"]])
        crees: dict[tuple, int] = {}
        for e in self.lire("etudiant"):
            classe = (e["niveau_id"], e["specialite_id"])
            if e["id"] not in classes:                            # sans cela, son niveau et sa spécialité seraient perdus
                if classe not in crees:
                    nom = " ".join(self.cx.execute("SELECT (SELECT libelle FROM niveau WHERE idniveau = ?), "
                                                   "(SELECT libelle FROM specialite WHERE idspecialite = ?)", classe).fetchone()) + " (à affecter)"
                    crees[classe] = self.cx.execute("INSERT INTO liste(nom, idniveau, idspecialite) VALUES (?, ?, ?)", (nom, *classe)).lastrowid
                    self.dire(f"À VÉRIFIER groupe « {nom} » créé pour garder le niveau et la spécialité des étudiants sans groupe.")
                self.cx.execute("INSERT INTO appartenance VALUES (?, ?)", (self.personnes["etudiant", e["id"]], crees[classe]))
            elif classes[e["id"]] != {classe}:
                self.dire(f"À VÉRIFIER étudiant {e['matricule']} : ses groupes n'ont pas tous son niveau et sa spécialité (conflit 11).")

    def agents_points_badges(self) -> None:
        fonctions = 0
        for r in self.lire("agent"):
            id_ = creer_personne(self.cx, r["nom"], r["prenom"], telephone=r["telephone"])
            self.cx.execute("INSERT INTO agentservice VALUES (?)", (id_,))
            self.personnes["agent", r["id"]] = id_
            fonctions += bool(r["fonction"])
        self.perdus("agent (colonne fonction)", fonctions, "colonne absente du nouveau schéma")
        self.cx.executemany("INSERT INTO pointcontrole(idpoint, nom, localisation, statut, cleauthentification, idsalle) VALUES (?, ?, ?, ?, ?, ?)",
                            [(r["id"], r["identifiant"], r["description"], "ACTIF" if r["actif"] else "DESACTIVE", r["cle_hash"], r["salle_id"])
                             for r in self.lire("point_controle")])
        vus: set[str] = set()
        doublons = motifs = 0
        for r in sorted(self.lire("badge"), key=lambda r: (-r["actif"], -r["id"])):        # le badge actif, sinon le plus récent
            if r["uid"] in vus:
                doublons += 1
                continue
            vus.add(r["uid"])
            motifs += bool(r["motif_desactivation"])
            porteur = next(self.personnes[t, r[f"{t}_id"]] for t in ("etudiant", "enseignant", "agent") if r[f"{t}_id"] is not None)
            self.cx.execute("INSERT INTO badge(idbadge, uid, dateattribution, datedesactivation, statut, idpersonne) VALUES (?, ?, ?, ?, ?, ?)",
                            (r["id"], r["uid"], r["associe_le"][:10], (r["desactive_le"] or "")[:10] or None,
                             "ACTIF" if r["actif"] else "DESACTIVE", porteur))
        self.perdus("badge (motif de désactivation)", motifs, "colonne absente du nouveau schéma")
        self.perdus("badge", doublons, "même UID : une seule personne par badge dans le nouveau schéma")

    def _dates(self, seance: sqlite3.Row) -> set[str]:
        """Prochaines occurrences de la séance hebdomadaire + celles qui ont déjà des présences."""
        premiere = self.du + timedelta(days=(JOURS.index(seance["jour"]) - self.du.weekday()) % 7)
        return ({(premiere + timedelta(weeks=n)).isoformat() for n in range(self.semaines)}
                | {r["date_seance"] for r in self.lire("seance_jour") if r["seance_id"] == seance["id"]}
                | {self._date_rapport(r, seance) for r in self.lire("rapport") if r["seance_id"] == seance["id"]})

    @staticmethod
    def _date_rapport(rapport: sqlite3.Row, seance: sqlite3.Row) -> str:
        """Dernière occurrence de la séance au jour de saisie du rapport (il peut être saisi un autre jour)."""
        saisie = date.fromisoformat(rapport["date_saisie"][:10])
        return (saisie - timedelta(days=(saisie.weekday() - JOURS.index(seance["jour"])) % 7)).isoformat()

    def emploi_du_temps(self) -> None:
        types = {r["id"]: {"COUR": "COURS"}.get(r["valeur"].upper(), r["valeur"].upper()) for r in self.lire("type_seance")}
        hebdomadaires = self.lire("seance")
        for s in hebdomadaires:
            for jour in sorted(self._dates(s)):
                id_ = self.cx.execute("""INSERT INTO seance(date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
                                         VALUES (?, ?, ?, ?, ?, ?, ?)""",
                                      (jour, s["heure_debut"] + ":00", s["heure_fin"] + ":00", types[s["type_id"]],
                                       self.personnes["enseignant", s["enseignant_id"]], s["salle_id"], s["matiere_id"])).lastrowid
                self.cx.execute("INSERT INTO seanceliste VALUES (?, ?)", (id_, s["liste_id"]))
                self.seances[s["id"], jour] = id_
        if hebdomadaires:
            self.dire(f"À VÉRIFIER {len(hebdomadaires)} séance(s) hebdomadaire(s) -> {len(self.seances)} séance(s) datée(s), "
                      f"{self.semaines} semaine(s) à partir du {self.du:%d/%m/%Y} (options --du et --semaines).")

    def presences(self) -> None:
        for r in self.lire("seance_jour"):
            etat = "ENSEIGNANT_ABSENT" if r["etat"] == "enseignant_absent" else "TERMINEE" if r["enseignant_arrive_le"] else "PLANIFIEE"
            self.cx.execute("UPDATE seance SET heurearriveeenseignant = ?, etat = ? WHERE idseance = ?",
                            ((r["enseignant_arrive_le"] or "")[11:] or None, etat, self.seances[r["seance_id"], r["date_seance"]]))
        ajouter = """INSERT OR IGNORE INTO presence(heureentree, heuresortie, dureeeffective, statut, idetudiant, idseance)
                     VALUES (?, ?, ?, ?, ?, ?)"""
        for r in self.lire("pointage"):
            self.cx.execute(ajouter, (r["entree"], r["sortie"], duree(r["entree"], r["sortie"]) if r["entree"] and r["sortie"] else None, STATUTS[r["statut"]], self.personnes["etudiant", r["etudiant_id"]],
                                      self.seances[r["seance_id"], r["date_seance"]]))
        rapports, hebdomadaires = {r["id"]: r for r in self.lire("rapport")}, {s["id"]: s for s in self.lire("seance")}
        ignorees = 0
        for p in self.lire("presence"):
            r = rapports[p["rapport_id"]]
            if r["seance_id"] is None:
                ignorees += 1
                continue
            id_ = self.seances[r["seance_id"], self._date_rapport(r, hebdomadaires[r["seance_id"]])]
            self.cx.execute("UPDATE seance SET etat = 'TERMINEE' WHERE idseance = ? AND etat = 'PLANIFIEE'", (id_,))
            ignorees += not self.cx.execute(ajouter, (None, None, None, STATUTS[p["statut"]], self.personnes["etudiant", p["etudiant_id"]], id_)).rowcount
        self.perdus("rapport (code, nom, statut)", len(rapports), "le nouveau schéma ne garde que la séance et ses présences")
        self.perdus("presence", ignorees, "rapport sans séance, ou étudiant déjà compté pour cette séance")

    def journaux(self) -> None:
        roles = {"administrateur": "administrateur", "responsable": "responsable", "enseignant": "enseignant"}
        ignorees = 0
        for r in self.lire("historique_action"):
            auteur = self.personnes.get((roles.get(r["role"], ""), r["acteur_id"]))
            if auteur is None:
                ignorees += 1
                continue
            self.cx.execute("INSERT INTO historiqueaction(dateheure, action, detail, idutilisateur) VALUES (?, ?, ?, ?)",
                            (r["horodatage"], f"{r['action']} : {r['objet']}", r["detail"], auteur))
        self.perdus("historique_action", ignorees, "auteur supprimé")

        salles = {r["id"] for r in self.lire("salle")}
        points = {r["id"] for r in self.lire("point_controle")}
        badges = {(r["uid"], r["idpersonne"]): r["idbadge"] for r in self.cx.execute("SELECT uid, idpersonne, idbadge FROM badge")}
        ignorees = 0
        for r in self.lire("journal_acces"):
            motif = MOTIFS.get(r["motif"]) if r["decision"] == "refuse" else None
            if (r["sens"] != "entree" or r["salle_id"] not in salles or r["point_controle_id"] not in points
                    or (r["decision"] == "refuse" and motif is None)):
                ignorees += 1
                continue
            self.cx.execute("INSERT INTO tentativeacces(uid, dateheure, decision, motif, idbadge, idsalle, idpoint) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (r["uid"], r["horodatage"], r["decision"].upper(), motif,
                             badges.get((r["uid"], self.personnes.get((r["type_personne"], r["personne_id"])))),     # UID réattribué : pas au nouveau porteur
                             r["salle_id"], r["point_controle_id"]))
        self.perdus("journal_acces", ignorees, "sorties, ou salle / point supprimé : non représentables")

        ignorees = 0
        for r in self.lire("historique_correction"):
            seance = self.seances.get((r["seance_id"], r["date_seance"]))
            presence = self.cx.execute("SELECT idpresence FROM presence WHERE idseance = ? AND idetudiant = ?",
                                       (seance, self.personnes.get(("etudiant", r["etudiant_id"])))).fetchone()
            auteur = self.personnes.get(("enseignant", r["enseignant_id"]))
            if presence is None or auteur is None or not {r["ancien_statut"], r["nouveau_statut"]} <= STATUTS.keys():
                ignorees += 1
                continue
            self.cx.execute("INSERT INTO correction(dateheure, ancienstatut, nouveaustatut, motif, idpresence, idenseignant) VALUES (?, ?, ?, ?, ?, ?)",
                            (r["horodatage"], STATUTS[r["ancien_statut"]], STATUTS[r["nouveau_statut"]], r["motif"], presence[0], auteur))
        self.perdus("historique_correction", ignorees, "présence ou enseignant introuvable")

        responsable = min((v for (t, _), v in self.personnes.items() if t == "responsable"), default=None)
        pv, notifications = self.lire("pv_absence"), self.lire("notification")
        if responsable is None:
            self.perdus("pv_absence", len(pv), "aucun responsable")
            self.perdus("notification", len(notifications), "aucun responsable")
            return
        for r in pv:
            self.cx.execute("INSERT INTO procesverbal(datecreation, description, type, idseance, idresponsable) VALUES (?, ?, 'ABSENCE_COLLECTIVE', ?, ?)",
                            (r["horodatage"], f"{r['seance']} — {r['enseignant']}, {r['groupe']}, salle {r['salle']} : enseignant arrivé à "
                             f"{r['enseignant_arrive_le'][11:16]}, {r['effectif']} étudiant(s) attendu(s), aucun présent.",
                             self.seances[r["seance_id"], r["date_seance"]], responsable))
        types = {"enseignant_absent": "ENSEIGNANT_ABSENT", "pv_absence_collective": "ABSENCE_COLLECTIVE"}
        perdues = 0
        for r in notifications:
            seance = self.seances.get((r["seance_id"], r["date_seance"]))
            if seance is None:
                perdues += 1
                continue
            self.cx.execute("INSERT INTO notification(contenu, dateenvoi, type, statut, idseance, idresponsable) VALUES (?, ?, ?, ?, ?, ?)",
                            (r["message"], r["horodatage"], types[r["type"]], "TRAITEE" if r["lue"] else "NON_TRAITEE", seance, responsable))
        self.perdus("notification", perdues, "séance supprimée")

    def tables_inconnues(self) -> None:
        connues = {"niveau", "specialite", "matiere", "salle", "type_seance", "responsable", "enseignant", "etudiant", "liste", "liste_etudiant",
                   "seance", "rapport", "presence", "salle_type", "etudiant_compte", "etudiant_archive", "enseignant_archive", "administrateur",
                   "agent", "point_controle", "badge", "journal_acces", "historique_correction", "historique_action", "seance_jour", "pointage",
                   "notification", "pv_absence"}
        for table in sorted(t for t in self.tables - connues if not t.startswith("sqlite_")):
            self.perdus(table, len(self.lire(table)), "table inconnue du nouveau schéma")

    def lancer(self) -> list[str]:
        with self.cx:
            for etape in (self.referentiels, self.comptes, self.groupes, self.agents_points_badges, self.emploi_du_temps, self.presences,
                          self.journaux, self.tables_inconnues):
                etape()
        self.verifier()
        return self.compte_rendu

    def verifier(self) -> None:
        def nombre(sql):
            return self.cx.execute(sql).fetchone()[0]
        erreurs = [f"{ancienne} : {len(self.lire(ancienne))} -> {nombre(f'SELECT COUNT(*) FROM {nouvelle}')}"
                   for ancienne, nouvelle in (("niveau", "niveau"), ("specialite", "specialite"), ("matiere", "matiere"), ("salle", "salle"),
                                              ("administrateur", "administrateur"), ("responsable", "responsabledepartement"), ("enseignant", "enseignant"),
                                              ("etudiant", "etudiant"), ("agent", "agentservice"), ("point_controle", "pointcontrole"))
                   if len(self.lire(ancienne)) != nombre(f"SELECT COUNT(*) FROM {nouvelle}")]
        if self.cx.execute("PRAGMA foreign_key_check").fetchall() or nombre("PRAGMA integrity_check") != "ok":
            erreurs.append("base incohérente")
        if erreurs:
            raise RuntimeError("Conversion annulée, la base d'origine n'a pas été touchée : " + " ; ".join(erreurs))

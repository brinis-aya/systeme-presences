"""Groupes (listes d'étudiants) : création, modification, suppression protégée, membres, import par matricule."""
from __future__ import annotations

from commun.metier import Apercu, ErreurMetier, obligatoire
from commun.models.compte import CompteResponsable
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.texte import entier


class GroupesService:
    def __init__(self, repo: PedagogieRepository | None = None):
        self._repo = repo or PedagogieRepository()

    def lister(self, filtres: dict) -> list[dict]:
        return [dict(r) for r in self._repo.lister_groupes(
            filtres.get("texte", ""), entier(filtres.get("niveau")), entier(filtres.get("specialite")))]

    def _valeurs(self, valeurs: dict, sauf_id: int | None) -> tuple[str, int, int]:
        obligatoire(valeurs, ("nom", "Nom"), ("niveau_id", "Niveau"), ("specialite_id", "Spécialité"))
        nom = str(valeurs["nom"]).strip()
        niveau, specialite = entier(valeurs["niveau_id"]), entier(valeurs["specialite_id"])
        if niveau is None or specialite is None:
            raise ErreurMetier("Niveau ou spécialité invalide.")
        if self._repo.nom_groupe_pris(nom, sauf_id):
            raise ErreurMetier(f"Le groupe « {nom} » existe déjà.")
        return nom, niveau, specialite

    def creer(self, acteur: CompteResponsable, valeurs: dict) -> str:
        nom, niveau, specialite = self._valeurs(valeurs, None)
        self._repo.creer_groupe(acteur, nom, niveau, specialite)
        return f"Groupe « {nom} » créé."

    def modifier(self, acteur: CompteResponsable, ligne: dict, valeurs: dict) -> str:
        id_ = int(ligne["id"])
        if self._repo.groupe(id_) is None:
            raise ErreurMetier("Groupe introuvable.")
        nom, niveau, specialite = self._valeurs(valeurs, id_)
        self._repo.modifier_groupe(acteur, id_, nom, niveau, specialite)
        return f"Groupe « {nom} » mis à jour."

    def supprimer(self, acteur: CompteResponsable, ligne: dict) -> str:
        id_, nom = int(ligne["id"]), ligne["nom"]
        seances, rapports = self._repo.utilisations_groupe(id_)
        if seances:
            raise ErreurMetier(f"Suppression impossible : ce groupe est utilisé dans {seances} séance(s) d'emploi du temps.")
        if rapports:
            raise ErreurMetier(f"Suppression impossible : ce groupe a {rapports} rapport(s) de présence enregistré(s).")
        self._repo.supprimer_groupe(acteur, id_, nom)
        return f"Groupe « {nom} » supprimé."

    # ---------- membres ----------------------------------------------------------------------------
    def membres(self, liste_id: int) -> list[dict]:
        return [dict(r) for r in self._repo.membres(liste_id)]

    def choix_hors_groupe(self, liste_id: int) -> list[tuple[str, str]]:
        return [(str(r["id"]), f"{r['matricule']} — {r['prenom']} {r['nom']}") for r in self._repo.hors_groupe(liste_id)]

    def ajouter_membre(self, acteur: CompteResponsable, liste_id: int, etudiant_brut: object) -> str:
        groupe = self._repo.groupe(liste_id)
        etudiant_id = entier(etudiant_brut)
        etudiant = self._repo.etudiant(etudiant_id) if etudiant_id else None
        if groupe is None:
            raise ErreurMetier("Groupe introuvable.")
        if etudiant is None:
            raise ErreurMetier("Étudiant introuvable (il est peut-être archivé).")
        if self._repo.est_membre(liste_id, etudiant_id):
            raise ErreurMetier(f"{etudiant['prenom']} {etudiant['nom']} est déjà inscrit(e) dans ce groupe.")
        self._repo.ajouter_membres(acteur, liste_id, [etudiant_id], f"{etudiant['matricule']} -> {groupe['nom']}")
        return f"{etudiant['prenom']} {etudiant['nom']} ajouté(e) au groupe {groupe['nom']}."

    def hors_groupe(self, liste_id: int) -> list[dict]:
        return [dict(r) for r in self._repo.hors_groupe(liste_id)]

    def ajouter_membres(self, acteur: CompteResponsable, liste_id: int, etudiant_ids: list[int]) -> str:
        """Ajoute en une fois les étudiants sélectionnés qui ne sont pas déjà dans la liste."""
        groupe = self._repo.groupe(liste_id)
        if groupe is None:
            raise ErreurMetier("Groupe introuvable.")
        possibles = {r["id"] for r in self._repo.hors_groupe(liste_id)}
        ids = [i for i in etudiant_ids if i in possibles]
        if not ids:
            raise ErreurMetier("Sélectionnez au moins un étudiant à ajouter.")
        self._repo.ajouter_membres(acteur, liste_id, ids, f"{len(ids)} étudiant(s) ajouté(s) dans {groupe['nom']}")
        return f"{len(ids)} étudiant(s) ajouté(s) au groupe {groupe['nom']}."

    def retirer_membres(self, acteur: CompteResponsable, liste_id: int, etudiant_ids: list[int]) -> str:
        choisis = [m for m in self.membres(liste_id) if m["id"] in set(etudiant_ids)]
        if not choisis:
            raise ErreurMetier("Sélectionnez au moins un étudiant à retirer.")
        for membre in choisis:
            self.retirer_membre(acteur, liste_id, membre)
        return f"{len(choisis)} étudiant(s) retiré(s) de la liste."

    def retirer_membre(self, acteur: CompteResponsable, liste_id: int, ligne: dict) -> str:
        groupe = self._repo.groupe(liste_id)
        if groupe is None:
            raise ErreurMetier("Groupe introuvable.")
        self._repo.retirer_membre(acteur, liste_id, int(ligne["id"]), f"{ligne['matricule']} retiré de {groupe['nom']}")
        return f"Étudiant retiré du groupe {groupe['nom']}."

    def analyser_import(self, liste_id: int, lignes: list[dict]) -> Apercu:
        apercu = Apercu()
        par_matricule = self._repo.etudiants_par_matricule()
        deja = {r["id"] for r in self._repo.membres(liste_id)}
        for numero, brut in enumerate(lignes, start=2):
            matricule = str(brut.get("matricule") or "").strip()
            if not matricule:
                apercu.erreurs.append(f"Ligne {numero} : matricule vide.")
                continue
            etudiant_id = par_matricule.get(matricule)
            if etudiant_id is None:
                apercu.erreurs.append(f"Ligne {numero} : matricule « {matricule} » introuvable.")
            elif etudiant_id in deja:
                apercu.ignorees.append(matricule)
            else:
                deja.add(etudiant_id)
                apercu.valides.append({"id": etudiant_id, "matricule": matricule})
        return apercu

    def importer(self, acteur: CompteResponsable, liste_id: int, apercu: Apercu) -> str:
        groupe = self._repo.groupe(liste_id)
        if groupe is None:
            raise ErreurMetier("Groupe introuvable.")
        ids = [v["id"] for v in apercu.valides]
        if ids:
            self._repo.ajouter_membres(acteur, liste_id, ids, f"{len(ids)} étudiant(s) importé(s) dans {groupe['nom']}")
        return f"{len(ids)} étudiant(s) ajouté(s) au groupe {groupe['nom']}."

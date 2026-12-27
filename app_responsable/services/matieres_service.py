"""Matières (modules académiques) : CRUD, suppression protégée si utilisée, import avec détection des doublons."""
from __future__ import annotations

from commun.metier import Apercu, ErreurMetier, obligatoire
from commun.models.compte import CompteResponsable
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.texte import cle_comparaison


class MatieresService:
    def __init__(self, repo: PedagogieRepository | None = None):
        self._repo = repo or PedagogieRepository()

    def lister(self, filtres: dict) -> list[dict]:
        return [dict(r) for r in self._repo.lister_matieres(filtres.get("texte", ""))]

    def creer(self, acteur: CompteResponsable, valeurs: dict) -> str:
        obligatoire(valeurs, ("nom", "Nom de la matière"))
        nom = str(valeurs["nom"]).strip()
        if self._repo.nom_matiere_pris(nom):
            raise ErreurMetier(f"La matière « {nom} » existe déjà.")
        self._repo.creer_matieres(acteur, [nom])
        return f"Matière « {nom} » ajoutée."

    def modifier(self, acteur: CompteResponsable, ligne: dict, valeurs: dict) -> str:
        id_ = int(ligne["id"])
        if self._repo.matiere(id_) is None:
            raise ErreurMetier("Matière introuvable.")
        obligatoire(valeurs, ("nom", "Nom de la matière"))
        nom = str(valeurs["nom"]).strip()
        if self._repo.nom_matiere_pris(nom, id_):
            raise ErreurMetier(f"La matière « {nom} » existe déjà.")
        self._repo.modifier_matiere(acteur, id_, nom)
        return f"Matière « {nom} » mise à jour."

    def supprimer(self, acteur: CompteResponsable, ligne: dict) -> str:
        id_, nom = int(ligne["id"]), ligne["nom"]
        seances, rapports = self._repo.utilisations_matiere(id_)
        if seances:
            raise ErreurMetier(f"Suppression impossible : « {nom} » est utilisée dans {seances} séance(s).")
        if rapports:
            raise ErreurMetier(f"Suppression impossible : « {nom} » apparaît dans {rapports} rapport(s) de présence.")
        self._repo.supprimer_matiere(acteur, id_, nom)
        return f"Matière « {nom} » supprimée."

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        apercu = Apercu()
        connues = {cle_comparaison(r["nom"]) for r in self._repo.choix("matiere")}
        for numero, brut in enumerate(lignes, start=2):
            nom = str(brut.get("nom") or brut.get("matiere") or "").strip()
            if not nom:
                apercu.erreurs.append(f"Ligne {numero} : nom de matière vide.")
                continue
            cle = cle_comparaison(nom)
            if cle in connues:
                apercu.ignorees.append(nom)
            else:
                connues.add(cle)
                apercu.valides.append({"nom": nom})
        return apercu

    def importer(self, acteur: CompteResponsable, apercu: Apercu) -> str:
        noms = [v["nom"] for v in apercu.valides]
        if noms:
            self._repo.creer_matieres(acteur, noms, action="import")
        return f"{len(noms)} matière(s) importée(s)."

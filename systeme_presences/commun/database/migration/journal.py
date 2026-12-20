"""Journal de migration : tout ce qui est modifié, ignoré ou anormal y est consigné."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Journal:
    importes: dict[str, int] = field(default_factory=dict)       # table -> lignes insérées
    source: dict[str, int] = field(default_factory=dict)         # classe OrientDB -> enregistrements
    normalisations: list[dict] = field(default_factory=list)     # corrections de format
    ignores: list[dict] = field(default_factory=list)            # champs non repris (conservés dans l'export)
    anomalies: list[dict] = field(default_factory=list)          # ERREUR | AVERTISSEMENT | INFO

    def normaliser(self, table, id_, champ, avant, apres, raison):
        self.normalisations.append(dict(table=table, id=id_, champ=champ, avant=avant, apres=apres, raison=raison))

    def ignorer(self, classe, rid, champ, valeur, raison):
        self.ignores.append(dict(classe=classe, rid=rid, champ=champ, valeur=valeur, raison=raison))

    def anomalie(self, gravite, objet, message):
        self.anomalies.append(dict(gravite=gravite, objet=objet, message=message))

    def erreurs(self):
        return [a for a in self.anomalies if a["gravite"] == "ERREUR"]

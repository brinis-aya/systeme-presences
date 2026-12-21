"""Tests de l'import avec de petits exports FICTIFS (les vraies données ne servent qu'à la migration)."""
import copy
import json

import pytest

from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.database.migration.importer import SCHEMA_V1, importer
from commun.database.migration.verification import chevauche, chevauche_ancienne_regle, verifier
from commun.utils.securite import verifier_mot_de_passe

BASE = {
    "Type": [{"@rid": "#9:0", "valeur": "TP"}, {"@rid": "#9:1", "valeur": "COUR"}],
    "Niveau": [{"@rid": "#1:0", "idNiveau": 1, "nomNiveau": "M1"}],
    "Specialite": [{"@rid": "#2:0", "idSpecialite": 7, "nomSpecialite": "isi"}],
    "Matiere": [{"@rid": "#3:0", "idMatiere": 1, "nomMatiere": "Algo"}],
    "Salle": [{"@rid": "#4:0", "idSalle": 1, "nomSalle": "S1"}],
    "Responsable": [{"@rid": "#5:0", "username": "admin", "password": "admin"}],
    "ProfilEnseignant": [{"@rid": "#6:0", "idEnseignant": 4, "nom": "A", "prenom": "B", "email": "A@X.dz", "username": "A_4",
                          "password": "a" * 64}],
    "Etudiant": [{"@rid": "#7:0", "idEtudiant": 100, "matricule": "0001", "nom": "N", "prenom": "P", "niveau": "#1:0", "specialite": "#2:0"},
                 {"@rid": "#7:1", "idEtudiant": 101, "matricule": "0002", "nom": "M", "prenom": "Q", "niveau": "#1:0", "specialite": "#2:0"}],
    "Liste": [{"@rid": "#8:0", "idListe": 1, "nomListe": "G1", "niveau": "#1:0", "specialite": "#2:0", "etudiants": ["#7:0", "#7:1"]}],
    "Seance": [
        {"@rid": "#10:0", "idSeance": 1, "jour": "dimanche", "heureDebut": "8:00", "heureFin": "9:30", "enseignant": "#6:0",
         "matiere": "#3:0", "salle": "#4:0", "tSeance": "#9:1", "liste": "#8:0"},
        {"@rid": "#10:1", "idSeance": 2, "jour": "Dimanche", "heureDebut": "09:30", "heureFin": "11:00", "enseignant": "#6:0",
         "matiere": "#3:0", "salle": "#4:0", "tSeance": "#9:0", "liste": "#8:0"},
    ],
}


@pytest.fixture
def cadre(tmp_path):
    def lancer(modifs=None, *, base=None):
        classes = copy.deepcopy(BASE)
        if modifs:
            modifs(classes)
        export = tmp_path / "export.json"
        export.write_text(json.dumps({"meta": {}, "classes": classes}), encoding="utf-8")
        db = base or creer_base(tmp_path / "t.db", force=True, schema=SCHEMA_V1)
        journal = importer(export, db)
        return export, db, journal
    return lancer


def lignes(db, sql):
    cx = connecter(db)
    try:
        return cx.execute(sql).fetchall()
    finally:
        cx.close()


def test_import_complet_et_normalisations(cadre):
    export, db, j = cadre()
    assert not j.erreurs()
    s = lignes(db, "SELECT id,jour,heure_debut,heure_fin FROM seance ORDER BY id")
    assert [tuple(x) for x in s] == [(1, "Dimanche", "08:00", "09:30"), (2, "Dimanche", "09:30", "11:00")]
    assert {(n["champ"], n["avant"], n["apres"]) for n in j.normalisations if n["table"] == "seance"} >= {
        ("jour", "dimanche", "Dimanche"), ("heure_debut", "8:00", "08:00"), ("heure_fin", "9:30", "09:30")}
    assert verifier(export, db, journal=j)["ok"]


def test_identifiants_et_relations_conserves(cadre):
    _, db, _ = cadre()
    assert lignes(db, "SELECT id FROM enseignant")[0][0] == 4
    assert lignes(db, "SELECT id FROM specialite")[0][0] == 7
    assert [x[0] for x in lignes(db, "SELECT etudiant_id FROM liste_etudiant ORDER BY 1")] == [100, 101]
    assert lignes(db, "SELECT matricule FROM etudiant WHERE id=100")[0][0] == "0001"


def test_comptes_et_mots_de_passe(cadre):
    _, db, _ = cadre()
    resp = lignes(db, "SELECT mot_de_passe FROM responsable")[0][0]
    assert resp.startswith("pbkdf2_sha256$") and verifier_mot_de_passe("admin", resp)
    ens = lignes(db, "SELECT email,username,mot_de_passe FROM enseignant")[0]
    assert (ens[0], ens[1]) == ("a@x.dz", "a_4") and ens[2] == "legacy_sha256$" + "a" * 64


def test_champ_inconnu_signale_pas_perdu_en_silence(cadre):
    def m(c): c["Etudiant"][0]["speacialite"] = "ISI"
    _, _, j = cadre(m)
    assert any(i["champ"] == "speacialite" and i["valeur"] == "ISI" for i in j.ignores)


def test_lien_casse_signale_et_import_continue(cadre):
    def m(c): c["Liste"][0]["etudiants"].append("#7:99")
    export, db, j = cadre(m)
    assert any("#7:99" in a["message"] and a["gravite"] == "ERREUR" for a in j.anomalies)
    assert lignes(db, "SELECT COUNT(*) FROM liste_etudiant")[0][0] == 2
    assert not verifier(export, db, journal=j)["ok"]     # le résultat global n'est pas « succès »


def test_seance_invalide_signalee_pas_supprimee_en_silence(cadre):
    def m(c):
        c["Seance"][0]["jour"] = "Vendredi"
        c["Seance"][1]["heureFin"] = "09:00"        # fin avant début
    _, db, j = cadre(m)
    assert len([a for a in j.anomalies if a["objet"].startswith("seance")]) == 2
    assert lignes(db, "SELECT COUNT(*) FROM seance")[0][0] == 0


def test_etudiant_sans_niveau_signale(cadre):
    def m(c): c["Etudiant"][0]["niveau"] = "#1:9"
    _, _, j = cadre(m)
    assert any(a["objet"] == "etudiant #7:0" for a in j.erreurs())


def test_doublon_signale_pas_ecrase(cadre):
    def m(c): c["Etudiant"][1]["matricule"] = "0001"
    _, db, j = cadre(m)
    assert any("UNIQUE" in a["message"] for a in j.erreurs())
    assert lignes(db, "SELECT COUNT(*) FROM etudiant")[0][0] == 1


def test_classe_inconnue_signalee(cadre):
    def m(c): c["Rapport"] = [{"@rid": "#20:0", "idRapport": "R"}]
    _, _, j = cadre(m)
    assert any("Rapport" in a["objet"] for a in j.erreurs())


def test_refuse_base_non_vide_et_force_recree(cadre, tmp_path):
    export, db, _ = cadre()
    with pytest.raises(RuntimeError):
        importer(export, db)
    j = importer(export, db, force=True)
    assert not j.erreurs() and lignes(db, "SELECT COUNT(*) FROM etudiant")[0][0] == 2


def test_import_atomique_en_cas_d_exception(tmp_path, monkeypatch):
    from commun.database.migration import importer as mod
    db = creer_base(tmp_path / "a.db", schema=SCHEMA_V1)
    export = tmp_path / "e.json"
    export.write_text(json.dumps({"meta": {}, "classes": copy.deepcopy(BASE)}), encoding="utf-8")
    monkeypatch.setattr(mod.Importeur, "seances", lambda self: (_ for _ in ()).throw(RuntimeError("panne")))
    with pytest.raises(RuntimeError):
        importer(export, db)
    assert lignes(db, "SELECT COUNT(*) FROM niveau")[0][0] == 0      # rien n'a été écrit


def test_regle_conflit_salle():
    a = dict(heure_debut="08:00", heure_fin="09:30")
    suivante = dict(heure_debut="09:30", heure_fin="11:00")
    chevauchante = dict(heure_debut="09:00", heure_fin="10:00")
    assert not chevauche(a, suivante) and chevauche_ancienne_regle(a, suivante)   # faux positif Java corrigé
    assert chevauche(a, chevauchante) and chevauche(chevauchante, a)
    assert chevauche(a, dict(heure_debut="08:00", heure_fin="09:30"))             # identiques
    assert chevauche(dict(heure_debut="08:00", heure_fin="12:00"), dict(heure_debut="09:00", heure_fin="10:00"))  # inclusion


def test_conflit_reel_detecte_sur_donnees_importees(cadre):
    def m(c): c["Seance"][1].update(heureDebut="09:00")   # chevauche la séance 1 dans la même salle
    export, db, j = cadre(m)
    res = verifier(export, db, journal=j)
    assert res["conflits"]["salle_reels"] and not res["ok"]


def test_verification_ne_plante_pas_sur_liens_casses(cadre):
    def m(c):
        c["Etudiant"][0]["niveau"] = "#1:9"
        c["Seance"][0]["salle"] = "#4:9"
    export, db, j = cadre(m)
    res = verifier(export, db, journal=j)
    assert not res["ok"] and any("lien cassé" in str(d["attendu"]) for d in res["differences"])

"""Responsable : groupes et membres, matières, emploi du temps (conflits, imports), traçabilité."""
import pytest

from app_responsable.services.groupes_service import GroupesService
from app_responsable.services.matieres_service import MatieresService
from app_responsable.services.seances_service import SeancesService
from commun.metier import ErreurMetier
from tests.outils_responsable import ACTEUR, base, lire  # noqa: F401  (fixture)


def seance(**surcharges):
    valeurs = {"jour": "Mardi", "heure_debut": "10:00", "heure_fin": "11:30", "enseignant_id": "1", "matiere_id": "1",
               "salle_id": "1", "type_id": "3", "liste_id": "1"}
    return {**valeurs, **surcharges}


# ---------- groupes ----------------------------------------------------------------------------------
def test_creer_groupe_refuse_doublons_sans_tenir_compte_de_la_casse(base):
    s = GroupesService()
    assert s.creer(ACTEUR, {"nom": "L3_ISI", "niveau_id": "1", "specialite_id": "1"}) == "Groupe « L3_ISI » créé."
    with pytest.raises(ErreurMetier, match="existe déjà"):
        s.creer(ACTEUR, {"nom": "l3_isi", "niveau_id": "1", "specialite_id": "1"})
    with pytest.raises(ErreurMetier, match="obligatoire"):
        s.creer(ACTEUR, {"nom": " ", "niveau_id": "1", "specialite_id": "1"})


def test_supprimer_groupe_utilise_est_refuse_et_groupe_libre_supprime(base):
    s = GroupesService()
    with pytest.raises(ErreurMetier, match="utilisé dans 1 séance"):
        s.supprimer(ACTEUR, {"id": 1, "nom": "M1_ISI"})
    s.creer(ACTEUR, {"nom": "Vide", "niveau_id": "1", "specialite_id": "1"})
    ligne = next(g for g in s.lister({}) if g["nom"] == "Vide")
    assert s.supprimer(ACTEUR, ligne) == "Groupe « Vide » supprimé."
    assert all(g["nom"] != "Vide" for g in s.lister({}))


def test_membres_ajout_doublon_retrait_et_tracage(base):
    s = GroupesService()
    assert s.ajouter_membre(ACTEUR, 1, "12").endswith("ajouté(e) au groupe M1_ISI.")
    with pytest.raises(ErreurMetier, match="déjà inscrit"):
        s.ajouter_membre(ACTEUR, 1, "12")
    assert {m["matricule"] for m in s.membres(1)} == {"0011537211", "0008737525", "0009999999"}
    ligne = next(m for m in s.membres(1) if m["matricule"] == "0009999999")
    s.retirer_membre(ACTEUR, 1, ligne)
    assert {m["matricule"] for m in s.membres(1)} == {"0011537211", "0008737525"}
    actions = {a for a, in lire(base, "SELECT action FROM historique_action WHERE role = 'responsable'")}
    assert {"ajout membres", "retrait membre"} <= actions


def test_import_matricules_valides_inconnus_et_vides(base):
    s = GroupesService()
    s.creer(ACTEUR, {"nom": "L3_Reseaux", "niveau_id": "1", "specialite_id": "2"})
    gid = next(g["id"] for g in s.lister({}) if g["nom"] == "L3_Reseaux")
    apercu = s.analyser_import(gid, [{"matricule": "0011537211"}, {"matricule": "0009999999"},
                                     {"matricule": "999"}, {"matricule": ""}])
    assert [v["matricule"] for v in apercu.valides] == ["0011537211", "0009999999"]
    assert apercu.erreurs == ["Ligne 4 : matricule « 999 » introuvable.", "Ligne 5 : matricule vide."]
    assert s.importer(ACTEUR, gid, apercu) == "2 étudiant(s) ajouté(s) au groupe L3_Reseaux."
    assert len(s.membres(gid)) == 2


# ---------- matières ---------------------------------------------------------------------------------
def test_matieres_doublons_et_suppression_protegee(base):
    m = MatieresService()
    m.creer(ACTEUR, {"nom": "Réseaux"})
    with pytest.raises(ErreurMetier, match="existe déjà"):
        m.creer(ACTEUR, {"nom": "algo"})
    algo = next(x for x in m.lister({}) if x["nom"] == "Algo")
    with pytest.raises(ErreurMetier, match="utilisée dans 1 séance"):
        m.supprimer(ACTEUR, algo)
    reseaux = next(x for x in m.lister({}) if x["nom"] == "Réseaux")
    assert m.supprimer(ACTEUR, reseaux) == "Matière « Réseaux » supprimée."


def test_import_matieres_avec_doublons(base):
    m = MatieresService()
    apercu = m.analyser_import([{"nom": "Réseaux"}, {"nom": "ALGO"}, {"nom": "  "}])
    assert [v["nom"] for v in apercu.valides] == ["Réseaux"]
    assert apercu.ignorees == ["ALGO"]
    assert apercu.erreurs == ["Ligne 4 : nom de matière vide."]
    assert m.importer(ACTEUR, apercu) == "1 matière(s) importée(s)."


# ---------- emploi du temps --------------------------------------------------------------------------
def test_creer_seance_sans_conflit(base):
    s = SeancesService()
    assert s.creer(ACTEUR, seance()) == "Séance ajoutée à l'emploi du temps."
    assert len(s.lister({})) == 2


def test_conflits_salle_enseignant_et_groupe_dans_cet_ordre(base):
    s = SeancesService()
    with pytest.raises(ErreurMetier, match="Conflit de salle"):
        s.creer(ACTEUR, seance(jour="Lundi", heure_debut="08:30", heure_fin="09:00", enseignant_id="2"))
    with pytest.raises(ErreurMetier, match="Conflit d'enseignant"):
        s.creer(ACTEUR, seance(jour="Lundi", heure_debut="09:00", heure_fin="10:00", salle_id="2"))
    with pytest.raises(ErreurMetier, match="Conflit de groupe"):
        s.creer(ACTEUR, seance(jour="Lundi", heure_debut="09:00", heure_fin="10:00", salle_id="2", enseignant_id="2"))
    # un créneau qui se termine à l'heure où commence l'autre ne chevauche pas
    assert "ajoutée" in s.creer(ACTEUR, seance(jour="Lundi", heure_debut="09:30", heure_fin="10:00", salle_id="2", enseignant_id="2", liste_id="1"))


def test_creneau_et_jour_invalides(base):
    s = SeancesService()
    with pytest.raises(ErreurMetier, match="Créneau horaire invalide"):
        s.creer(ACTEUR, seance(heure_debut="10:00", heure_fin="09:00"))
    with pytest.raises(ErreurMetier, match="Jour invalide"):
        s.creer(ACTEUR, seance(jour="Vendredi"))


def test_modifier_sans_changer_ne_se_heurte_pas_a_soi_meme(base):
    s = SeancesService()
    ligne = {"id": 1}
    assert s.modifier(ACTEUR, ligne, seance(jour="Lundi", heure_debut="08:00", heure_fin="09:30", enseignant_id="1",
                                             matiere_id="1", salle_id="1", type_id="3", liste_id="1")) == "Séance modifiée avec succès."
    s.creer(ACTEUR, seance())                       # Mardi 10:00-11:30, salle 1
    with pytest.raises(ErreurMetier, match="Conflit de salle"):
        s.modifier(ACTEUR, ligne, seance(jour="Mardi", heure_debut="10:30", heure_fin="11:00"))


def test_import_seances_signale_chaque_ligne_refusee(base):
    s = SeancesService()
    lignes = [
        {"jour": "Mardi", "heure_debut": "8h00", "heure_fin": "9:30", "matiere": "Algo", "type": "cours",
         "enseignant": "a_1", "salle": "M2", "groupe": "M1_ISI"},
        {"jour": "Lundi", "heure_debut": "08:00", "heure_fin": "09:00", "matiere": "Algo", "type": "TD",
         "enseignant": "a_1", "salle": "M2", "groupe": "M1_ISI"},                 # conflit d'enseignant
        {"jour": "Mardi", "heure_debut": "10:00", "heure_fin": "09:00", "matiere": "Algo", "type": "TD",
         "enseignant": "a_1", "salle": "M2", "groupe": "M1_ISI"},                 # heures inversées
        {"jour": "Mardi", "heure_debut": "10:00", "heure_fin": "11:00", "matiere": "Inconnue", "type": "TD",
         "enseignant": "a_1", "salle": "M2", "groupe": "M1_ISI"},                 # matière inconnue
        {"jour": "Mardi", "heure_debut": "8h00", "heure_fin": "9:30", "matiere": "Algo", "type": "cours",
         "enseignant": "d_2", "salle": "M2", "groupe": "M1_ISI"},                 # conflit avec la ligne 2 du fichier
    ]
    apercu = s.analyser_import(lignes)
    assert len(apercu.valides) == 1
    assert [e.split(" : ")[0] for e in apercu.erreurs] == ["Ligne 3", "Ligne 4", "Ligne 5", "Ligne 6"]
    assert s.importer(ACTEUR, apercu) == "1 séance(s) importée(s)."
    assert len(s.lister({})) == 2

"""Enseignants, listes, emploi du temps et rapports du Responsable. Base de test fictive, aucune vraie base."""
import flet as ft
import pytest

from app_responsable.navigation import SECTIONS
from app_responsable.services.enseignant_service import ErreurEnseignant, EnseignantService
from app_responsable.services.liste_service import ErreurListe, ListeService
from app_responsable.services.rapport_service import RapportService, taux_de_presence
from app_responsable.services.seance_service import ErreurSeance, SeanceService
from app_responsable.views.emplois_view import EcranEmplois
from app_responsable.views.enseignants_view import EcranEnseignants
from app_responsable.views.listes_view import EcranListes
from app_responsable.views.rapports_view import EcranRapports
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.utils.securite import hacher_mot_de_passe, verifier_mot_de_passe
from tests.outils_ui import FaussePage, texte_bandeau
from tests.test_coque import textes

JEU = """
    INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1');
    INSERT INTO specialite(id,nom) VALUES (1,'ISI'),(2,'Réseau');
    INSERT INTO matiere(id,nom) VALUES (1,'Algo'),(2,'Réseaux');
    INSERT INTO salle(id,nom) VALUES (1,'B2'),(2,'A1');
    INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
    INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
        (1,'Ben Ali','Samia','samia@x.dz','samia_1','{h1}'),
        (2,'Durand','Luc','luc@x.dz','luc_2','{h2}');
    INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES
        (10,'0011537211','Dupont','Alice',2,1),
        (11,'0008737525','Martin','Bob',1,2),
        (12,'7','Durand','Carl',2,1);
    INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1_ISI',2,1),(2,'L3_RES',1,2);
    INSERT INTO liste_etudiant VALUES (1,10),(1,12);
    INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
        VALUES (1,'Lundi','08:00','09:30',1,1,1,3,1);
    INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id)
        VALUES (1,'R1','Rapport 1','2026-01-05 08:00:00','SAISI_SEMAINE',NULL,1,1);
    INSERT INTO presence VALUES (1,10,'present'),(1,12,'absent');
"""


@pytest.fixture
def chemin(tmp_path):
    p = creer_base(tmp_path / "scol.db")
    cx = connecter(p)
    cx.executescript(JEU.format(h1=hacher_mot_de_passe("secret1", iterations=1000),
                                h2=hacher_mot_de_passe("secret2", iterations=1000)))
    cx.commit()
    cx.close()
    return p


def fab(chemin):
    return lambda: connecter(chemin)


def noms(elements, attribut):
    return [getattr(e, attribut) for e in elements]


# ----- enseignants --------------------------------------------------------------
def ens_service(chemin):
    return EnseignantService(fabrique_connexion=fab(chemin))


def test_enseignant_ajout_valide_mot_de_passe_hache(chemin):
    svc = ens_service(chemin)
    svc.ajouter(nom="Yahiaoui", prenom="Nadia", email="Nadia@X.dz", username="Nadia_3", mot_de_passe="motdepasse-test")
    cx = connecter(chemin)
    ligne = cx.execute("SELECT email, username, mot_de_passe FROM enseignant WHERE nom = 'Yahiaoui'").fetchone()
    cx.close()
    assert ligne[0] == "nadia@x.dz" and ligne[1] == "nadia_3"          # minuscules
    assert ligne[2].startswith("pbkdf2_sha256$") and "motdepasse-test" not in ligne[2]
    assert verifier_mot_de_passe("motdepasse-test", ligne[2])


@pytest.mark.parametrize("email", ["", "pas-un-mail", "a@b", "a b@x.dz"])
def test_enseignant_email_invalide_refuse(chemin, email):
    with pytest.raises(ErreurEnseignant, match="e-mail"):
        ens_service(chemin).ajouter(nom="X", prenom="Y", email=email, username="xy", mot_de_passe="secret9")


def test_enseignant_identifiant_et_mot_de_passe(chemin):
    svc = ens_service(chemin)
    with pytest.raises(ErreurEnseignant, match="identifiant ne doit"):
        svc.ajouter(nom="X", prenom="Y", email="x@x.dz", username="nom avec espace", mot_de_passe="secret9")
    with pytest.raises(ErreurEnseignant, match="au moins 6"):
        svc.ajouter(nom="X", prenom="Y", email="x@x.dz", username="xy", mot_de_passe="court")
    with pytest.raises(ErreurEnseignant, match="obligatoire"):
        svc.ajouter(nom="X", prenom="Y", email="x@x.dz", username="xy", mot_de_passe="  ")


def test_enseignant_doublons_email_et_identifiant_sans_casse(chemin):
    svc = ens_service(chemin)
    with pytest.raises(ErreurEnseignant, match="e-mail"):
        svc.ajouter(nom="X", prenom="Y", email="SAMIA@x.dz", username="autre", mot_de_passe="secret9")
    with pytest.raises(ErreurEnseignant, match="identifiant est déjà"):
        svc.ajouter(nom="X", prenom="Y", email="new@x.dz", username="SAMIA_1", mot_de_passe="secret9")


def test_enseignant_modifier_sans_mot_de_passe_le_garde(chemin):
    svc = ens_service(chemin)
    samia = next(e for e in svc.lister() if e.nom == "Ben Ali")
    avant = connecter(chemin).execute("SELECT mot_de_passe FROM enseignant WHERE id=1").fetchone()[0]
    svc.modifier(samia.id, nom="Ben Ali", prenom="Samia Rim", email="samia@x.dz", username="samia_1", mot_de_passe="")
    cx = connecter(chemin)
    apres = cx.execute("SELECT prenom, mot_de_passe FROM enseignant WHERE id=1").fetchone()
    cx.close()
    assert apres[0] == "Samia Rim" and apres[1] == avant


def test_enseignant_suppression_annonce_et_supprime_ses_seances(chemin):
    svc = ens_service(chemin)
    samia = next(e for e in svc.lister() if e.nom == "Ben Ali")
    assert "1 séance(s)" in svc.resume_suppression(samia)
    assert [s.matiere for s in svc.emploi_du_temps(samia)] == ["Algo"]
    svc.supprimer(samia)
    cx = connecter(chemin)
    assert cx.execute("SELECT COUNT(*) FROM seance").fetchone()[0] == 0
    cx.close()


# ----- listes ---------------------------------------------------------------------
def liste_service(chemin):
    return ListeService(fabrique_connexion=fab(chemin))


def test_liste_effectif_et_recherche(chemin):
    svc = liste_service(chemin)
    listes = {l.nom: l.effectif for l in svc.lister()}
    assert listes == {"L3_RES": 0, "M1_ISI": 2}
    assert noms(svc.lister("réseau"), "nom") == ["L3_RES"]


def test_liste_regles_nom_niveau_et_doublon(chemin):
    svc = liste_service(chemin)
    with pytest.raises(ErreurListe, match="obligatoire"):
        svc.ajouter(nom=" ", niveau_id=1, specialite_id=1)
    with pytest.raises(ErreurListe, match="Choisissez un niveau"):
        svc.ajouter(nom="Nouv", niveau_id=None, specialite_id=1)
    with pytest.raises(ErreurListe, match="existe déjà"):
        svc.ajouter(nom="m1_isi", niveau_id=2, specialite_id=1)
    svc.ajouter(nom="Nouv", niveau_id=1, specialite_id=2)
    assert "Nouv" in noms(svc.lister(), "nom")


def test_liste_membres_ajout_retrait(chemin):
    svc = liste_service(chemin)
    m1 = next(l for l in svc.lister() if l.nom == "M1_ISI")
    assert noms(svc.membres(m1), "prenom") == ["Alice", "Carl"]
    assert noms(svc.hors_liste(m1), "prenom") == ["Bob"]
    with pytest.raises(ErreurListe, match="déjà dans la liste"):
        svc.ajouter_membre(m1, 10)
    svc.ajouter_membre(m1, 11)
    assert noms(svc.membres(m1), "prenom") == ["Alice", "Carl", "Bob"]     # tri par nom : Dupont, Durand, Martin
    svc.retirer_membre(m1, 11)
    assert noms(svc.membres(m1), "prenom") == ["Alice", "Carl"]


def test_liste_utilisee_refuse_la_suppression(chemin):
    svc = liste_service(chemin)
    m1 = next(l for l in svc.lister() if l.nom == "M1_ISI")
    with pytest.raises(ErreurListe, match="utilisée par des séances"):
        svc.supprimer(m1)
    l3 = next(l for l in svc.lister() if l.nom == "L3_RES")
    svc.supprimer(l3)
    assert "L3_RES" not in noms(svc.lister(), "nom")


# ----- emploi du temps ----------------------------------------------------------
def seance_service(chemin):
    return SeanceService(fabrique_connexion=fab(chemin))


def planifier(svc, **kw):
    base = dict(jour="Mardi", heure_debut="10:00", heure_fin="11:30", enseignant_id=2, matiere_id=2,
                salle_id=2, type_id=2, liste_id=2)
    base.update(kw)
    svc.ajouter(**base)


def test_seance_valide_puis_visible(chemin):
    svc = seance_service(chemin)
    planifier(svc)
    assert any(s.jour == "Mardi" and s.matiere == "Réseaux" for s in svc.lister())


def test_seance_conflit_de_salle_refuse_avec_le_cours_en_cause(chemin):
    with pytest.raises(ErreurSeance, match="salle B2 est déjà occupée le Lundi de 08:00 à 09:30"):
        planifier(seance_service(chemin), jour="Lundi", heure_debut="08:30", heure_fin="09:00", salle_id=1,
                  enseignant_id=2)


def test_seance_conflit_d_enseignant_refuse(chemin):
    with pytest.raises(ErreurSeance, match="Ben Ali Samia|Samia Ben Ali|Samia"):
        planifier(seance_service(chemin), jour="Lundi", heure_debut="08:30", heure_fin="09:00", enseignant_id=1,
                  salle_id=2)


def test_seance_horaires_qui_se_suivent_sont_acceptes(chemin):
    planifier(seance_service(chemin), jour="Lundi", heure_debut="09:30", heure_fin="10:00", salle_id=1,
              enseignant_id=1)                                       # 09:30 = fin du cours existant


def test_seance_regles_horaires_et_references(chemin):
    svc = seance_service(chemin)
    with pytest.raises(ErreurSeance, match="après l'heure de début"):
        planifier(svc, heure_debut="11:00", heure_fin="10:00")
    with pytest.raises(ErreurSeance, match="format HH:MM"):
        planifier(svc, heure_debut="8h", heure_fin="10:00")
    with pytest.raises(ErreurSeance, match="Choisissez un jour"):
        planifier(svc, jour="Vendredi")
    with pytest.raises(ErreurSeance, match="n'existe pas"):
        planifier(svc, salle_id=99)


def test_seance_modifier_ne_se_bloque_pas_soi_meme(chemin):
    svc = seance_service(chemin)
    existante = svc.lister()[0]
    svc.modifier(existante.id, jour="Lundi", heure_debut="08:00", heure_fin="09:30", enseignant_id=1,
                 matiere_id=1, salle_id=1, type_id=3, liste_id=1)
    assert len(svc.lister()) == 1


def test_seance_options_pour_les_listes_deroulantes(chemin):
    opts = seance_service(chemin).options()
    assert ("Samia" in " ".join(t for _, t in opts["enseignants"]))
    assert {t for _, t in opts["types"]} == {"TP", "TD", "COUR"}


# ----- rapports -------------------------------------------------------------------
def rapport_service(chemin):
    return RapportService(fabrique_connexion=fab(chemin))


def test_taux_regles_d_arrondi_et_affichage():
    assert taux_de_presence(0, 0) == "—"
    assert taux_de_presence(1, 3) == "33 %"
    assert taux_de_presence(2, 3) == "67 %"
    assert taux_de_presence(1, 8) == "13 %"                 # 12,5 arrondi vers le haut
    assert taux_de_presence(0, 1) == "0 %"


def test_rapports_listes_compteurs_et_detail(chemin):
    svc = rapport_service(chemin)
    r = svc.rapports()[0]
    assert (r.presents, r.absents) == (1, 1) and svc.taux_rapport(r) == "50 %"
    assert [(p.prenom, p.statut) for p in svc.detail(r.id)] == [("Alice", "present"), ("Carl", "absent")]
    assert svc.rapports(matiere_id=2) == [] and len(svc.rapports(liste_id=1)) == 1


def test_statistiques_par_etudiant_filtrables(chemin):
    svc = rapport_service(chemin)
    stats = {s.prenom: (s.presents, s.total, s.taux) for s in svc.statistiques()}
    assert stats == {"Alice": (1, 1, "100 %"), "Carl": (0, 1, "0 %")}
    assert svc.statistiques(liste_id=2) == []


# ----- écrans ------------------------------------------------------------------------
def test_ecrans_s_affichent(chemin):
    page = FaussePage()
    assert "Samia" in " ".join(textes(EcranEnseignants(page, ens_service(chemin)).construire()))
    assert "M1_ISI" in textes(EcranListes(page, liste_service(chemin)).construire())
    assert any("Lundi" in t for t in textes(EcranEmplois(page, seance_service(chemin)).construire()))
    assert "Alice Dupont" in " ".join(textes(EcranRapports(page, rapport_service(chemin)).construire())) or \
        any("Dupont" in t for t in textes(EcranRapports(page, rapport_service(chemin)).construire()))


def test_ecran_listes_ouvre_les_membres(chemin):
    page = FaussePage()
    ecran = EcranListes(page, liste_service(chemin))
    ecran.construire()
    m1 = next(l for l in ecran._service.lister() if l.nom == "M1_ISI")
    ecran._ouvrir_membres(m1)
    assert page.dialogue is not None and "Membres — M1_ISI" in page.dialogue.title.value


def test_formulaire_enseignant_affiche_l_erreur(chemin):
    page = FaussePage()
    ecran = EcranEnseignants(page, ens_service(chemin))
    ecran.construire()
    ecran._ouvrir_formulaire(None)
    dialogue = page.dialogue
    champs = dialogue.content.controls
    champs[0].value, champs[1].value, champs[2].value, champs[3].value, champs[4].value = (
        "X", "Y", "pas-un-mail", "xy", "secret9")
    dialogue.actions[1].on_click(None)
    assert page.dialogue is dialogue and "e-mail" in texte_bandeau(champs[-1])


def test_navigation_toutes_les_sections_ont_leur_ecran():
    assert all(s.fabrique is not None for s in SECTIONS)
    assert ft.Icons.PERSON_REMOVE_OUTLINED and ft.Icons.VISIBILITY_OUTLINED

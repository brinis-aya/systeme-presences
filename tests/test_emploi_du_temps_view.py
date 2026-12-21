"""Emploi du temps Enseignant : grille (Tous), liste (un jour), filtre, état vide (sur une base de test)."""
import flet as ft
import pytest

from app_enseignant.views.emploi_du_temps_view import EmploiDuTempsView, JOURS
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from tests.outils_ui import FaussePage


def parcourir(ctrl, visite=None):
    visite = [] if visite is None else visite
    visite.append(ctrl)
    for nom in ("controls", "content"):
        enfant = getattr(ctrl, nom, None)
        for e in (enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []):
            parcourir(e, visite)
    return visite


def textes(ctrl):
    return [c.value for c in parcourir(ctrl) if isinstance(c, ft.Text)]


def par_cle(ctrl, cle):
    return next((c for c in parcourir(ctrl) if getattr(c, "key", None) is not None
                 and getattr(c.key, "value", c.key) == cle), None)


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'M1');
        INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO matiere VALUES (1,'Algo'),(2,'Reseaux');
        INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'TP'),(2,'TD'),(3,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
            (1,'A','B','a@x.dz','a_1','h'),(2,'C','D','c@x.dz','c_2','h');
        INSERT INTO liste VALUES (1,'M1_ISI',1,1);
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id) VALUES
            (1,'Lundi','08:00','09:30',1,1,1,3,1),
            (2,'Mardi','10:00','11:30',1,2,1,2,1),
            (3,'Mardi','13:00','14:30',1,1,1,1,1),
            (4,'Jeudi','08:00','09:30',2,1,1,3,1);
    """)
    cx.commit()
    cx.close()


def vue(id_enseignant=1):
    page = FaussePage()
    return page, EmploiDuTempsView(page, id_enseignant)


def nb_cartes(v):
    return sum(1 for t in textes(v.zone_seances) if t in ("Algo", "Reseaux"))


def test_affiche_toutes_les_seances_de_l_enseignant_connecte(base):
    page, v = vue(1)
    assert nb_cartes(v) == 3                                   # la séance de l'enseignant 2 n'apparaît pas
    contenu = textes(v.racine)
    assert "3 séance(s)" in contenu
    assert "Mon emploi du temps" not in contenu                # le titre est dans la barre supérieure


def test_filtre_par_jour(base):
    page, v = vue(1)
    avant = page.nb_updates
    v._changer_jour("Mardi")
    assert nb_cartes(v) == 2 and "2 séance(s)" in textes(v.racine)
    assert page.nb_updates > avant
    v._changer_jour("Lundi")
    assert nb_cartes(v) == 1
    v._changer_jour("Tous")
    assert nb_cartes(v) == 3


def test_jour_sans_seance_affiche_un_etat_vide(base):
    page, v = vue(1)
    v._changer_jour("Jeudi")
    assert nb_cartes(v) == 0
    assert "Aucune séance programmée" in textes(v.zone_seances)


def test_pastilles_de_filtre(base):
    page, v = vue(1)
    assert [c.key for c in v.filtres.controls] == [f"filtre-{j}" for j in JOURS]
    v._changer_jour("Lundi")
    actives = [c.key for c in v.filtres.controls if c.gradient is not None]
    assert actives == ["filtre-Lundi"]


def test_tous_affiche_la_grille_hebdomadaire(base):
    page, v = vue(1)
    assert par_cle(v.racine, "grille-emploi-du-temps") is not None
    contenu = textes(v.racine)
    for jour in JOURS[1:]:                                       # un en-tête par jour de la semaine
        assert jour in contenu
    assert "Horaire" in contenu and "Emploi du temps de la semaine" in contenu
    # les créneaux sont ceux des séances enregistrées : 08:00, 10:00 et 13:00
    for debut in ("08:00", "10:00", "13:00"):
        assert debut in contenu
    assert "11:20" not in contenu


def test_seances_placees_dans_la_bonne_case(base):
    page, v = vue(1)
    assert "Reseaux" in textes(par_cle(v.racine, "cellule-Mardi-10:00"))
    assert "Algo" in textes(par_cle(v.racine, "cellule-Lundi-08:00"))
    assert textes(par_cle(v.racine, "cellule-Lundi-10:00")) == []   # case vide
    assert textes(par_cle(v.racine, "cellule-Jeudi-08:00")) == []   # séance d'un autre enseignant : absente


def test_un_jour_selectionne_remplace_la_grille_par_la_liste(base):
    page, v = vue(1)
    v._changer_jour("Mardi")
    assert par_cle(v.racine, "grille-emploi-du-temps") is None
    assert "Mes séances" in textes(v.racine)
    v._changer_jour("Tous")
    assert par_cle(v.racine, "grille-emploi-du-temps") is not None


def test_largeur_des_colonnes_selon_l_ecran(base):
    page, v = vue(1)
    page.width = 1920
    assert 150 <= v._largeur_colonne_jour() <= 230
    page.width = 400
    assert v._largeur_colonne_jour() == 150                      # mobile : minimum, la grille défile
    page.width = None
    assert v._largeur_colonne_jour() == 170


def test_enseignant_sans_seance(base):
    page, v = vue(99)
    assert nb_cartes(v) == 0
    assert "Aucune séance programmée" in textes(v.zone_seances)
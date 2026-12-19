"""Serveur local : décisions d'accès (EF-01 à EF-08), présences (EF-09 à EF-15), échéances (EF-16, EF-17).
Scénarios repris des tests de recette du cahier (badges valides, désactivés, inconnus, hors créneau ; retard ; doublons...)."""
import sqlite3
from datetime import datetime

import pytest

from app_responsable.services.tableau_de_bord_service import jour_de
from commun.repositories.serveur_local_repository import ServeurLocalRepository
from serveur_local.services.serveur_local_service import REFUS_POINT, ServeurLocal
from tests.outils_admin import fabrique

LUNDI = "2027-01-04"          # la séance 1 du jeu : Lundi 08:00-09:30, enseignant 1, salle 1, groupe 1 (étudiants 10 et 11)


def a(heure: str, date: str = LUNDI) -> datetime:
    return datetime.fromisoformat(f"{date} {heure}")


@pytest.fixture
def srv(jeu):
    assert jour_de(a("08:00")) == "Lundi"
    jeu.executescript("""
        INSERT INTO point_controle(id, identifiant, salle_id, actif, cle_hash) VALUES (1, 'PC-M1', 1, 1, 'x'), (2, 'PC-OFF', 1, 0, 'x');
        INSERT INTO agent(id, nom, prenom) VALUES (1, 'Agent', 'Ali');
        INSERT INTO badge(uid, enseignant_id, associe_le) VALUES ('E1E1', 1, '2027-01-01');
        INSERT INTO badge(uid, etudiant_id, associe_le) VALUES ('A1A1', 10, '2027-01-01'), ('A2A2', 11, '2027-01-01');
        INSERT INTO badge(uid, agent_id, associe_le) VALUES ('AAAA', 1, '2027-01-01');
        INSERT INTO badge(uid, etudiant_id, actif, associe_le, desactive_le, motif_desactivation)
            VALUES ('DEAD', 10, 0, '2026-12-01', '2026-12-20', 'perdu');
    """)
    jeu.commit()
    return ServeurLocal(ServeurLocalRepository(fabrique(jeu)))


def journal(bd):
    return [tuple(r) for r in bd.execute("SELECT uid, sens, decision, motif FROM journal_acces ORDER BY id")]


def pointages(bd):
    return {r[0]: tuple(r)[1:] for r in bd.execute("SELECT etudiant_id, entree, sortie, statut FROM pointage ORDER BY etudiant_id")}


def test_cartes_invalides_desactivees_et_point_refuse(srv, jeu):
    d = srv.badger(1, "ff:ff", "entree", a("08:00"))
    assert (d.message, d.motif, d.porte_ouverte, d.led) == ("Accès refusé", "Carte invalide", False, "rouge")
    assert srv.badger(1, "dead", "entree", a("08:00")).motif == "Carte désactivée"
    d = srv.badger(1, "DEAD", "sortie", a("08:00"))
    assert d.porte_ouverte and d.led == "orange"                    # EO-01 : la porte s'ouvre toujours de l'intérieur
    assert srv.badger(2, "E1E1", "entree", a("08:00")).motif == REFUS_POINT
    assert srv.badger(99, "E1E1", "entree", a("08:00")).motif == REFUS_POINT
    assert journal(jeu) == [("FFFF", "entree", "refuse", "Carte invalide"), ("DEAD", "entree", "refuse", "Carte désactivée"),
                            ("DEAD", "sortie", "refuse", "Carte désactivée")]          # le point refusé n'écrit rien (ES-06)


def test_agent_entre_a_tout_moment(srv, jeu):
    d = srv.badger(1, "AAAA", "entree", a("03:00", "2027-01-08"))   # vendredi, en pleine nuit
    assert d.porte_ouverte and d.personne == "Ali Agent"
    assert journal(jeu) == [("AAAA", "entree", "autorise", "Agent de service")]


def test_enseignant_fenetre_d_acces(srv, jeu):
    assert srv.badger(1, "E1E1", "entree", a("07:44")).motif == "Cours non programmé"
    assert srv.badger(1, "E1E1", "entree", a("09:30")).motif == "Cours non programmé"
    assert srv.badger(1, "E1E1", "entree", a("08:00", "2027-01-05")).motif == "Cours non programmé"   # mardi
    assert srv.badger(1, "E1E1", "entree", a("07:45")).porte_ouverte
    srv.badger(1, "E1E1", "entree", a("07:50"))
    assert jeu.execute("SELECT enseignant_arrive_le FROM seance_jour").fetchone()[0] == f"{LUNDI} 07:45:00"   # premier badgeage retenu


def test_etudiant_statuts_et_doublon(srv, jeu):
    assert srv.badger(1, "A1A1", "entree", a("07:58")).motif == "Enseignant non arrivé"
    assert srv.badger(1, "A1A1", "entree", a("10:00")).motif == "Cours non programmé"
    srv.badger(1, "E1E1", "entree", a("07:59"))
    d = srv.badger(1, "A1A1", "entree", a("08:15"))
    assert (d.message, d.motif, d.statut) == ("Accès autorisé", "Présent", "present")
    assert srv.badger(1, "A2A2", "entree", a("08:16")).statut == "en_retard"
    d = srv.badger(1, "A1A1", "entree", a("08:40"))                   # EF-13 : second badgeage sans doublon
    assert d.porte_ouverte and d.motif == "Présence déjà enregistrée"
    assert pointages(jeu) == {10: (f"{LUNDI} 08:15:00", None, "present"), 11: (f"{LUNDI} 08:16:00", None, "en_retard")}


def test_sorties(srv, jeu):
    d = srv.badger(1, "A1A1", "sortie", a("09:00"))
    assert (d.motif, d.porte_ouverte, d.led) == ("Aucune entrée enregistrée", True, "orange")
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A1A1", "entree", a("08:05"))
    d = srv.badger(1, "A1A1", "sortie", a("09:30"))
    assert (d.message, d.motif) == ("Sortie enregistrée", "Durée de présence : 1 h 25 min")
    assert srv.badger(1, "A1A1", "sortie", a("09:31")).motif == "Sortie déjà enregistrée"
    assert pointages(jeu)[10] == (f"{LUNDI} 08:05:00", f"{LUNDI} 09:30:00", "present")
    assert srv.badger(1, "E1E1", "sortie", a("09:35")).message == "Sortie enregistrée"


def test_fin_de_seance_absents_et_sortie_non_badgee(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A1A1", "entree", a("08:05"))
    srv.traiter_echeances(a("09:29"))
    assert 11 not in pointages(jeu)
    srv.traiter_echeances(a("09:30"))
    assert pointages(jeu)[11] == (None, None, "absent")              # EF-12
    assert pointages(jeu)[10][2] == "present"
    srv.traiter_echeances(a("09:40"))
    assert pointages(jeu)[10][2] == "sortie_non_badgee"             # EF-15
    avant = jeu.execute("SELECT COUNT(*) FROM pointage").fetchone()[0], jeu.execute("SELECT COUNT(*) FROM notification").fetchone()[0]
    srv.traiter_echeances(a("09:45"))                                 # idempotent
    assert (jeu.execute("SELECT COUNT(*) FROM pointage").fetchone()[0], jeu.execute("SELECT COUNT(*) FROM notification").fetchone()[0]) == avant


def test_enseignant_absent_notifie_une_fois(srv, jeu):
    srv.traiter_echeances(a("08:29"))
    assert jeu.execute("SELECT COUNT(*) FROM notification").fetchone()[0] == 0
    srv.traiter_echeances(a("08:30"))
    srv.traiter_echeances(a("08:45"))
    notes = jeu.execute("SELECT type, message FROM notification").fetchall()
    assert len(notes) == 1 and notes[0][0] == "enseignant_absent" and "B A n'a pas badgé" in notes[0][1]
    assert jeu.execute("SELECT etat FROM seance_jour").fetchone()[0] == "enseignant_absent"
    srv.traiter_echeances(a("10:00"))
    assert pointages(jeu) == {}                                       # séance non tenue : pas d'absences


def test_pv_salle_vide_et_immuable(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.traiter_echeances(a("08:14"))
    assert jeu.execute("SELECT COUNT(*) FROM pv_absence").fetchone()[0] == 0
    srv.badger(1, "A1A1", "entree", a("08:20"))                       # arrivé après les 15 min : le PV est quand même dû
    pv = jeu.execute("SELECT seance, enseignant, groupe, salle, effectif FROM pv_absence").fetchall()
    assert [tuple(r) for r in pv] == [("Algo COUR, Lundi 08:00-09:30", "B A", "M1_ISI", "M1", 2)]
    assert jeu.execute("SELECT type FROM notification").fetchone()[0] == "pv_absence_collective"
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être"):
        jeu.execute("DELETE FROM pv_absence")


def test_pas_de_pv_si_un_etudiant_est_entre(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A2A2", "entree", a("08:10"))
    srv.traiter_echeances(a("09:00"))
    assert jeu.execute("SELECT COUNT(*) FROM pv_absence").fetchone()[0] == 0


def test_simulateur_ecran(srv, jeu):
    from serveur_local.simulateur import Simulateur
    from tests.outils_ui import FaussePage
    sim = Simulateur(FaussePage(), srv)
    sim.construire()
    sim.date.value, sim.heure.value = LUNDI, "07:55"
    sim.horloge_changee()
    assert [o.key for o in sim.point.options] == ["1", "2"] and "(désactivé)" in sim.point.options[1].text
    sim.point.value, sim.badge.value = "1", "E1E1"
    sim.presenter()
    assert (sim.ecran_l1.value, sim.porte.value) == ("Accès autorisé", "Porte déverrouillée")
    sim.badge.value = "A1A1"
    sim.avancer(25)                                                   # 08:20 : en retard
    sim.presenter()
    assert "En retard" in sim.ecran_l2.value
    sim.uid.value = "dead"
    sim.presenter()
    assert (sim.ecran_l1.value, sim.ecran_l2.value, sim.porte.value) == ("Accès refusé", "Carte désactivée", "Porte fermée")
    sim.avancer(60)                                                   # 09:20 puis fin de séance
    sim.avancer(15)
    assert pointages(jeu)[11][2] == "absent"
    sim.heure.value = "8h"
    sim.horloge_changee()
    assert sim.bandeau.visible

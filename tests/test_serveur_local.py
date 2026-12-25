"""Serveur local : décisions d'accès (EF-01 à EF-08), présences (EF-09 à EF-15), échéances (EF-16, EF-17).
Scénarios repris des tests de recette du cahier (badges valides, désactivés, inconnus, hors créneau ; retard ; doublons...)."""
import sqlite3
from datetime import datetime, timedelta

import pytest

from commun.repositories.serveur_local_repository import ServeurLocalRepository
from serveur_local.services.serveur_local_service import REFUS_POINT, ServeurLocal
from tests.outils_admin import creer_compte, fabrique

LUNDI = "2027-01-04"          # la séance 1 du jeu : 08:00-09:30, enseignant 1, salle 1, groupe 1 (étudiants 10 et 11)


def a(heure: str, date: str = LUNDI) -> datetime:
    return datetime.fromisoformat(f"{date} {heure}")


@pytest.fixture
def srv(jeu):
    jeu.executescript("""
        DELETE FROM presence;
        INSERT INTO pointcontrole VALUES (1,'PC-M1',NULL,'ACTIF','x',1),(2,'PC-OFF',NULL,'DESACTIVE','x',1);
        INSERT INTO personne(idpersonne,nom,prenom) VALUES (50,'Agent','Ali');
        INSERT INTO agentservice VALUES (50);
        INSERT INTO badge(uid,dateattribution,statut,idpersonne) VALUES ('E1E1','2027-01-01','ACTIF',1),('A1A1','2027-01-01','ACTIF',10),
            ('A2A2','2027-01-01','ACTIF',11),('AAAA','2027-01-01','ACTIF',50),('DEAD','2026-12-01','DESACTIVE',10);
    """)
    creer_compte(jeu, "responsable", "resp1", id_=80)
    creer_compte(jeu, "responsable", "resp2", id_=81)
    creer_compte(jeu, "responsable", "parti", id_=82, statut="SUPPRIME")
    jeu.commit()
    return ServeurLocal(ServeurLocalRepository(fabrique(jeu)))


def journal(bd):
    return [tuple(r) for r in bd.execute("SELECT uid, decision, motif FROM tentativeacces ORDER BY idacces")]


def presences(bd):
    return {r[0]: tuple(r)[1:] for r in bd.execute("SELECT idetudiant, heureentree, heuresortie, statut FROM presence ORDER BY idetudiant")}


def compter(bd, table):
    return bd.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_cartes_invalides_desactivees_et_point_refuse(srv, jeu):
    d = srv.badger(1, "ff:ff", "entree", a("08:00"))
    assert (d.message, d.motif, d.porte_ouverte, d.led) == ("Accès refusé", "Carte invalide", False, "rouge")
    assert srv.badger(1, "dead", "entree", a("08:00")).motif == "Carte désactivée"
    d = srv.badger(1, "DEAD", "sortie", a("08:00"))
    assert d.porte_ouverte and d.led == "orange"                    # EO-01 : la porte s'ouvre toujours de l'intérieur
    assert srv.badger(2, "E1E1", "entree", a("08:00")).motif == REFUS_POINT
    assert srv.badger(99, "E1E1", "entree", a("08:00")).motif == REFUS_POINT
    assert journal(jeu) == [("FFFF", "REFUSE", "CARTE_INVALIDE"), ("DEAD", "REFUSE", "CARTE_DESACTIVEE")]   # ni la sortie, ni le point refusé (ES-06)


def test_agent_entre_a_tout_moment(srv, jeu):
    d = srv.badger(1, "AAAA", "entree", a("03:00", "2027-01-08"))   # vendredi, en pleine nuit
    assert d.porte_ouverte and d.personne == "Ali Agent"
    assert journal(jeu) == [("AAAA", "AUTORISE", None)]


def test_enseignant_fenetre_d_acces(srv, jeu):
    assert srv.badger(1, "E1E1", "entree", a("07:44")).motif == "Cours non programmé"
    assert srv.badger(1, "E1E1", "entree", a("07:45")).porte_ouverte
    srv.badger(1, "E1E1", "entree", a("07:50"))
    assert jeu.execute("SELECT heurearriveeenseignant, etat FROM seance").fetchone()[:] == ("07:45:00", "OUVERTE")   # premier badgeage retenu
    assert srv.badger(1, "E1E1", "entree", a("09:30")).motif == "Cours non programmé"
    assert srv.badger(1, "E1E1", "entree", a("08:00", "2027-01-05")).motif == "Cours non programmé"   # mardi


def test_etudiant_statuts_et_doublon(srv, jeu):
    assert srv.badger(1, "A1A1", "entree", a("07:58")).motif == "Enseignant non arrivé"
    srv.badger(1, "E1E1", "entree", a("07:59"))
    d = srv.badger(1, "A1A1", "entree", a("08:15"))
    assert (d.message, d.motif, d.statut) == ("Accès autorisé", "Présent", "PRESENT")
    assert srv.badger(1, "A2A2", "entree", a("08:16")).statut == "EN_RETARD"
    d = srv.badger(1, "A1A1", "entree", a("08:40"))                   # EF-13 : second badgeage sans doublon
    assert d.porte_ouverte and d.motif == "Présence déjà enregistrée"
    assert presences(jeu) == {10: (f"{LUNDI} 08:15:00", None, "PRESENT"), 11: (f"{LUNDI} 08:16:00", None, "EN_RETARD")}
    assert srv.badger(1, "A1A1", "entree", a("10:00")).motif == "Cours non programmé"


def test_sorties(srv, jeu):
    d = srv.badger(1, "A1A1", "sortie", a("07:50"))
    assert (d.motif, d.porte_ouverte, d.led) == ("Aucune entrée enregistrée", True, "orange")
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A1A1", "entree", a("08:05"))
    d = srv.badger(1, "A1A1", "sortie", a("09:30"))
    assert (d.message, d.motif) == ("Sortie enregistrée", "Durée de présence : 1 h 25 min")
    assert srv.badger(1, "A1A1", "sortie", a("09:31")).motif == "Sortie déjà enregistrée"
    assert presences(jeu)[10] == (f"{LUNDI} 08:05:00", f"{LUNDI} 09:30:00", "PRESENT")
    assert jeu.execute("SELECT dureeeffective FROM presence WHERE idetudiant = 10").fetchone()[0] == "01:25:00"
    assert srv.badger(1, "E1E1", "sortie", a("09:35")).porte_ouverte


def test_sortie_enseignant_au_journal(srv, jeu):
    from commun.repositories.journal_repository import JournalRepository
    lecture = JournalRepository(fabrique(jeu))
    d = srv.badger(1, "E1E1", "sortie", a("07:50"))
    assert (d.motif, d.porte_ouverte) == ("Aucune entrée enregistrée", True)
    assert journal(jeu) == []
    srv.badger(1, "E1E1", "entree", a("08:00"))
    fin = jeu.execute("SELECT substr(heurefin, 1, 5) FROM seance WHERE idseance = (SELECT idseance FROM tentativeacces)").fetchone()[0]
    d = srv.badger(1, "E1E1", "sortie", a(fin) + timedelta(minutes=10))
    assert (d.message, d.porte_ouverte) == ("Sortie enregistrée", True)
    d = srv.badger(1, "E1E1", "sortie", a(fin) + timedelta(minutes=11))
    assert (d.motif, d.porte_ouverte) == ("Délai de badgeage de sortie dépassé", True)
    assert [r["sens"] for r in lecture.lister()] == ["Sortie", "Entrée"]


def test_fin_de_seance_absents_et_sortie_non_badgee(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A1A1", "entree", a("08:05"))
    srv.traiter_echeances(a("08:30"))                                 # limite d'entrée, incluse
    assert 11 not in presences(jeu)
    srv.traiter_echeances(a("08:31"))
    assert presences(jeu)[11] == (None, None, "ABSENT")              # EF-04, EF-12
    srv.traiter_echeances(a("09:30"))
    assert presences(jeu)[11] == (None, None, "ABSENT")              # EF-12
    assert presences(jeu)[10][2] == "PRESENT"
    srv.traiter_echeances(a("09:40"))
    assert presences(jeu)[10][1:] == (None, "PRESENT")              # EF-15 : sortie vide, statut inchangé
    avant = compter(jeu, "presence"), compter(jeu, "notification")
    srv.traiter_echeances(a("09:45"))                                 # idempotent
    assert (compter(jeu, "presence"), compter(jeu, "notification")) == avant
    assert jeu.execute("SELECT etat FROM seance").fetchone()[0] == "TERMINEE"


def test_enseignant_absent_notifie_une_fois(srv, jeu):
    srv.traiter_echeances(a("08:29"))
    assert jeu.execute("SELECT COUNT(*) FROM notification").fetchone()[0] == 0
    srv.traiter_echeances(a("08:30"))
    srv.traiter_echeances(a("08:45"))
    notes = jeu.execute("SELECT type, contenu, idresponsable FROM notification").fetchall()
    assert [n[2] for n in notes] == [80, 81] and notes[0][0] == "ENSEIGNANT_ABSENT" and "B A n'a pas badgé" in notes[0][1]
    assert jeu.execute("SELECT etat FROM seance").fetchone()[0] == "ENSEIGNANT_ABSENT"
    assert len(srv.notifications()) == 1                             # une ligne par événement dans le simulateur
    srv.traiter_echeances(a("10:00"))
    assert presences(jeu) == {}                                       # séance non tenue : pas d'absences


def test_pv_salle_vide_et_immuable(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.traiter_echeances(a("08:29"))
    assert jeu.execute("SELECT COUNT(*) FROM procesverbal").fetchone()[0] == 0
    srv.traiter_echeances(a("08:30"))                                 # EF-17 : 30 min après le début
    assert {p[2] for p in presences(jeu).values()} == {"ABSENT"}
    assert not srv.badger(1, "A1A1", "entree", a("08:30")).porte_ouverte   # RG-10 : entrée fermée
    srv.traiter_echeances(a("08:31"))
    pv = jeu.execute("SELECT description, idresponsable FROM procesverbal").fetchall()
    assert [tuple(r) for r in pv] == [("Algo COURS du 2027-01-04 08:00-09:30 (M1_ISI, salle M1). Enseignant : B A, arrivé à 08:00. "
                                       "2 étudiant(s) attendu(s), aucun présent.", 80)]
    assert [r[0] for r in jeu.execute("SELECT type FROM notification")] == ["ABSENCE_COLLECTIVE"] * 2           # un par responsable, une seule fois
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être"):
        jeu.execute("DELETE FROM procesverbal")


def test_pas_de_pv_si_un_etudiant_est_entre(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A2A2", "entree", a("08:10"))
    srv.traiter_echeances(a("09:00"))
    assert jeu.execute("SELECT COUNT(*) FROM procesverbal").fetchone()[0] == 0


def test_enseignant_en_retard_apres_le_signalement(srv, jeu):
    srv.traiter_echeances(a("08:30"))
    d = srv.badger(1, "E1E1", "entree", a("08:40"))
    assert (d.porte_ouverte, d.led) == (True, "orange")                              # EF-03
    assert tuple(jeu.execute("SELECT etat, heurearriveeenseignant FROM seance").fetchone()) == ("ENSEIGNANT_ABSENT", None)
    d = srv.badger(1, "A1A1", "entree", a("08:41"))
    assert (d.porte_ouverte, d.motif) == (False, "Enseignant non arrivé")           # UC06 A3
    srv.traiter_echeances(a("10:00"))
    assert presences(jeu) == {}                                                      # EF-16
    assert srv.badger(1, "E1E1", "sortie", a("08:50")).message == "Sortie enregistrée"   # EF-15


def test_sans_responsable_le_badgeage_continue(srv, jeu):
    jeu.execute("UPDATE utilisateur SET statut = 'SUPPRIME' WHERE idpersonne IN (80, 81)")
    jeu.commit()
    srv.badger(1, "E1E1", "entree", a("08:00"))
    assert srv.badger(1, "A1A1", "entree", a("08:20")).porte_ouverte      # un PV est dû, mais personne à qui l'attribuer
    assert compter(jeu, "procesverbal") == compter(jeu, "notification") == 0


def test_etudiant_de_deux_groupes_compte_une_fois(srv, jeu):
    jeu.executescript("INSERT INTO liste VALUES (2,'M1_B',2,1); INSERT INTO appartenance VALUES (10,2); INSERT INTO seanceliste VALUES (1,2);")
    srv.badger(1, "E1E1", "entree", a("08:00"))
    assert len(srv.seance_de_la_salle(1, a("08:00"))["etudiants"]) == 2
    srv.traiter_echeances(a("09:30"))
    assert {k: v[2] for k, v in presences(jeu).items()} == {10: "ABSENT", 11: "ABSENT"}
    assert "2 étudiant(s)" in jeu.execute("SELECT description FROM procesverbal").fetchone()[0]


def test_seuils_du_responsable(srv, jeu):
    jeu.execute("INSERT INTO seuil(retard,absenceenseignant,sallesansetudiant,sortienonbadgee,delaientreeenseignant,idresponsable) VALUES (5,20,15,10,30,81)")
    jeu.commit()
    assert srv.badger(1, "E1E1", "entree", a("07:30")).porte_ouverte
    assert srv.badger(1, "A1A1", "entree", a("08:06")).statut == "EN_RETARD"


def test_presence_corrigee_garde_son_statut(srv, jeu):
    srv.badger(1, "E1E1", "entree", a("08:00"))
    srv.badger(1, "A1A1", "entree", a("08:05"))
    jeu.executescript("""INSERT INTO correction(dateheure,ancienstatut,nouveaustatut,motif,idpresence,idenseignant)
                         SELECT 'x','EN_RETARD','PRESENT','m',idpresence,1 FROM presence;""")
    srv.traiter_echeances(a("09:40"))
    assert presences(jeu)[10][2] == "PRESENT"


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
    assert presences(jeu)[11][2] == "ABSENT"
    sim.heure.value = "8h"
    sim.horloge_changee()
    assert sim.bandeau.visible

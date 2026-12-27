"""Responsable : consultation (étudiants, enseignants, salles), notifications, PV, corrections."""
from app_responsable.services.consultation_service import ConsultationService
from app_responsable.services.suivi_service import SuiviService
from tests.outils_responsable import ACTEUR, base, inserer, lire  # noqa: F401  (fixture)


def test_taux_des_etudiants_et_historique(base):
    par_matricule = {e["matricule"]: e for e in ConsultationService().etudiants("")}
    assert par_matricule["0011537211"]["taux"] == 100
    assert par_matricule["0008737525"]["taux"] == 0
    assert par_matricule["0009999999"]["taux"] == "—"          # aucune présence : pas de 0 % inventé
    assert par_matricule["0009999999"]["groupes"] == "—"
    assert [e["matricule"] for e in ConsultationService().etudiants("saidi")] == ["0008737525"]
    historique = ConsultationService().historique_etudiant(10)
    assert [(h["matiere"], h["statut"]) for h in historique] == [("Algo", "present")]


def test_charge_horaire_des_enseignants(base):
    par_nom = {e["nom"]: e for e in ConsultationService().enseignants("")}
    assert par_nom["Ali"]["seances"] == 1 and par_nom["Ali"]["heures"] == 1.5
    assert par_nom["Cherif"]["heures"] == 0 and par_nom["Cherif"]["absences"] == 0


def test_occupation_et_disponibilite_des_salles(base):
    par_nom = {s["nom"]: s for s in ConsultationService().salles("")}
    assert par_nom["M1"]["heures"] == 1.5 and par_nom["M1"]["occupation"] == 4
    assert par_nom["M2"]["statut"] == "Libre" and par_nom["M2"]["seances"] == 0


def test_notifications_filtres_et_traitement_trace(base):
    inserer(base, "INSERT INTO notification(horodatage,type,seance_id,date_seance,message,lue) "
                  "VALUES ('2026-01-05 08:40:00','enseignant_absent',1,'2026-01-05','Enseignant absent',0)")
    inserer(base, "INSERT INTO notification(horodatage,type,seance_id,date_seance,message,lue) "
                  "VALUES ('2026-01-05 09:10:00','pv_absence_collective',NULL,'2026-01-05','PV émis',0)")
    s = SuiviService()
    assert len(s.notifications("toutes")) == 2
    assert len(s.notifications("enseignant_absent")) == 1
    ligne = s.notifications("enseignant_absent")[0]
    assert ligne["enseignant"] == "Bouzid Ali" and ligne["matiere"] == "Algo"
    assert s.traiter(ACTEUR, ligne) == "Notification marquée comme traitée."
    assert s.nb_non_traitees() == 1
    assert ("responsable", "traitement", "notification") in lire(
        base, "SELECT role, action, objet FROM historique_action")
    assert s.tout_traiter(ACTEUR) == "1 notification(s) marquée(s) comme traitée(s)."
    assert s.nb_non_traitees() == 0


def test_pv_et_corrections(base):
    inserer(base, "INSERT INTO pv_absence(horodatage,seance_id,date_seance,seance,enseignant,groupe,salle,"
                  "enseignant_arrive_le,effectif) VALUES ('2026-01-05 09:00:00',1,'2026-01-05','Algo TP, Lundi 08:00-09:30',"
                  "'Bouzid Ali','M1_ISI','M1','2026-01-05 08:05:00',2)")
    inserer(base, "INSERT INTO historique_correction(horodatage,enseignant_id,auteur,seance_id,seance,date_seance,"
                  "etudiant_id,etudiant,ancien_statut,nouveau_statut,motif) VALUES ('2026-01-05 10:00:00',1,'Bouzid Ali',1,"
                  "'Algo COUR','2026-01-05',11,'0008737525 – Karim Saidi','absent','present','badge oublié')")
    s = SuiviService()
    assert s.pv()[0]["numero"] == "PV-2026-001"
    assert s.pv(du="2027-01-01") == []
    assert len(s.pv(groupe="m1")) == 1
    assert len(s.corrections("badge")) == 1 and s.corrections("inconnu") == []

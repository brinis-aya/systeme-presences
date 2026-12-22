"""Les applications ensemble, sur la même base : ce que le serveur local écrit, l'Enseignant le lit et le corrige."""
from app_admin.services.consultation_service import ConsultationService
from app_enseignant.controllers.connexion_controller import ConnexionController
from app_enseignant.services.fiche_presence_service import FichePresenceService
from app_enseignant.services.tableau_de_bord_service import TableauDeBordService
from commun.database.connexion import VARIABLE_ENV
from commun.utils.securite import hacher_mot_de_passe


def test_connexion_fiche_correction_tableau_de_bord(jeu, monkeypatch):
    monkeypatch.setenv(VARIABLE_ENV, jeu.execute("PRAGMA database_list").fetchone()[2])
    jeu.execute("UPDATE utilisateur SET motdepassehash = ? WHERE idpersonne = 1", (hacher_mot_de_passe("secret-1"),))
    jeu.execute("UPDATE presence SET statut = 'SORTIE_NON_BADGEE' WHERE idpresence = 1")          # écrit par le serveur local (EF-15)
    jeu.commit()

    assert not ConnexionController().valider("a_1", "faux").reussi
    enseignant = ConnexionController().valider("a_1", "secret-1").compte["id"]

    service = FichePresenceService()
    statuts = {l.etudiant_id: l.cellules[0].statut for l in service.obtenir_fiche(1, enseignant).lignes}
    assert statuts == {10: "sortie_non_badgee", 11: "absent"}
    assert TableauDeBordService().charger(enseignant).statistiques.presents == 1

    assert service.modifier_presence(1, 1, 11, "retard", enseignant, minutes_retard=7, motif="Badge oublié")
    assert TableauDeBordService().charger(enseignant).statistiques.absents == 0
    (correction,) = ConsultationService().corrections()                                            # visible par l'administrateur
    assert correction["motif"] == "Badge oublié"

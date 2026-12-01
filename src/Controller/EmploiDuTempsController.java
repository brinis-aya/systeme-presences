// Controller/EmploiDuTempsController.java
package Controller;

import DAO.ISeanceDAO;
import DAO.SeanceDAO;
import Model.Seance;
import Utils.DateUtils;

import java.time.LocalTime;
import java.util.List;

public class EmploiDuTempsController {
    
    private ISeanceDAO seanceDAO;
    
    public EmploiDuTempsController() {
        this.seanceDAO = new SeanceDAO();
    }
    
    /**
     * Obtenir toutes les séances d'un enseignant
     * @param emailEnseignant Email de l'enseignant
     * @return Liste des séances
     */
    public List<Seance> getToutesSeances(String emailEnseignant) {
        return seanceDAO.getToutesSeancesParEnseignant(emailEnseignant);
    }
    
    /**
     * Vérifier si une séance est en cours
     * @param seance La séance à vérifier
     * @return true si la séance est en cours, false sinon
     */
    public boolean estSeanceEnCours(Seance seance) {
        try {
            // Vérifier si c'est le bon jour
            String jourActuel = DateUtils.getJourActuel();
            if (!jourActuel.equals(seance.getJour())) {
                return false;
            }
            
            // Vérifier si l'heure actuelle est dans la plage horaire
            LocalTime heureActuelle = DateUtils.getHeureActuelle();
            LocalTime debutSeance = DateUtils.convertirHeure(seance.getHeureDebut());
            LocalTime finSeance = DateUtils.convertirHeure(seance.getHeureFin());
            
            return !heureActuelle.isBefore(debutSeance) && !heureActuelle.isAfter(finSeance);
            
        } catch (Exception e) {
            return false;
        }
    }
    
    /**
     * Obtenir le message de confirmation pour une séance non en cours
     * @param seance La séance
     * @return Message formaté
     */
    public String getMessageConfirmationSeanceNonEnCours(Seance seance) {
        StringBuilder message = new StringBuilder();
        message.append("Détails de la séance :\n");
        message.append("• Matière : ").append(seance.getMatiere()).append("\n");
        message.append("• Jour : ").append(seance.getJour()).append("\n");
        message.append("• Horaire : ").append(seance.getHoraire()).append("\n");
        message.append("• Salle : ").append(seance.getSalle()).append("\n\n");
        
        String jourActuel = DateUtils.getJourActuel();
        LocalTime maintenant = DateUtils.getHeureActuelle();
        message.append("Actuellement : ").append(jourActuel).append(" ").append(maintenant.toString()).append("\n\n");
        
        message.append("Voulez-vous quand même accéder à la liste des étudiants ?");
        
        return message.toString();
    }
}
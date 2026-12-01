package Controller;

import DAO.IRapportDAO;
import DAO.RapportDAO;
import Model.Rapport;
import Model.Statistiques;
import Model.Statistiques.StatistiquesMatiere;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

public class StatistiquesController {
    
    private static final Logger LOGGER = Logger.getLogger(StatistiquesController.class.getName());
    private IRapportDAO rapportDAO;
    
    public StatistiquesController() {
        this.rapportDAO = new RapportDAO();
    }
    
    /**
     * Obtenir les matières d'un enseignant
     */
    public List<String> getMatieresEnseignant(String emailEnseignant) {
        return rapportDAO.getMatieresParEnseignant(emailEnseignant);
    }
    
    /**
     * Calculer les statistiques pour une période donnée
     */
    public Statistiques calculerStatistiques(String emailEnseignant, LocalDate dateDebut, 
                                            LocalDate dateFin, String matiereFilter) {
        Statistiques stats = new Statistiques();
        
        LOGGER.info("Calcul des statistiques pour: " + emailEnseignant + 
                   " du " + dateDebut + " au " + dateFin + 
                   " filtre matière: " + (matiereFilter != null ? matiereFilter : "toutes"));
        
        // Récupérer les rapports
        List<Rapport> rapports = rapportDAO.getRapportsParPeriode(
            emailEnseignant, dateDebut, dateFin, matiereFilter
        );
        
        LOGGER.info("Nombre de rapports récupérés: " + rapports.size());
        
        int totalSeances = 0;
        int totalPresents = 0;
        int totalAbsents = 0;
        int totalPossible = 0;
        
        // Traiter chaque rapport
        for (Rapport rapport : rapports) {
            try {
                // Utiliser un nom de matière par défaut si non disponible
                String nomMatiere = rapport.getNomRapport();
                if (nomMatiere == null || nomMatiere.trim().isEmpty()) {
                    nomMatiere = "Matière inconnue";
                }
                
                Map<String, String> presences = rapport.getPresences();
                
                if (presences != null && !presences.isEmpty()) {
                    totalSeances++;
                    
                    LOGGER.fine("Traitement rapport pour matière: " + nomMatiere + 
                               " avec " + presences.size() + " présences");
                    
                    // Obtenir ou créer les statistiques de la matière
                    StatistiquesMatiere statsMatiere = stats.getStatsByMatiere()
                        .computeIfAbsent(nomMatiere, StatistiquesMatiere::new);
                    
                    statsMatiere.setTotalSeances(statsMatiere.getTotalSeances() + 1);
                    
                    // Compter présents et absents
                    for (String statut : presences.values()) {
                        if (statut != null) {
                            statsMatiere.setTotalStudents(statsMatiere.getTotalStudents() + 1);
                            totalPossible++;
                            
                            if ("present".equalsIgnoreCase(statut)) {
                                statsMatiere.setTotalPresent(statsMatiere.getTotalPresent() + 1);
                                totalPresents++;
                            } else if ("absent".equalsIgnoreCase(statut)) {
                                statsMatiere.setTotalAbsent(statsMatiere.getTotalAbsent() + 1);
                                totalAbsents++;
                            }
                        }
                    }
                    
                    // Calculer le taux de présence pour la matière
                    statsMatiere.calculerTauxPresence();
                }
            } catch (Exception e) {
                LOGGER.log(Level.WARNING, "Erreur lors du traitement d'un rapport", e);
            }
        }
        
        // Définir les statistiques globales
        stats.setTotalSeances(totalSeances);
        stats.setNombreMatieres(stats.getStatsByMatiere().size());
        stats.setTotalPresents(totalPresents);
        stats.setTotalAbsents(totalAbsents);
        stats.setTotalPossible(totalPossible);
        stats.calculerTauxPresenceGlobal();
        
        LOGGER.info("Statistiques calculées: " + stats.getNombreMatieres() + " matières, " +
                   stats.getTotalSeances() + " séances, taux: " + 
                   String.format("%.1f%%", stats.getTauxPresenceGlobal()));
        
        return stats;
    }
    
    /**
     * Obtenir les dates pour une période prédéfinie
     */
    public LocalDate[] getDatesPourPeriode(String periode) {
        LocalDate dateDebut;
        LocalDate dateFin = LocalDate.now();
        
        switch (periode) {
            case "Semaine en cours":
                dateDebut = LocalDate.now().minusDays(LocalDate.now().getDayOfWeek().getValue() - 1);
                break;
            case "Semestre":
                dateDebut = LocalDate.now().minusMonths(3);
                break;
            case "Toutes":
                dateDebut = LocalDate.of(2000, 1, 1);
                dateFin = LocalDate.now().plusYears(1);
                break;
            case "Mois en cours":
            default:
                dateDebut = LocalDate.now().withDayOfMonth(1);
                break;
        }
        
        return new LocalDate[]{dateDebut, dateFin};
    }
}
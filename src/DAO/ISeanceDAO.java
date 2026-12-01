// DAO/ISeanceDAO.java
package DAO;

import Model.Seance;
import java.util.List;
import java.util.Map;

public interface ISeanceDAO {
    
    /**
     * Obtenir les statistiques des séances d'un enseignant
     * @param emailEnseignant Email de l'enseignant
     * @return Map contenant les statistiques (totalSeances, COUR, TD, TP)
     */
    Map<String, Integer> getStatistiquesParEnseignant(String emailEnseignant);
    
    /**
     * Compter le nombre de séances pour un enseignant un jour donné
     * @param emailEnseignant Email de l'enseignant
     * @param jour Jour de la semaine (LUNDI, MARDI, etc.)
     * @return Nombre de séances
     */
    int compterSeancesParJour(String emailEnseignant, String jour);
    
    /**
     * Obtenir toutes les séances d'un enseignant
     * @param emailEnseignant Email de l'enseignant
     * @return Liste des séances
     */
    List<Seance> getToutesSeancesParEnseignant(String emailEnseignant);
}
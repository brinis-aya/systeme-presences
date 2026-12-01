// DAO/IListeDAO.java
package DAO;

import Model.Liste;
import Model.Seance;
import java.util.List;

public interface IListeDAO {
    
    /**
     * Obtenir toutes les listes d'un enseignant
     * @param idEnseignant ID de l'enseignant
     * @return Liste des listes d'étudiants
     */
    List<Liste> getListesParEnseignant(int idEnseignant);
    
    /**
     * Obtenir les séances d'une liste pour un enseignant
     * @param idEnseignant ID de l'enseignant
     * @param idListe ID de la liste
     * @return Liste des séances
     */
    List<Seance> getSeancesParListe(int idEnseignant, String idListe);
}
package DAO;

import Model.Rapport;
import java.time.LocalDate;
import java.util.List;

public interface IRapportDAO {
    
    /**
     * Obtenir tous les rapports pour une matière et une liste
     * @param matiereRid RID de la matière
     * @param listeRid RID de la liste
     * @return Liste des rapports
     */
    List<Rapport> getRapportsParMatiereEtListe(String matiereRid, String listeRid);
    
    /**
     * Créer un nouveau rapport
     * @param rapport Le rapport à créer
     * @return true si créé avec succès
     */
    boolean creerRapport(Rapport rapport);
    
    /**
     * Mettre à jour les présences d'un rapport
     * @param idRapport ID du rapport
     * @param presencesJson Présences au format JSON
     * @return true si mis à jour avec succès
     */
    boolean mettreAJourPresences(String idRapport, String presencesJson);
    
    /**
     * Obtenir le RID de la matière d'une séance
     * @param seanceRid RID de la séance
     * @return RID de la matière
     */
    String getMatiereRidParSeance(String seanceRid);
    
    /**
     * Obtenir le RID de la liste d'une séance
     * @param seanceRid RID de la séance
     * @return RID de la liste
     */
    String getListeRidParSeance(String seanceRid);
    
    /**
     * Obtenir les rapports dans une plage de dates pour un enseignant
     * @param emailEnseignant Email de l'enseignant
     * @param dateDebut Date de début
     * @param dateFin Date de fin
     * @param matiereFilter Filtre optionnel sur la matière (null pour toutes)
     * @return Liste des rapports
     */
    List<Rapport> getRapportsParPeriode(String emailEnseignant, LocalDate dateDebut, 
                                        LocalDate dateFin, String matiereFilter);
    
    /**
     * Obtenir les matières distinctes d'un enseignant
     * @param emailEnseignant Email de l'enseignant
     * @return Liste des noms de matières
     */
    List<String> getMatieresParEnseignant(String emailEnseignant);
}
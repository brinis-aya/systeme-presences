package DAO;

import Model.Etudiant;
import java.util.List;

public interface IEtudiantDAO {
    
    /**
     * Obtenir tous les étudiants d'une liste
     * @param listeRid RID de la liste
     * @return Liste des étudiants
     */
    List<Etudiant> getEtudiantsParListe(String listeRid);
    
    /**
     * Rechercher un étudiant par matricule
     * @param matricule Matricule de l'étudiant
     * @return L'étudiant ou null si non trouvé
     */
    Etudiant getEtudiantParMatricule(String matricule);
    
    /**
     * Rechercher des étudiants par nom
     * @param nom Nom ou partie du nom
     * @return Liste des étudiants correspondants
     */
    List<Etudiant> rechercherEtudiantsParNom(String nom);
    
    /**
     * Obtenir tous les étudiants
     * @return Liste de tous les étudiants
     */
    List<Etudiant> getAllEtudiants();
    
    /**
     * Ajouter un nouvel étudiant
     * @param etudiant L'étudiant à ajouter
     * @return true si ajouté avec succès
     */
    boolean ajouterEtudiant(Etudiant etudiant);
    
    /**
     * Mettre à jour un étudiant
     * @param etudiant L'étudiant à mettre à jour
     * @return true si mis à jour avec succès
     */
    boolean mettreAJourEtudiant(Etudiant etudiant);
    
    /**
     * Supprimer un étudiant
     * @param matricule Matricule de l'étudiant à supprimer
     * @return true si supprimé avec succès
     */
    boolean supprimerEtudiant(String matricule);
}
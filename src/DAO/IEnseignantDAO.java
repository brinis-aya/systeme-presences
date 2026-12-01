// DAO/IEnseignantDAO.java
package DAO;

import Model.Enseignant;

public interface IEnseignantDAO {
    
    /**
     * Authentifier un enseignant par username et mot de passe
     */
    Enseignant authentifier(String username, String password);
    
    /**
     * Récupérer un enseignant par son ID
     */
    Enseignant getEnseignantParId(int idEnseignant);
    
    /**
     * Récupérer un enseignant par son email
     */
    Enseignant getEnseignantParEmail(String email);
    
    /**
     * Récupérer un enseignant par son username
     */
    Enseignant getEnseignantParUsername(String username);
    
    /**
     * Mettre à jour les informations d'un enseignant
     */
    boolean mettreAJour(Enseignant enseignant);
    
    /**
     * Créer un nouvel enseignant
     */
    boolean creer(Enseignant enseignant);
}
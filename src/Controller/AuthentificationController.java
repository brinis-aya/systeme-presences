// Controller/AuthentificationController.java
package Controller;

import Model.Enseignant;
import DAO.EnseignantDAO;
import DAO.IEnseignantDAO;
import Utils.ValidationUtils;

public class AuthentificationController {
    
    private IEnseignantDAO enseignantDAO;
    
    public AuthentificationController() {
        this.enseignantDAO = new EnseignantDAO();
    }
    
    /**
     * Authentifier un enseignant
     * @param username Nom d'utilisateur
     * @param password Mot de passe
     * @return L'enseignant authentifié ou null si échec
     */
    public Enseignant authentifier(String username, String password) {
        // Validation des entrées
        if (ValidationUtils.estChampsVide(username, password)) {
            System.err.println("Username ou mot de passe vide");
            return null;
        }
        
        // Tenter l'authentification
        Enseignant enseignant = enseignantDAO.authentifier(username, password);
        
        if (enseignant != null) {
            System.out.println("Authentification réussie pour: " + enseignant.getNomComplet());
        } else {
            System.out.println("Échec de l'authentification pour: " + username);
        }
        
        return enseignant;
    }
    
    /**
     * Vérifier si un username existe
     */
    public boolean usernameExiste(String username) {
        Enseignant enseignant = enseignantDAO.getEnseignantParUsername(username);
        return enseignant != null;
    }
    
    /**
     * Vérifier si un email existe
     */
    public boolean emailExiste(String email) {
        Enseignant enseignant = enseignantDAO.getEnseignantParEmail(email);
        return enseignant != null;
    }
}
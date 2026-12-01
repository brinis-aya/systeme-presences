package DAO;

import Model.Etudiant;
import Utils.DatabaseManager;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;

import java.util.ArrayList;
import java.util.List;
import java.util.logging.Level;
import java.util.logging.Logger;

public class EtudiantDAO implements IEtudiantDAO {
    
    private static final Logger LOGGER = Logger.getLogger(EtudiantDAO.class.getName());
    private ODatabaseSession db;
    
    public EtudiantDAO() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    @Override
    public List<Etudiant> getEtudiantsParListe(String listeRid) {
        List<Etudiant> etudiants = new ArrayList<>();
        
        try {
            String query = "SELECT nom, prenom, matricule " +
                          "FROM (SELECT expand(etudiants) FROM Liste WHERE @rid = ?) " +
                          "ORDER BY nom, prenom";
            
            try (OResultSet result = db.query(query, listeRid)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    Etudiant etudiant = mapperResultatVersEtudiant(row);
                    etudiants.add(etudiant);
                }
            }
            
            LOGGER.info("Chargé " + etudiants.size() + " étudiants pour la liste: " + listeRid);
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des étudiants", e);
        }
        
        return etudiants;
    }
    
    @Override
    public Etudiant getEtudiantParMatricule(String matricule) {
        try {
            String query = "SELECT nom, prenom, matricule" +
                          "FROM Etudiant WHERE matricule = ?";
            
            try (OResultSet result = db.query(query, matricule)) {
                if (result.hasNext()) {
                    OResult row = result.next();
                    return mapperResultatVersEtudiant(row);
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la recherche de l'étudiant", e);
        }
        
        return null;
    }
    
    @Override
    public List<Etudiant> rechercherEtudiantsParNom(String nom) {
        List<Etudiant> etudiants = new ArrayList<>();
        
        try {
            String query = "SELECT nom, prenom, matricule " +
                          "FROM Etudiant WHERE nom.toLowerCase() LIKE ? OR prenom.toLowerCase() LIKE ? " +
                          "ORDER BY nom, prenom";
            
            String searchTerm = "%" + nom.toLowerCase() + "%";
            
            try (OResultSet result = db.query(query, searchTerm, searchTerm)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    Etudiant etudiant = mapperResultatVersEtudiant(row);
                    etudiants.add(etudiant);
                }
            }
            
            LOGGER.info("Trouvé " + etudiants.size() + " étudiants pour la recherche: " + nom);
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la recherche des étudiants", e);
        }
        
        return etudiants;
    }
    
    @Override
    public List<Etudiant> getAllEtudiants() {
        List<Etudiant> etudiants = new ArrayList<>();
        
        try {
            String query = "SELECT nom, prenom, matricule " +
                          "FROM Etudiant ORDER BY nom, prenom";
            
            try (OResultSet result = db.query(query)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    Etudiant etudiant = mapperResultatVersEtudiant(row);
                    etudiants.add(etudiant);
                }
            }
            
            LOGGER.info("Chargé " + etudiants.size() + " étudiants");
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors du chargement des étudiants", e);
        }
        
        return etudiants;
    }
    
    @Override
    public boolean ajouterEtudiant(Etudiant etudiant) {
        try {
            String query = "INSERT INTO Etudiant SET nom = ?, prenom = ?, matricule = ?, " +
                          "email = ?, telephone = ?, adresse = ?";
            
            db.command(query,
                      etudiant.getNom(),
                      etudiant.getPrenom(),
                      etudiant.getMatricule());
            
            LOGGER.info("Étudiant ajouté: " + etudiant.getMatricule());
            return true;
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de l'ajout de l'étudiant", e);
            return false;
        }
    }
    
    @Override
    public boolean mettreAJourEtudiant(Etudiant etudiant) {
        try {
            String query = "UPDATE Etudiant SET nom = ?, prenom = ? " +
                          "WHERE matricule = ?";
            
            db.command(query,
                      etudiant.getNom(),
                      etudiant.getPrenom(),
                      etudiant.getMatricule());
            
            LOGGER.info("Étudiant mis à jour: " + etudiant.getMatricule());
            return true;
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la mise à jour de l'étudiant", e);
            return false;
        }
    }
    
    @Override
    public boolean supprimerEtudiant(String matricule) {
        try {
            String query = "DELETE FROM Etudiant WHERE matricule = ?";
            db.command(query, matricule);
            
            LOGGER.info("Étudiant supprimé: " + matricule);
            return true;
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la suppression de l'étudiant", e);
            return false;
        }
    }
    
    /**
     * Mapper un résultat vers un objet Etudiant
     */
    private Etudiant mapperResultatVersEtudiant(OResult row) {
        String matricule = getPropertyOrDefault(row, "matricule", "");
        String nom = getPropertyOrDefault(row, "nom", "");
        String prenom = getPropertyOrDefault(row, "prenom", "");
       
        return new Etudiant(matricule, nom, prenom);
    }
    
    /**
     * Obtenir une propriété ou valeur par défaut
     */
    private String getPropertyOrDefault(OResult row, String property, String defaultValue) {
        Object value = row.getProperty(property);
        return value != null ? value.toString() : defaultValue;
    }
}
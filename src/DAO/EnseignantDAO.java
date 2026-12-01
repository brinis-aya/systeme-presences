// DAO/EnseignantDAO.java
package DAO;

import Model.Enseignant;
import Utils.DatabaseManager;
import Utils.ValidationUtils;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;

public class EnseignantDAO implements IEnseignantDAO {
    
    private ODatabaseSession db;
    
    public EnseignantDAO() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    @Override
    public Enseignant authentifier(String username, String password) {
        try {
            String query = "SELECT * FROM ProfilEnseignant WHERE username = ?";
            OResultSet resultSet = db.query(query, username);
            
            if (resultSet.hasNext()) {
                OResult row = resultSet.next();
                String passwordBD = row.getProperty("password");
                
                // Vérifier avec mot de passe en clair ou hashé
                if (password.equals(passwordBD) || 
                    ValidationUtils.hashPassword(password).equals(passwordBD)) {
                    
                    Enseignant enseignant = mapperResultatVersEnseignant(row);
                    resultSet.close();
                    return enseignant;
                }
            }
            
            resultSet.close();
        } catch (Exception e) {
            System.err.println("Erreur lors de l'authentification: " + e.getMessage());
            e.printStackTrace();
        }
        
        return null;
    }
    
    @Override
    public Enseignant getEnseignantParId(int idEnseignant) {
        try {
            String query = "SELECT * FROM ProfilEnseignant WHERE idEnseignant = ?";
            OResultSet resultSet = db.query(query, idEnseignant);
            
            if (resultSet.hasNext()) {
                OResult row = resultSet.next();
                Enseignant enseignant = mapperResultatVersEnseignant(row);
                resultSet.close();
                return enseignant;
            }
            
            resultSet.close();
        } catch (Exception e) {
            System.err.println("Erreur lors de la récupération: " + e.getMessage());
        }
        
        return null;
    }
    
    @Override
    public Enseignant getEnseignantParEmail(String email) {
        try {
            String query = "SELECT * FROM ProfilEnseignant WHERE email = ?";
            OResultSet resultSet = db.query(query, email);
            
            if (resultSet.hasNext()) {
                OResult row = resultSet.next();
                Enseignant enseignant = mapperResultatVersEnseignant(row);
                resultSet.close();
                return enseignant;
            }
            
            resultSet.close();
        } catch (Exception e) {
            System.err.println("Erreur lors de la récupération: " + e.getMessage());
        }
        
        return null;
    }
    
    @Override
    public Enseignant getEnseignantParUsername(String username) {
        try {
            String query = "SELECT * FROM ProfilEnseignant WHERE username = ?";
            OResultSet resultSet = db.query(query, username);
            
            if (resultSet.hasNext()) {
                OResult row = resultSet.next();
                Enseignant enseignant = mapperResultatVersEnseignant(row);
                resultSet.close();
                return enseignant;
            }
            
            resultSet.close();
        } catch (Exception e) {
            System.err.println("Erreur lors de la récupération: " + e.getMessage());
        }
        
        return null;
    }
    
    @Override
    public boolean mettreAJour(Enseignant enseignant) {
        try {
            String query = "UPDATE ProfilEnseignant SET " +
                          "username = ?, email = ?, nom = ?, prenom = ?, " +
                          "WHERE idEnseignant = ?";
            
            db.command(query, 
                      enseignant.getUsername(),
                      enseignant.getEmail(),
                      enseignant.getNom(),
                      enseignant.getPrenom(),
                     
                      enseignant.getIdEnseignant());
            
            return true;
        } catch (Exception e) {
            System.err.println("Erreur lors de la mise à jour: " + e.getMessage());
            return false;
        }
    }
    
    @Override
    public boolean creer(Enseignant enseignant) {
        try {
            String query = "INSERT INTO ProfilEnseignant SET " +
                          "username = ?, email = ?, password = ?, nom = ?, prenom = ?, " +
                          " idEnseignant = ?";
            
            db.command(query,
                      enseignant.getUsername(),
                      enseignant.getEmail(),
                      enseignant.getPassword(),
                      enseignant.getNom(),
                      enseignant.getPrenom(),
                      enseignant.getIdEnseignant());
            
            return true;
        } catch (Exception e) {
            System.err.println("Erreur lors de la création: " + e.getMessage());
            return false;
        }
    }
    
    private Enseignant mapperResultatVersEnseignant(OResult row) {
        Enseignant enseignant = new Enseignant();
        
        Object idObj = row.getProperty("idEnseignant");
        if (idObj != null) {
            if (idObj instanceof Number) {
                enseignant.setIdEnseignant(((Number) idObj).intValue());
            } else {
                try {
                    enseignant.setIdEnseignant(Integer.parseInt(idObj.toString()));
                } catch (NumberFormatException e) {
                    enseignant.setIdEnseignant(0);
                }
            }
        }
        
        enseignant.setUsername(row.getProperty("username") != null ? 
                              row.getProperty("username").toString() : "");
        enseignant.setEmail(row.getProperty("email") != null ? 
                           row.getProperty("email").toString() : "");
        enseignant.setPassword(row.getProperty("password") != null ? 
                              row.getProperty("password").toString() : "");
        enseignant.setNom(row.getProperty("nom") != null ? 
                         row.getProperty("nom").toString() : "");
        enseignant.setPrenom(row.getProperty("prenom") != null ? 
                            row.getProperty("prenom").toString() : "");
       
        
        return enseignant;
    }
}
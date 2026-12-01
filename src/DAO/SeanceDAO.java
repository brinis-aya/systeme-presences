// DAO/SeanceDAO.java
package DAO;

import Model.Seance;
import Utils.DatabaseManager;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

public class SeanceDAO implements ISeanceDAO {
    
    private static final Logger LOGGER = Logger.getLogger(SeanceDAO.class.getName());
    private ODatabaseSession db;
    
    public SeanceDAO() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    @Override
    public Map<String, Integer> getStatistiquesParEnseignant(String emailEnseignant) {
        Map<String, Integer> stats = new HashMap<>();
        
        try {
            String query = "SELECT tSeance.valeur as type, COUNT(*) as count " +
                          "FROM Seance " +
                          "WHERE enseignant.email = ? " +
                          "GROUP BY tSeance";
            
            try (OResultSet result = db.query(query, emailEnseignant)) {
                int total = 0;
                while (result.hasNext()) {
                    OResult row = result.next();
                    String type = row.getProperty("type") != null ? 
                                 row.getProperty("type").toString() : "INCONNU";
                    int count = Integer.parseInt(row.getProperty("count").toString());
                    
                    stats.put(type, count);
                    total += count;
                }
                stats.put("totalSeances", total);
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des statistiques", e);
        }
        
        return stats;
    }
    
    @Override
    public int compterSeancesParJour(String emailEnseignant, String jour) {
        try {
            String query = "SELECT COUNT(*) as total FROM Seance " +
                          "WHERE enseignant.email = ? AND jour = ?";
            
            try (OResultSet result = db.query(query, emailEnseignant, jour)) {
                if (result.hasNext()) {
                    return Integer.parseInt(result.next().getProperty("total").toString());
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors du comptage des séances par jour", e);
        }
        
        return 0;
    }
    
    @Override
    public List<Seance> getToutesSeancesParEnseignant(String emailEnseignant) {
        List<Seance> seances = new ArrayList<>();
        
        try {
            String query = "SELECT @rid as rid, jour, heureDebut, heureFin, " +
                          "matiere.nomMatiere as nomMatiere, salle.nomSalle as nomSalle, " +
                          "niveau.nomNiveau as nomNiveau, specialite.nomSpecialite as nomSpecialite, " +
                          "tSeance.valeur as tSeance " +
                          "FROM Seance WHERE enseignant.email = ? ORDER BY jour, heureDebut";
            
            try (OResultSet result = db.query(query, emailEnseignant)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    Seance seance = mapperResultatVersSeance(row);
                    
                    if (seance.isValid()) {
                        seances.add(seance);
                    }
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des séances", e);
        }
        
        return seances;
    }
    
    /**
     * Mapper un résultat de requête vers un objet Seance
     */
    private Seance mapperResultatVersSeance(OResult row) {
        Seance seance = new Seance();
        
        // Extraction du RID
        if (row.getProperty("rid") != null) {
            seance.setRid(row.getProperty("rid").toString());
        } else if (row.getIdentity().isPresent()) {
            seance.setRid(row.getIdentity().get().toString());
        }
        
        // Extraction des autres propriétés
        seance.setJour(getPropertyOrDefault(row, "jour", "").toUpperCase());
        seance.setHeureDebut(getPropertyOrDefault(row, "heureDebut", ""));
        seance.setHeureFin(getPropertyOrDefault(row, "heureFin", ""));
        seance.setTypeSeance(getPropertyOrDefault(row, "tSeance", "COUR"));
        seance.setMatiere(getPropertyOrDefault(row, "nomMatiere", "Matière"));
        seance.setSalle(getPropertyOrDefault(row, "nomSalle", "Salle"));
        seance.setNiveau(getPropertyOrDefault(row, "nomNiveau", ""));
        seance.setSpecialite(getPropertyOrDefault(row, "nomSpecialite", ""));
        
        return seance;
    }
    
    /**
     * Obtenir une propriété ou une valeur par défaut
     */
    private String getPropertyOrDefault(OResult row, String property, String defaultValue) {
        Object value = row.getProperty(property);
        return value != null ? value.toString() : defaultValue;
    }
}
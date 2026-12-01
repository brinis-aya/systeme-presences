package DAO;

import Model.Rapport;
import Utils.DatabaseManager;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class RapportDAO implements IRapportDAO {
    
    private static final Logger LOGGER = Logger.getLogger(RapportDAO.class.getName());
    private ODatabaseSession db;
    
    public RapportDAO() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    @Override
    public List<Rapport> getRapportsParMatiereEtListe(String matiereRid, String listeRid) {
        List<Rapport> rapports = new ArrayList<>();
        
        try {
            String query = "SELECT idRapport, date, statut, presences FROM Rapport " +
                          "WHERE matiere = ? AND liste = ? ORDER BY date ASC";
            
            try (OResultSet result = db.query(query, matiereRid, listeRid)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    Rapport rapport = mapperResultatVersRapport(row);
                    rapports.add(rapport);
                }
            }
            
            LOGGER.info("Chargé " + rapports.size() + " rapports");
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des rapports", e);
        }
        
        return rapports;
    }
    
    @Override
    public boolean creerRapport(Rapport rapport) {
        try {
            String presencesJson = convertirPresencesEnJson(rapport.getPresences());
            
            String query = "INSERT INTO Rapport SET idRapport = ?, date = ?, " +
                          "nomRapport = ?, matiere = ?, Seance = ?, liste = ?, " +
                          "presences = ?, statut = ?";
            
            db.command(query, 
                      rapport.getIdRapport(),
                      rapport.getDate(),
                      rapport.getNomRapport(),
                      rapport.getMatiereRid(),
                      rapport.getSeanceRid(),
                      rapport.getListeRid(),
                      presencesJson,
                      rapport.getStatutRapport());
            
            LOGGER.info("Rapport créé avec succès: " + rapport.getIdRapport());
            return true;
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la création du rapport", e);
            return false;
        }
    }
    
    @Override
    public boolean mettreAJourPresences(String idRapport, String presencesJson) {
        try {
            String query = "UPDATE Rapport SET presences = ? WHERE idRapport = ?";
            db.command(query, presencesJson, idRapport);
            
            LOGGER.info("Présences mises à jour pour le rapport: " + idRapport);
            return true;
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la mise à jour des présences", e);
            return false;
        }
    }
    
    @Override
    public String getMatiereRidParSeance(String seanceRid) {
        try {
            String query = "SELECT matiere FROM Seance WHERE @rid = ?";
            
            try (OResultSet result = db.query(query, seanceRid)) {
                if (result.hasNext()) {
                    Object matiereObj = result.next().getProperty("matiere");
                    return matiereObj != null ? matiereObj.toString() : "";
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors de la récupération de la matière", e);
        }
        
        return "";
    }
    
    @Override
    public String getListeRidParSeance(String seanceRid) {
        try {
            String query = "SELECT liste FROM Seance WHERE @rid = ?";
            
            try (OResultSet result = db.query(query, seanceRid)) {
                if (result.hasNext()) {
                    Object listeObj = result.next().getProperty("liste");
                    return listeObj != null ? listeObj.toString() : "";
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors de la récupération de la liste", e);
        }
        
        return "";
    }
    
    @Override
    public List<Rapport> getRapportsParPeriode(String emailEnseignant, LocalDate dateDebut, 
                                               LocalDate dateFin, String matiereFilter) {
        List<Rapport> rapports = new ArrayList<>();
        
        try {
            StringBuilder query = new StringBuilder();
            query.append("SELECT idRapport, date, presences, matiere.nomMatiere AS nomMatiere ");
            query.append("FROM Rapport ");
            query.append("WHERE date BETWEEN ? AND ? ");
            query.append("AND presences IS NOT NULL ");
            query.append("AND Seance.enseignant.email = ? ");
            
            if (matiereFilter != null && !"Toutes les matières".equals(matiereFilter)) {
                query.append("AND matiere.nomMatiere = ? ");
            }
            
            query.append("ORDER BY date DESC");
            
            OResultSet result;
            if (matiereFilter != null && !"Toutes les matières".equals(matiereFilter)) {
                result = db.query(query.toString(), 
                    dateDebut.toString() + " 00:00:00",
                    dateFin.toString() + " 23:59:59",
                    emailEnseignant,
                    matiereFilter);
            } else {
                result = db.query(query.toString(), 
                    dateDebut.toString() + " 00:00:00",
                    dateFin.toString() + " 23:59:59",
                    emailEnseignant);
            }
            
            while (result.hasNext()) {
                OResult row = result.next();
                Rapport rapport = mapperResultatVersRapport(row);
                rapports.add(rapport);
            }
            result.close();
            
            LOGGER.info("Chargé " + rapports.size() + " rapports pour la période");
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des rapports par période", e);
        }
        
        return rapports;
    }
    
    @Override
    public List<String> getMatieresParEnseignant(String emailEnseignant) {
        List<String> matieres = new ArrayList<>();
        
        try {
            String query = "SELECT DISTINCT(matiere.nomMatiere) AS nomMatiere " +
                          "FROM Seance " +
                          "WHERE enseignant.email = ? " +
                          "AND matiere.nomMatiere IS NOT NULL " +
                          "ORDER BY matiere.nomMatiere";
            
            try (OResultSet result = db.query(query, emailEnseignant)) {
                while (result.hasNext()) {
                    OResult row = result.next();
                    String nomMatiere = row.getProperty("nomMatiere");
                    if (nomMatiere != null && !nomMatiere.trim().isEmpty()) {
                        matieres.add(nomMatiere);
                    }
                }
            }
            
            LOGGER.info("Chargé " + matieres.size() + " matières");
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors de la récupération des matières", e);
        }
        
        return matieres;
    }
    
    /**
     * Mapper un résultat vers un objet Rapport
     */
    private Rapport mapperResultatVersRapport(OResult row) {
        String idRapport = getPropertyOrDefault(row, "idRapport", "");
        String date = getPropertyOrDefault(row, "date", "");
        String statut = getPropertyOrDefault(row, "statut", "INCONNU");
        
        // Récupérer le nom de la matière si disponible
        String nomMatiere = getPropertyOrDefault(row, "nomMatiere", "");
        if (nomMatiere.isEmpty()) {
            nomMatiere = "Rapport du " + date;
        }
        
        Object presencesObj = row.getProperty("presences");
        String presencesStr = presencesObj != null ? presencesObj.toString() : "{}";
        Map<String, String> presences = parsePresencesOrienteDB(presencesStr);
        
        // Créer le rapport avec toutes les informations
        Rapport rapport = new Rapport(idRapport, date, statut, presences, nomMatiere, "", "", "");
        return rapport;
    }
    
    /**
     * Parser les présences depuis le format OrientDB
     */
    private Map<String, String> parsePresencesOrienteDB(String presencesStr) {
        Map<String, String> presences = new HashMap<>();
        
        try {
            if (presencesStr == null || presencesStr.trim().isEmpty()) {
                return presences;
            }
            
            String clean = presencesStr.trim()
                .replaceAll("^[\\{\\[\\(]+", "")
                .replaceAll("[\\}\\]\\)]+$", "");
            
            Pattern pattern = Pattern.compile("\"([^\"]+)\"\\s*:\\s*\"([^\"]+)\"");
            Matcher matcher = pattern.matcher(clean);
            
            while (matcher.find()) {
                String matricule = matcher.group(1).trim();
                String statut = matcher.group(2).trim();
                presences.put(matricule, statut);
            }
            
            // Format alternatif si aucun match
            if (presences.isEmpty()) {
                String[] pairs = clean.split(",");
                for (String pair : pairs) {
                    pair = pair.trim();
                    if (!pair.isEmpty()) {
                        String[] parts = pair.split(";");
                        if (parts.length == 2) {
                            String matricule = parts[0].replaceAll("[\"']", "").trim();
                            String statut = parts[1].replaceAll("[\"']", "").trim();
                            presences.put(matricule, statut);
                        }
                    }
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors du parsing des présences", e);
        }
        
        return presences;
    }
    
    /**
     * Convertir les présences en format JSON
     */
    private String convertirPresencesEnJson(Map<String, String> presences) {
        StringBuilder json = new StringBuilder("{");
        boolean first = true;
        
        for (Map.Entry<String, String> entry : presences.entrySet()) {
            if (!first) json.append(",");
            json.append("\"").append(entry.getKey()).append("\":\"")
                .append(entry.getValue()).append("\"");
            first = false;
        }
        
        json.append("}");
        return json.toString();
    }
    
    /**
     * Obtenir une propriété ou valeur par défaut
     */
    private String getPropertyOrDefault(OResult row, String property, String defaultValue) {
        Object value = row.getProperty(property);
        return value != null ? value.toString() : defaultValue;
    }
}
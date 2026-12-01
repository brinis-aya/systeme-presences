// DAO/ListeDAO.java
package DAO;

import Model.Liste;
import Model.Seance;
import Utils.DatabaseManager;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;

import java.util.*;
import java.util.logging.Level;
import java.util.logging.Logger;

public class ListeDAO implements IListeDAO {
    
    private static final Logger LOGGER = Logger.getLogger(ListeDAO.class.getName());
    private ODatabaseSession db;
    
    public ListeDAO() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    @Override
    public List<Liste> getListesParEnseignant(int idEnseignant) {
        List<Liste> listes = new ArrayList<>();
        Set<String> uniqueKeys = new HashSet<>();
        
        try {
            String query =
                "SELECT DISTINCT nomListe, idListe " +
                "FROM ( " +
                "   SELECT EXPAND(liste) " +
                "   FROM Seance " +
                "   WHERE enseignant.idEnseignant = ? " +
                "     AND liste IS NOT NULL " +
                ") " +
                "ORDER BY nomListe";
            
            try (OResultSet rs = db.query(query, idEnseignant)) {
                while (rs.hasNext()) {
                    OResult r = rs.next();
                    String nomListe = r.getProperty("nomListe");
                    String idListe = r.getProperty("idListe") != null ? 
                                   r.getProperty("idListe").toString() : "";
                    
                    if (nomListe != null && !nomListe.trim().isEmpty()) {
                        // Éviter les doublons basés sur idListe
                        String uniqueKey = idListe;
                        if (!uniqueKeys.contains(uniqueKey)) {
                            uniqueKeys.add(uniqueKey);
                            listes.add(new Liste(idListe, nomListe));
                        }
                    }
                }
            }
            
            LOGGER.info("Chargé " + listes.size() + " listes pour l'enseignant " + idEnseignant);
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des listes", e);
        }
        
        return listes;
    }
    
    @Override
    public List<Seance> getSeancesParListe(int idEnseignant, String idListe) {
        List<Seance> seances = new ArrayList<>();
        
        try {
            String query =
                "SELECT @rid, matiere.nomMatiere as nomMatiere, typeSeance, jour, horaire, " +
                "       salle, niveau.nomNiveau as nomNiveau, specialite.nomSpecialite as nomSpecialite, " +
                "       matiere.@rid as matiereRid " +
                "FROM Seance " +
                "WHERE enseignant.idEnseignant = ? " +
                "  AND liste.idListe = ? " +
                "ORDER BY matiere.nomMatiere, jour, horaire";
            
            try (OResultSet rs = db.query(query, idEnseignant, idListe)) {
                while (rs.hasNext()) {
                    OResult r = rs.next();
                    Seance seance = mapperResultatVersSeance(r);
                    seances.add(seance);
                }
            }
            
            LOGGER.info("Chargé " + seances.size() + " séances pour la liste " + idListe);
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de la récupération des séances", e);
        }
        
        return seances;
    }
    
    /**
     * Mapper un résultat vers un objet Seance
     */
    private Seance mapperResultatVersSeance(OResult r) {
        Seance seance = new Seance();
        
        // RID
        if (r.getProperty("@rid") != null) {
            seance.setRid(r.getProperty("@rid").toString());
        } else if (r.getIdentity().isPresent()) {
            seance.setRid(r.getIdentity().get().toString());
        }
        
        // Autres propriétés
        seance.setMatiere(getPropertyOrDefault(r, "nomMatiere", ""));
        seance.setTypeSeance(getPropertyOrDefault(r, "typeSeance", ""));
        seance.setJour(getPropertyOrDefault(r, "jour", ""));
        seance.setSalle(getPropertyOrDefault(r, "salle", ""));
        seance.setNiveau(getPropertyOrDefault(r, "nomNiveau", ""));
        seance.setSpecialite(getPropertyOrDefault(r, "nomSpecialite", ""));
        
        // Horaire (si disponible)
        String horaire = getPropertyOrDefault(r, "horaire", "");
        if (!horaire.isEmpty()) {
            // Si l'horaire contient déjà le format "hh:mm - hh:mm"
            seance.setHeureDebut(horaire.split(" - ")[0]);
            if (horaire.contains(" - ")) {
                seance.setHeureFin(horaire.split(" - ")[1]);
            }
        }
        
        return seance;
    }
    
    /**
     * Obtenir une propriété ou valeur par défaut
     */
    private String getPropertyOrDefault(OResult row, String property, String defaultValue) {
        Object value = row.getProperty(property);
        return value != null ? value.toString() : defaultValue;
    }
}
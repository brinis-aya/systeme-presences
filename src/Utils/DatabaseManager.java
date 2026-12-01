package Utils;

import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.db.OrientDB;
import com.orientechnologies.orient.core.db.OrientDBConfig;

import java.util.logging.Level;
import java.util.logging.Logger;

public class DatabaseManager {
    
    private static DatabaseManager instance;
    
    private static final String DB_URL = "remote:localhost";
    private static final String DB_NAME = "Presences";
    private static final String USERNAME = "root";
    private static final String PASSWORD = "chaimaa";
    
    private OrientDB orient;
    private ODatabaseSession db;
    
    private DatabaseManager() {
        Logger.getLogger("com.orientechnologies").setLevel(Level.OFF);
        initialiser();
    }
    
    public static DatabaseManager getInstance() {
        if (instance == null) {
            instance = new DatabaseManager();
        }
        return instance;
    }
    
    private void initialiser() {
        try {
            java.io.File dbFolder = new java.io.File("./databases");
            if (!dbFolder.exists()) {
                dbFolder.mkdirs();
            }
            
            orient = new OrientDB(DB_URL, OrientDBConfig.defaultConfig());
            db = orient.open(DB_NAME, USERNAME, PASSWORD);
            
            System.out.println("Connexion à la base de données réussie");
        } catch (Exception e) {
            System.err.println("Erreur de connexion à la base de données: " + e.getMessage());
            e.printStackTrace();
        }
    }
    
    public ODatabaseSession getSession() {
        if (db == null || db.isClosed()) {
            initialiser();
        }
        return db;
    }
    
    public void fermerConnexion() {
        try {
            if (db != null && !db.isClosed()) {
                db.close();
            }
            if (orient != null) {
                orient.close();
            }
            System.out.println("Connexion fermée avec succès");
        } catch (Exception e) {
            System.err.println("Erreur lors de la fermeture: " + e.getMessage());
        }
    }
}
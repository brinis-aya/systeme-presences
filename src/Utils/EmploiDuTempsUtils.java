package Utils;

import java.util.HashMap;
import java.util.Map;

public class EmploiDuTempsUtils {
    
    public static final String[] CRENEAUX_COMPACT = {
        "8:00-9:30",
        "9:30-11:00",
        "11:00-12:30",
        "12:30-13:30",
        "13:30-15:00",
        "15:00-16:30"
    };
    
    public static final String[] JOURS_COMPACT = {
        "DIMANCHE", "LUNDI", "MARDI", "MERCREDI", "JEUDI", "SAMEDI"
    };
    
    public static final int PAUSE_INDEX = 3;
    public static final int CELL_HEIGHT = 80;
    public static final int HEADER_HEURE_WIDTH = 80;
    public static final int CELL_WIDTH = 120;
    
    public static int trouverCreneauIndex(String heure) {
        if (heure == null || heure.isEmpty()) {
            return -1;
        }
        
        try {
            String[] parts = heure.split(":");
            int heureInt = Integer.parseInt(parts[0].trim());
            
            Map<Integer, Integer> heureToIndex = new HashMap<>();
            heureToIndex.put(8, 0);
            heureToIndex.put(9, 1);
            heureToIndex.put(11, 2);
            heureToIndex.put(12, 3);
            heureToIndex.put(13, 4);
            heureToIndex.put(15, 5);
            
            return heureToIndex.getOrDefault(heureInt, -1);
            
        } catch (Exception e) {
            return -1;
        }
    }
    
    public static int trouverJourIndex(String jour) {
        if (jour == null || jour.isEmpty()) {
            return -1;
        }
        
        String jourUpper = jour.toUpperCase();
        for (int i = 0; i < JOURS_COMPACT.length; i++) {
            if (JOURS_COMPACT[i].equals(jourUpper)) {
                return i;
            }
        }
        return -1;
    }
    
    public static String getCouleurType(String type) {
        if (type == null) {
            return "#94a3b8";
        }
        
        String typeUpper = type.toUpperCase();
        if (typeUpper.contains("COUR")) {
            return "#3b82f6";
        } else if ("TD".equals(typeUpper)) {
            return "#8b5cf6";
        } else if ("TP".equals(typeUpper)) {
            return "#22c55e";
        }
        return "#94a3b8";
    }
    
    public static String getAbreviationType(String type) {
        if (type == null) {
            return "Cour";
        }
        
        String typeUpper = type.toUpperCase();
        if (typeUpper.contains("COUR")) {
            return "Cour";
        } else if ("TD".equals(typeUpper)) {
            return "TD";
        } else if ("TP".equals(typeUpper)) {
            return "TP";
        }
        return typeUpper.length() > 3 ? typeUpper.substring(0, 3) : typeUpper;
    }
    
    public static String abregerTexte(String texte, int maxLength) {
        if (texte == null || texte.trim().isEmpty()) {
            return "";
        }
        texte = texte.trim();
        if (texte.length() <= maxLength) {
            return texte;
        }
        return texte.substring(0, maxLength - 3) + "...";
    }
}
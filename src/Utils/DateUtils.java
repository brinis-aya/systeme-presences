package Utils;

import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.HashMap;
import java.util.Map;

public class DateUtils {
    
    private static final Map<DayOfWeek, String> JOUR_FRANCAIS = new HashMap<>();
    
    static {
        JOUR_FRANCAIS.put(DayOfWeek.SUNDAY, "DIMANCHE");
        JOUR_FRANCAIS.put(DayOfWeek.MONDAY, "LUNDI");
        JOUR_FRANCAIS.put(DayOfWeek.TUESDAY, "MARDI");
        JOUR_FRANCAIS.put(DayOfWeek.WEDNESDAY, "MERCREDI");
        JOUR_FRANCAIS.put(DayOfWeek.THURSDAY, "JEUDI");
        JOUR_FRANCAIS.put(DayOfWeek.FRIDAY, "VENDREDI");
        JOUR_FRANCAIS.put(DayOfWeek.SATURDAY, "SAMEDI");
    }
    
    /**
     * Obtenir le jour actuel en français (format majuscules)
     * @return Le jour actuel (ex: "LUNDI", "MARDI", etc.)
     */
    public static String getJourActuel() {
        DayOfWeek jourSemaine = LocalDate.now().getDayOfWeek();
        return JOUR_FRANCAIS.getOrDefault(jourSemaine, "");
    }
    
    /**
     * Convertir un DayOfWeek en français
     * @param dayOfWeek Le jour de la semaine
     * @return Le jour en français
     */
    public static String convertirJourEnFrancais(DayOfWeek dayOfWeek) {
        return JOUR_FRANCAIS.getOrDefault(dayOfWeek, "");
    }
    
    /**
     * Convertir une heure au format String en LocalTime
     * @param heure Heure au format "8:00" ou "08:00"
     * @return LocalTime correspondant
     */
    public static LocalTime convertirHeure(String heure) {
        try {
            String[] parts = heure.split(":");
            int heures = Integer.parseInt(parts[0].trim());
            int minutes = parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 0;
            return LocalTime.of(heures, minutes);
        } catch (Exception e) {
            return LocalTime.MIDNIGHT;
        }
    }
    
    /**
     * Obtenir l'heure actuelle
     * @return L'heure actuelle
     */
    public static LocalTime getHeureActuelle() {
        return LocalTime.now();
    }
}
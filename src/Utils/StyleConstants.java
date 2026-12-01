package Utils;

public class StyleConstants {
    
    // Couleurs principales
    public static final String PRIMARY_COLOR = "#6366F1";
    public static final String PRIMARY_LIGHT = "#E0E7FF";
    public static final String SECONDARY_COLOR = "#101830";
    
    // Couleurs de fond
    public static final String BACKGROUND_COLOR = "#F8FAFC";
    public static final String CARD_COLOR = "#FFFFFF";
    
    // Couleurs de texte
    public static final String TEXT_PRIMARY = "#1E293B";
    public static final String TEXT_SECONDARY = "#64748B";
    
    // Couleurs de statut
    public static final String DANGER_COLOR = "#EF4444";
    public static final String DANGER_LIGHT = "#FEE2E2";
    public static final String SUCCESS_COLOR = "#10B981";
    public static final String SUCCESS_LIGHT = "#DCFCE7";
    public static final String INFO_COLOR = "#3B82F6";
    public static final String INFO_LIGHT = "#DBEAFE";
    public static final String WARNING_COLOR = "#F59E0B";
    public static final String WARNING_LIGHT = "#FEF3C7";
    
    // Alias pour compatibilité
    public static final String ERROR_COLOR = DANGER_COLOR;
    public static final String ERROR_LIGHT = DANGER_LIGHT;
    
    // Styles CSS réutilisables
    public static String getCardStyle() {
        return "-fx-background-color: " + CARD_COLOR + "; " +
               "-fx-background-radius: 8; " +
               "-fx-border-color: #E2E8F0; " +
               "-fx-border-radius: 8; " +
               "-fx-border-width: 1;";
    }
    
    public static String getButtonPrimaryStyle() {
        return "-fx-background-color: " + PRIMARY_COLOR + "; " +
               "-fx-background-radius: 6; " +
               "-fx-cursor: hand; " +
               "-fx-text-fill: white; " +
               "-fx-font-weight: 600; " +
               "-fx-padding: 8 16; " +
               "-fx-font-size: 12px;";
    }
    
    public static String getInputStyle() {
        return "-fx-background-color: white; " +
               "-fx-background-radius: 6; " +
               "-fx-border-color: #E2E8F0; " +
               "-fx-border-radius: 6; " +
               "-fx-border-width: 1; " +
               "-fx-font-size: 13px; " +
               "-fx-padding: 8 12;";
    }
    
    public static String getInputFocusStyle() {
        return "-fx-background-color: white; " +
               "-fx-background-radius: 6; " +
               "-fx-border-color: " + PRIMARY_COLOR + "; " +
               "-fx-border-radius: 6; " +
               "-fx-border-width: 1.5; " +
               "-fx-font-size: 13px; " +
               "-fx-padding: 8 12;";
    }
    
    public static String getStatusStylePresent() {
        return "-fx-font-weight: bold; " +
               "-fx-text-fill: " + SUCCESS_COLOR + "; " +
               "-fx-background-color: " + SUCCESS_LIGHT + "; " +
               "-fx-background-radius: 4; " +
               "-fx-padding: 2 6; " +
               "-fx-alignment: center;";
    }
    
    public static String getStatusStyleAbsent() {
        return "-fx-font-weight: bold; " +
               "-fx-text-fill: " + ERROR_COLOR + "; " +
               "-fx-background-color: " + ERROR_LIGHT + "; " +
               "-fx-background-radius: 4; " +
               "-fx-padding: 2 6; " +
               "-fx-alignment: center;";
    }
    
    public static String getStatusStyleDefault() {
        return "-fx-font-weight: bold; " +
               "-fx-text-fill: " + TEXT_SECONDARY + "; " +
               "-fx-background-color: #F1F5F9; " +
               "-fx-background-radius: 4; " +
               "-fx-padding: 2 6; " +
               "-fx-alignment: center;";
    }
}
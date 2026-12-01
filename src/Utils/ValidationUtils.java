// Utils/ValidationUtils.java
package Utils;

import java.security.MessageDigest;

public class ValidationUtils {
    
    public static boolean estChampsVide(String... champs) {
        for (String champ : champs) {
            if (champ == null || champ.trim().isEmpty()) {
                return true;
            }
        }
        return false;
    }
    
    public static boolean estEmailValide(String email) {
        if (email == null || email.isEmpty()) {
            return false;
        }
        String regex = "^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$";
        return email.matches(regex);
    }
    
    public static String hashPassword(String password) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] hash = md.digest(password.getBytes("UTF-8"));
            StringBuilder hexString = new StringBuilder();
            for (byte b : hash) {
                String hex = Integer.toHexString(0xff & b);
                if (hex.length() == 1) {
                    hexString.append('0');
                }
                hexString.append(hex);
            }
            return hexString.toString();
        } catch (Exception e) {
            System.err.println("Erreur lors du hashage: " + e.getMessage());
            return "";
        }
    }
    
    public static boolean verifierMotDePasse(String motDePasse, String hash) {
        String hashedInput = hashPassword(motDePasse);
        return hashedInput.equals(hash);
    }
}
package Model;

import java.util.HashMap;
import java.util.Map;

public class Statistiques {
    
    private int totalSeances;
    private int nombreMatieres;
    private double tauxPresenceGlobal;
    private int totalPresents;
    private int totalAbsents;
    private int totalPossible;
    
    // Statistiques par matière
    private Map<String, StatistiquesMatiere> statsByMatiere;
    
    public Statistiques() {
        this.statsByMatiere = new HashMap<>();
    }
    
    // Classe interne pour les statistiques par matière
    public static class StatistiquesMatiere {
        private String nomMatiere;
        private int totalSeances;
        private int totalPresent;
        private int totalAbsent;
        private int totalStudents;
        private double tauxPresence;
        
        public StatistiquesMatiere(String nomMatiere) {
            this.nomMatiere = nomMatiere;
        }
        
        // Getters et Setters
        public String getNomMatiere() {
            return nomMatiere;
        }
        
        public void setNomMatiere(String nomMatiere) {
            this.nomMatiere = nomMatiere;
        }
        
        public int getTotalSeances() {
            return totalSeances;
        }
        
        public void setTotalSeances(int totalSeances) {
            this.totalSeances = totalSeances;
        }
        
        public int getTotalPresent() {
            return totalPresent;
        }
        
        public void setTotalPresent(int totalPresent) {
            this.totalPresent = totalPresent;
        }
        
        public int getTotalAbsent() {
            return totalAbsent;
        }
        
        public void setTotalAbsent(int totalAbsent) {
            this.totalAbsent = totalAbsent;
        }
        
        public int getTotalStudents() {
            return totalStudents;
        }
        
        public void setTotalStudents(int totalStudents) {
            this.totalStudents = totalStudents;
        }
        
        public double getTauxPresence() {
            return tauxPresence;
        }
        
        public void setTauxPresence(double tauxPresence) {
            this.tauxPresence = tauxPresence;
        }
        
        public void calculerTauxPresence() {
            this.tauxPresence = totalStudents > 0 ? (totalPresent * 100.0 / totalStudents) : 0;
        }
    }
    
    // Getters et Setters
    public int getTotalSeances() {
        return totalSeances;
    }
    
    public void setTotalSeances(int totalSeances) {
        this.totalSeances = totalSeances;
    }
    
    public int getNombreMatieres() {
        return nombreMatieres;
    }
    
    public void setNombreMatieres(int nombreMatieres) {
        this.nombreMatieres = nombreMatieres;
    }
    
    public double getTauxPresenceGlobal() {
        return tauxPresenceGlobal;
    }
    
    public void setTauxPresenceGlobal(double tauxPresenceGlobal) {
        this.tauxPresenceGlobal = tauxPresenceGlobal;
    }
    
    public int getTotalPresents() {
        return totalPresents;
    }
    
    public void setTotalPresents(int totalPresents) {
        this.totalPresents = totalPresents;
    }
    
    public int getTotalAbsents() {
        return totalAbsents;
    }
    
    public void setTotalAbsents(int totalAbsents) {
        this.totalAbsents = totalAbsents;
    }
    
    public int getTotalPossible() {
        return totalPossible;
    }
    
    public void setTotalPossible(int totalPossible) {
        this.totalPossible = totalPossible;
    }
    
    public Map<String, StatistiquesMatiere> getStatsByMatiere() {
        return statsByMatiere;
    }
    
    public void setStatsByMatiere(Map<String, StatistiquesMatiere> statsByMatiere) {
        this.statsByMatiere = statsByMatiere;
    }
    
    public void calculerTauxPresenceGlobal() {
        this.tauxPresenceGlobal = totalPossible > 0 ? (totalPresents * 100.0 / totalPossible) : 0;
    }
}
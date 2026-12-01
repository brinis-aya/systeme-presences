// Model/Liste.java
package Model;

public class Liste {
    
    private String idListe;
    private String nomListe;
    private int nombreEtudiants;
    
    // Constructeur vide
    public Liste() {
    }
    
    // Constructeur avec paramètres
    public Liste(String idListe, String nomListe) {
        this.idListe = idListe;
        this.nomListe = nomListe;
    }
    
    // Constructeur complet
    public Liste(String idListe, String nomListe, int nombreEtudiants) {
        this.idListe = idListe;
        this.nomListe = nomListe;
        this.nombreEtudiants = nombreEtudiants;
    }
    
    // Getters et Setters
    public String getIdListe() {
        return idListe;
    }
    
    public void setIdListe(String idListe) {
        this.idListe = idListe;
    }
    
    public String getNomListe() {
        return nomListe;
    }
    
    public void setNomListe(String nomListe) {
        this.nomListe = nomListe;
    }
    
    public int getNombreEtudiants() {
        return nombreEtudiants;
    }
    
    public void setNombreEtudiants(int nombreEtudiants) {
        this.nombreEtudiants = nombreEtudiants;
    }
    
    @Override
    public String toString() {
        return "Liste{" +
               "idListe='" + idListe + '\'' +
               ", nomListe='" + nomListe + '\'' +
               ", nombreEtudiants=" + nombreEtudiants +
               '}';
    }
}
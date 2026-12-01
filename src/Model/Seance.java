// Model/Seance.java
package Model;

public class Seance {
    
    private String rid;
    private String jour;
    private String heureDebut;
    private String heureFin;
    private String typeSeance;
    private String matiere;
    private String salle;
    private String niveau;
    private String specialite;
    
    // Constructeur vide
    public Seance() {
    }
    
    // Constructeur complet
    public Seance(String rid, String jour, String heureDebut, String heureFin, 
                  String typeSeance, String matiere, String salle, 
                  String niveau, String specialite) {
        this.rid = rid;
        this.jour = jour;
        this.heureDebut = heureDebut;
        this.heureFin = heureFin;
        this.typeSeance = typeSeance;
        this.matiere = matiere;
        this.salle = salle;
        this.niveau = niveau;
        this.specialite = specialite;
    }
    
    // Getters et Setters
    public String getRid() {
        return rid;
    }
    
    public void setRid(String rid) {
        this.rid = rid;
    }
    
    public String getJour() {
        return jour;
    }
    
    public void setJour(String jour) {
        this.jour = jour;
    }
    
    public String getHeureDebut() {
        return heureDebut;
    }
    
    public void setHeureDebut(String heureDebut) {
        this.heureDebut = heureDebut;
    }
    
    public String getHeureFin() {
        return heureFin;
    }
    
    public void setHeureFin(String heureFin) {
        this.heureFin = heureFin;
    }
    
    public String getTypeSeance() {
        return typeSeance;
    }
    
    public void setTypeSeance(String typeSeance) {
        this.typeSeance = typeSeance;
    }
    
    public String getMatiere() {
        return matiere;
    }
    
    public void setMatiere(String matiere) {
        this.matiere = matiere;
    }
    
    public String getSalle() {
        return salle;
    }
    
    public void setSalle(String salle) {
        this.salle = salle;
    }
    
    public String getNiveau() {
        return niveau;
    }
    
    public void setNiveau(String niveau) {
        this.niveau = niveau;
    }
    
    public String getSpecialite() {
        return specialite;
    }
    
    public void setSpecialite(String specialite) {
        this.specialite = specialite;
    }
    
    /**
     * Vérifier si la séance est valide
     */
    public boolean isValid() {
        return rid != null && !rid.isEmpty() && 
               jour != null && !jour.isEmpty() && 
               heureDebut != null && !heureDebut.isEmpty();
    }
    
    /**
     * Obtenir l'horaire complet
     */
    public String getHoraire() {
        return heureDebut + " - " + heureFin;
    }
    
    @Override
    public String toString() {
        return "Seance{" +
               "rid='" + rid + '\'' +
               ", jour='" + jour + '\'' +
               ", heureDebut='" + heureDebut + '\'' +
               ", heureFin='" + heureFin + '\'' +
               ", typeSeance='" + typeSeance + '\'' +
               ", matiere='" + matiere + '\'' +
               ", salle='" + salle + '\'' +
               '}';
    }
}
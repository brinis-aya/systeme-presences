package Model;

import java.util.Map;

public class Rapport {
    private String idRapport;
    private String date;
    private String statutRapport;
    private String nomRapport;
    private Map<String, String> presences;
    private String matiereRid;
    private String seanceRid;
    private String listeRid;
    
    // Constructeur avec nomRapport
    public Rapport(String idRapport, String date, String statutRapport, Map<String, String> presences) {
        this.idRapport = idRapport;
        this.date = date;
        this.statutRapport = statutRapport;
        this.presences = presences;
        this.nomRapport = "Rapport du " + date; // Nom par défaut
    }
    
    // Constructeur complet
    public Rapport(String idRapport, String date, String statutRapport, Map<String, String> presences,
                  String nomRapport, String matiereRid, String seanceRid, String listeRid) {
        this.idRapport = idRapport;
        this.date = date;
        this.statutRapport = statutRapport;
        this.presences = presences;
        this.nomRapport = nomRapport != null ? nomRapport : "Rapport du " + date;
        this.matiereRid = matiereRid;
        this.seanceRid = seanceRid;
        this.listeRid = listeRid;
    }
    
    // Getters et Setters
    public String getIdRapport() {
        return idRapport;
    }
    
    public void setIdRapport(String idRapport) {
        this.idRapport = idRapport;
    }
    
    public String getDate() {
        return date;
    }
    
    public void setDate(String date) {
        this.date = date;
    }
    
    public String getStatutRapport() {
        return statutRapport;
    }
    
    public void setStatutRapport(String statutRapport) {
        this.statutRapport = statutRapport;
    }
    
    public String getNomRapport() {
        return nomRapport != null ? nomRapport : "Rapport du " + date;
    }
    
    public void setNomRapport(String nomRapport) {
        this.nomRapport = nomRapport;
    }
    
    public Map<String, String> getPresences() {
        return presences;
    }
    
    public void setPresences(Map<String, String> presences) {
        this.presences = presences;
    }
    
    public String getMatiereRid() {
        return matiereRid;
    }
    
    public void setMatiereRid(String matiereRid) {
        this.matiereRid = matiereRid;
    }
    
    public String getSeanceRid() {
        return seanceRid;
    }
    
    public void setSeanceRid(String seanceRid) {
        this.seanceRid = seanceRid;
    }
    
    public String getListeRid() {
        return listeRid;
    }
    
    public void setListeRid(String listeRid) {
        this.listeRid = listeRid;
    }
}
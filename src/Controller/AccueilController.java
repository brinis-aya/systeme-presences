package Controller;

import DAO.ISeanceDAO;
import DAO.SeanceDAO;
import Utils.DateUtils;

import java.util.Map;

public class AccueilController {
    
    private final ISeanceDAO seanceDAO;
    
    public AccueilController() {
        this.seanceDAO = new SeanceDAO();
    }
    
    public Map<String, Integer> getStatistiquesEnseignant(String emailEnseignant) {
        return seanceDAO.getStatistiquesParEnseignant(emailEnseignant);
    }
    
    public int getSeancesAujourdhui(String emailEnseignant) {
        String jourActuel = DateUtils.getJourActuel();
        return seanceDAO.compterSeancesParJour(emailEnseignant, jourActuel);
    }
}
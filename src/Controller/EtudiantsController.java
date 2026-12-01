// Controller/EtudiantsController.java
package Controller;

import DAO.IListeDAO;
import DAO.ListeDAO;
import Model.Liste;
import Model.Seance;

import java.util.*;
import java.util.stream.Collectors;

public class EtudiantsController {
    
    private IListeDAO listeDAO;
    
    public EtudiantsController() {
        this.listeDAO = new ListeDAO();
    }
    
    /**
     * Obtenir toutes les listes d'un enseignant
     * @param idEnseignant ID de l'enseignant
     * @return Liste des listes
     */
    public List<Liste> getToutesLesListes(int idEnseignant) {
        return listeDAO.getListesParEnseignant(idEnseignant);
    }
    
    /**
     * Filtrer les listes par nom
     * @param listes Liste complète
     * @param recherche Texte de recherche
     * @return Listes filtrées
     */
    public List<Liste> filtrerListes(List<Liste> listes, String recherche) {
        if (recherche == null || recherche.trim().isEmpty()) {
            return listes;
        }
        
        String rechercheMinuscule = recherche.toLowerCase();
        return listes.stream()
            .filter(liste -> liste.getNomListe().toLowerCase().contains(rechercheMinuscule))
            .collect(Collectors.toList());
    }
    
    /**
     * Obtenir les séances d'une liste
     * @param idEnseignant ID de l'enseignant
     * @param idListe ID de la liste
     * @return Liste des séances
     */
    public List<Seance> getSeancesDeLaListe(int idEnseignant, String idListe) {
        return listeDAO.getSeancesParListe(idEnseignant, idListe);
    }
    
    /**
     * Grouper les séances par matière
     * @param seances Liste des séances
     * @return Map avec la clé matière et la liste des séances
     */
    public Map<String, List<Seance>> grouperSeancesParMatiere(List<Seance> seances) {
        Map<String, List<Seance>> seancesParMatiere = new LinkedHashMap<>();
        
        for (Seance seance : seances) {
            String matiere = seance.getMatiere();
            seancesParMatiere.computeIfAbsent(matiere, k -> new ArrayList<>()).add(seance);
        }
        
        return seancesParMatiere;
    }
    
    /**
     * Obtenir la première séance d'une liste (s'il n'y a qu'une seule matière)
     * @param seances Liste des séances
     * @return La première séance ou null
     */
    public Seance getPremiereSeance(List<Seance> seances) {
        if (seances == null || seances.isEmpty()) {
            return null;
        }
        return seances.get(0);
    }
    
    /**
     * Vérifier si une liste contient plusieurs matières
     * @param seances Liste des séances
     * @return true si plusieurs matières
     */
    public boolean contientPlusieursMatieres(List<Seance> seances) {
        Set<String> matieres = new HashSet<>();
        for (Seance seance : seances) {
            matieres.add(seance.getMatiere());
        }
        return matieres.size() > 1;
    }
}
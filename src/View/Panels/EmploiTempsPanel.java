// View/Panels/EmploiTempsPanel.java
package View.Panels;

import Controller.EmploiDuTempsController;
import Model.Seance;
import Utils.DatabaseManager;
import Utils.EmploiDuTempsUtils;
import Utils.StyleConstants;
import View.Dialogs.ListeEtudiantsDialog;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;

import java.time.LocalTime;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.TextStyle;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.logging.Level;
import java.util.logging.Logger;

public class EmploiTempsPanel extends VBox {
    
    private static final Logger LOGGER = Logger.getLogger(EmploiTempsPanel.class.getName());
    
    private EmploiDuTempsController controller;
    private String emailEnseignant;
    private GridPane emploiGrid;
    private VBox[][] cellules;
    
    public EmploiTempsPanel(String emailEnseignant) {
        this.controller = new EmploiDuTempsController();
        this.emailEnseignant = emailEnseignant;
        initUI();
        chargerEmploiDuTemps();
    }
    
    private void initUI() {
        setSpacing(10);
        setPadding(new Insets(10));
        setStyle("-fx-background-color: " + StyleConstants.BACKGROUND_COLOR + ";");
    }
    
    private void rafraichirEmploi() {
        getChildren().clear();
        initUI();
        chargerEmploiDuTemps();
    }
    
    private void chargerEmploiDuTemps() {
        try {
            LOGGER.info("Chargement de l'emploi du temps pour: " + emailEnseignant);
            
            // Créer la grille
            emploiGrid = creerGrille();
            cellules = initialiserCellules();
            
            // Charger les séances depuis le contrôleur
            List<Seance> seances = controller.getToutesSeances(emailEnseignant);
            int countSeances = remplirSeances(seances);
            
            LOGGER.info("Total séances chargées: " + countSeances);
            
            // Afficher le résultat
            afficherResultat(countSeances);
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors du chargement de l'emploi du temps", e);
            afficherErreur(e);
        }
    }
    
    private GridPane creerGrille() {
        GridPane grid = new GridPane();
        grid.setHgap(1);
        grid.setVgap(1);
        grid.setStyle("-fx-background-color: #cbd5e1; -fx-border-radius: 8; " +
                     "-fx-border-color: #e2e8f0; -fx-border-width: 1;");
        
        ajouterEnTetes(grid);
        return grid;
    }
    
    private void ajouterEnTetes(GridPane grid) {
        // Cellule vide en haut à gauche
        VBox emptyCorner = new VBox();
        emptyCorner.setPrefSize(EmploiDuTempsUtils.HEADER_HEURE_WIDTH, 50);
        emptyCorner.setStyle("-fx-background-color: #f1f5f9; -fx-border-color: #cbd5e1; -fx-border-width: 0.5;");
        grid.add(emptyCorner, 0, 0);
        
        // En-têtes des jours (colonnes)
        for (int i = 0; i < EmploiDuTempsUtils.JOURS_COMPACT.length; i++) {
            VBox jourHeader = creerHeaderJour(EmploiDuTempsUtils.JOURS_COMPACT[i]);
            grid.add(jourHeader, i + 1, 0);
        }
        
        // En-têtes des heures (lignes)
        for (int i = 0; i < EmploiDuTempsUtils.CRENEAUX_COMPACT.length; i++) {
            boolean isPause = (i == EmploiDuTempsUtils.PAUSE_INDEX);
            VBox heureHeader = creerHeaderHeure(EmploiDuTempsUtils.CRENEAUX_COMPACT[i], isPause);
            grid.add(heureHeader, 0, i + 1);
        }
    }
    
    private VBox creerHeaderJour(String jour) {
        VBox header = new VBox();
        header.setAlignment(Pos.CENTER);
        header.setPadding(new Insets(10, 8, 10, 8));
        header.setStyle("-fx-background-color: #f1f5f9; -fx-border-color: #cbd5e1; -fx-border-width: 0.5;");
        header.setPrefWidth(EmploiDuTempsUtils.CELL_WIDTH);
        header.setMinWidth(EmploiDuTempsUtils.CELL_WIDTH);
        header.setMaxWidth(EmploiDuTempsUtils.CELL_WIDTH);
        
        Label lblJour = new Label(jour);
        lblJour.setStyle("-fx-font-size: 12px; -fx-font-weight: bold; " +
                        "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        header.getChildren().add(lblJour);
        return header;
    }
    
    private VBox creerHeaderHeure(String creneau, boolean isPause) {
        VBox header = new VBox();
        header.setAlignment(Pos.CENTER);
        header.setPadding(new Insets(8));
        header.setStyle("-fx-background-color: #f1f5f9; -fx-border-color: #cbd5e1; -fx-border-width: 0.5;");
        header.setPrefHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        header.setMinHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        header.setMaxHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        header.setPrefWidth(EmploiDuTempsUtils.HEADER_HEURE_WIDTH);
        header.setMaxWidth(EmploiDuTempsUtils.HEADER_HEURE_WIDTH);
        
        Label lblHeure = new Label(creneau);
        lblHeure.setStyle("-fx-font-size: 12px; -fx-font-weight: bold; " +
                         "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        lblHeure.setWrapText(true);
        lblHeure.setAlignment(Pos.CENTER);
        
        header.getChildren().add(lblHeure);
        
        if (isPause) {
            Label lblPause = new Label("(Pause)");
            lblPause.setStyle("-fx-font-size: 10px; -fx-text-fill: " + StyleConstants.DANGER_COLOR + ";");
            header.getChildren().add(lblPause);
        }
        
        return header;
    }
    
    private VBox[][] initialiserCellules() {
        VBox[][] cells = new VBox[EmploiDuTempsUtils.JOURS_COMPACT.length]
                                 [EmploiDuTempsUtils.CRENEAUX_COMPACT.length];
        
        for (int j = 0; j < EmploiDuTempsUtils.JOURS_COMPACT.length; j++) {
            for (int i = 0; i < EmploiDuTempsUtils.CRENEAUX_COMPACT.length; i++) {
                boolean isPause = (i == EmploiDuTempsUtils.PAUSE_INDEX);
                VBox cellule = creerCellule(isPause);
                emploiGrid.add(cellule, j + 1, i + 1);
                cells[j][i] = cellule;
            }
        }
        
        return cells;
    }
    
    private VBox creerCellule(boolean isPause) {
        VBox cellule = new VBox();
        cellule.setAlignment(Pos.TOP_CENTER);
        cellule.setPadding(new Insets(5));
        cellule.setMinHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        cellule.setPrefHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        cellule.setMaxHeight(EmploiDuTempsUtils.CELL_HEIGHT);
        cellule.setPrefWidth(EmploiDuTempsUtils.CELL_WIDTH);
        cellule.setMinWidth(EmploiDuTempsUtils.CELL_WIDTH);
        cellule.setMaxWidth(EmploiDuTempsUtils.CELL_WIDTH);
        
        String bgColor = isPause ? "#fef2f2" : StyleConstants.CARD_COLOR;
        cellule.setStyle("-fx-background-color: " + bgColor + "; " +
                        "-fx-border-color: #cbd5e1; -fx-border-width: 0.5;");
        
        return cellule;
    }
    
    private int remplirSeances(List<Seance> seances) {
        int count = 0;
        
        for (Seance seance : seances) {
            if (seance.isValid()) {
                LOGGER.fine("Séance chargée: " + seance.getRid() + " - " + seance.getJour() + 
                           " " + seance.getHeureDebut() + " - " + seance.getMatiere());
                
                if (ajouterSeanceALaGrille(seance)) {
                    count++;
                }
            }
        }
        
        return count;
    }
    
    private boolean ajouterSeanceALaGrille(Seance seance) {
        // Trouver le créneau et le jour
        int creneauIndex = EmploiDuTempsUtils.trouverCreneauIndex(seance.getHeureDebut());
        if (creneauIndex == -1) {
            creneauIndex = EmploiDuTempsUtils.trouverCreneauIndex(seance.getHeureFin());
        }
        
        int jourIndex = EmploiDuTempsUtils.trouverJourIndex(seance.getJour());
        
        // Vérifier la validité
        if (jourIndex < 0 || jourIndex >= EmploiDuTempsUtils.JOURS_COMPACT.length || 
            creneauIndex < 0 || creneauIndex >= EmploiDuTempsUtils.CRENEAUX_COMPACT.length) {
            LOGGER.warning("Indices invalides - Jour: " + seance.getJour() + 
                          " (index: " + jourIndex + "), Heure: " + seance.getHeureDebut() + 
                          " (index: " + creneauIndex + ")");
            return false;
        }
        
        VBox cellule = cellules[jourIndex][creneauIndex];
        
        // Vérifier les conflits
        if (!cellule.getChildren().isEmpty()) {
            LOGGER.warning("Conflit de séance détecté: " + seance.getJour() + " " + 
                          EmploiDuTempsUtils.CRENEAUX_COMPACT[creneauIndex] + 
                          " - " + seance.getMatiere());
            cellule.setStyle(cellule.getStyle() + " -fx-background-color: #fff7ed;");
        }
        
        // Créer et ajouter la carte de séance
        VBox seanceCard = creerSeanceCard(seance);
        cellule.getChildren().add(seanceCard);
        
        return true;
    }
    
    private VBox creerSeanceCard(Seance seance) {
        VBox carte = new VBox(4);
        carte.setPadding(new Insets(6));
        carte.setAlignment(Pos.TOP_CENTER);
        
        String couleur = EmploiDuTempsUtils.getCouleurType(seance.getTypeSeance());
        String baseStyle = "-fx-background-color: " + couleur + "; " +
                          "-fx-background-radius: 4; -fx-border-radius: 4; " +
                          "-fx-cursor: hand; -fx-padding: 6;";
        
        carte.setStyle(baseStyle);
        
        // Effet hover
        carte.setOnMouseEntered(e -> {
            carte.setStyle(baseStyle + " -fx-effect: dropshadow(gaussian, rgba(0,0,0,0.2), 4, 0, 0, 1);");
        });
        
        carte.setOnMouseExited(e -> {
            carte.setStyle(baseStyle);
        });
        
        // Action au clic
        carte.setOnMouseClicked(e -> {
            ouvrirListeEtudiants(seance);
        });
        
        // Contenu de la carte
        String typeAbbrev = EmploiDuTempsUtils.getAbreviationType(seance.getTypeSeance());
        String matiereAbrev = EmploiDuTempsUtils.abregerTexte(seance.getMatiere(), 15);
        
        Label lblType = new Label(typeAbbrev + " " + matiereAbrev);
        lblType.setStyle("-fx-font-size: 11px; -fx-text-fill: white; -fx-font-weight: bold;");
        
        Label lblSalle = new Label("🏢 " + seance.getSalle());
        lblSalle.setStyle("-fx-font-size: 9px; -fx-text-fill: white;");
        
        carte.getChildren().addAll(lblType, lblSalle);
        
        // Ajouter niveau/spécialité si disponible
        if (!seance.getNiveau().isEmpty() || !seance.getSpecialite().isEmpty()) {
            String niveauInfo = EmploiDuTempsUtils.abregerTexte(
                seance.getNiveau() + " " + seance.getSpecialite(), 14
            );
            if (!niveauInfo.trim().isEmpty()) {
                Label lblNiveau = new Label("🎓 " + niveauInfo);
                lblNiveau.setStyle("-fx-font-size: 8px; -fx-text-fill: white;");
                carte.getChildren().add(lblNiveau);
            }
        }
        
        // Tooltip
        Tooltip tooltip = new Tooltip(construireTooltipText(seance));
        tooltip.setStyle("-fx-font-size: 12px;");
        Tooltip.install(carte, tooltip);
        
        return carte;
    }
    
    private String construireTooltipText(Seance seance) {
        StringBuilder sb = new StringBuilder();
        sb.append("📚 ").append(seance.getMatiere()).append("\n");
        sb.append("🏫 ").append(seance.getSalle()).append("\n");
        sb.append("⏰ ").append(seance.getHoraire()).append("\n");
        sb.append("📋 ").append(seance.getTypeSeance()).append("\n");
        
        if (!seance.getNiveau().isEmpty()) {
            sb.append("🎓 ").append(seance.getNiveau());
            if (!seance.getSpecialite().isEmpty()) {
                sb.append(" - ").append(seance.getSpecialite());
            }
            sb.append("\n");
        }
        
        sb.append("\nCliquez pour voir la liste des étudiants");
        return sb.toString();
    }
    
    private void afficherResultat(int countSeances) {
        if (countSeances == 0) {
            afficherEmploiVide();
        } else {
            afficherGrille();
        }
    }
    
    private void afficherEmploiVide() {
        VBox emptyBox = new VBox(15);
        emptyBox.setAlignment(Pos.CENTER);
        emptyBox.setPadding(new Insets(30));
        emptyBox.setStyle("-fx-background-color: " + StyleConstants.CARD_COLOR + "; " +
                         "-fx-border-radius: 8; -fx-border-color: #e2e8f0; -fx-border-width: 1;");
        
        Label lblVide = new Label("📅 Aucune séance programmée");
        lblVide.setStyle("-fx-font-size: 16px; " +
                        "-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + "; " +
                        "-fx-font-weight: 600;");
        
        emptyBox.getChildren().add(lblVide);
        getChildren().add(emptyBox);
    }
    
    private void afficherGrille() {
        VBox container = new VBox(10);
        container.setPadding(new Insets(5, 0, 0, 0));
        
        double hauteurTotale = 50 + 
                             (EmploiDuTempsUtils.CRENEAUX_COMPACT.length * EmploiDuTempsUtils.CELL_HEIGHT) + 
                             (EmploiDuTempsUtils.CRENEAUX_COMPACT.length * 1) + 50;
        
        double largeurTotale = EmploiDuTempsUtils.HEADER_HEURE_WIDTH + 
                              (EmploiDuTempsUtils.JOURS_COMPACT.length * EmploiDuTempsUtils.CELL_WIDTH) + 
                              (EmploiDuTempsUtils.JOURS_COMPACT.length * 1) + 50;
        
        emploiGrid.setMaxSize(largeurTotale, hauteurTotale);
        emploiGrid.setPrefSize(largeurTotale, hauteurTotale);
        
        container.getChildren().add(emploiGrid);
        
        // Ajouter la légende
        HBox legende = creerLegende();
        container.getChildren().add(legende);
        
        getChildren().add(container);
    }
    
    private HBox creerLegende() {
        HBox legende = new HBox(15);
        legende.setPadding(new Insets(10, 0, 0, 0));
        legende.setAlignment(Pos.CENTER);
        
        String[] types = {"COURS", "TD", "TP", "AUTRE"};
        String[] couleurs = {"#3b82f6", "#8b5cf6", "#22c55e", "#94a3b8"};
        
        for (int i = 0; i < types.length; i++) {
            HBox item = new HBox(5);
            item.setAlignment(Pos.CENTER);
            
            Label carre = new Label("■");
            carre.setStyle("-fx-font-size: 14px; -fx-text-fill: " + couleurs[i] + ";");
            
            Label texte = new Label(types[i]);
            texte.setStyle("-fx-font-size: 12px; " +
                          "-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
            
            item.getChildren().addAll(carre, texte);
            legende.getChildren().add(item);
        }
        
        return legende;
    }
    
    private void afficherErreur(Exception e) {
        VBox errorBox = new VBox(10);
        errorBox.setPadding(new Insets(20));
        errorBox.setAlignment(Pos.CENTER);
        errorBox.setStyle("-fx-background-color: " + StyleConstants.DANGER_LIGHT + "; " +
                         "-fx-border-radius: 8; " +
                         "-fx-border-color: " + StyleConstants.DANGER_COLOR + "; " +
                         "-fx-border-width: 1;");
        
        Label lblErreur = new Label("❌ Erreur lors du chargement");
        lblErreur.setStyle("-fx-text-fill: #dc2626; -fx-font-weight: bold; -fx-font-size: 14px;");
        
        Button btnRetry = new Button("Réessayer");
        btnRetry.setStyle("-fx-background-color: " + StyleConstants.DANGER_COLOR + "; " +
                         "-fx-text-fill: white; -fx-padding: 5 15; " +
                         "-fx-background-radius: 4; -fx-cursor: hand; -fx-font-size: 12px;");
        btnRetry.setOnAction(ev -> rafraichirEmploi());
        
        errorBox.getChildren().addAll(lblErreur, btnRetry);
        getChildren().add(errorBox);
    }
    
    private void ouvrirListeEtudiants(Seance seance) {
        try {
            // Vérifier si la séance est en cours (selon la logique existante)
            // OU si elle est dans sa plage horaire complète (nouvelle logique)
            boolean seanceValide = controller.estSeanceEnCours(seance) || 
                                 estDansPlageHoraireComplete(seance);
            
            if (!seanceValide) {
                boolean confirmer = demanderConfirmationSeancePassee(seance);
                if (!confirmer) {
                    return;
                }
            }
            
            // Obtenir la session de base de données depuis DatabaseManager
            ODatabaseSession db = DatabaseManager.getInstance().getSession();
            
            // Ouvrir le dialogue avec les informations de la séance
            ListeEtudiantsDialog dialog = new ListeEtudiantsDialog(
                db,                        // ODatabaseSession
                seance.getRid(),           // seanceRid (corrigé)
                seance.getMatiere(),       // matiere
                seance.getTypeSeance(),    // typeSeance
                seance.getJour(),          // jour
                seance.getHoraire(),       // horaire
                seance.getSalle(),         // salle
                seance.getNiveau(),        // niveau
                seance.getSpecialite(),    // specialite
                ListeEtudiantsDialog.Mode.SAISIE  // Mode saisie
            );
            dialog.show();
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur ouverture liste étudiants", e);
            
            Alert alert = new Alert(Alert.AlertType.ERROR);
            alert.setTitle("Erreur");
            alert.setHeaderText("Impossible d'ouvrir la liste des étudiants");
            alert.setContentText(e.getMessage());
            alert.showAndWait();
        }
    }
    
    /**
     * Vérifie si la séance est dans sa plage horaire complète (de début à fin)
     * Par exemple: pour une séance de 11h à 12h30, si l'heure actuelle est 11h30,
     * cette méthode retournera true.
     */
    private boolean estDansPlageHoraireComplete(Seance seance) {
        try {
            // Vérifier si c'est le bon jour
            String jourActuel = LocalDate.now().getDayOfWeek().getDisplayName(
                TextStyle.FULL, Locale.FRENCH).toUpperCase();
            
            if (!jourActuel.equals(seance.getJour().toUpperCase())) {
                return false;
            }
            
            // Vérifier si l'heure actuelle est entre heureDebut et heureFin
            LocalTime maintenant = LocalTime.now();
            LocalTime debut = LocalTime.parse(seance.getHeureDebut());
            LocalTime fin = LocalTime.parse(seance.getHeureFin());
            
            // L'heure actuelle doit être >= heureDebut et <= heureFin
            return !maintenant.isBefore(debut) && !maintenant.isAfter(fin);
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors de la vérification de la plage horaire", e);
            return false;
        }
    }
    
    private boolean demanderConfirmationSeancePassee(Seance seance) {
        Alert confirmation = new Alert(Alert.AlertType.CONFIRMATION);
        confirmation.setTitle("Séance non en cours");
        
        // Message détaillé avec les heures
        String message = "Cette séance n'est pas en cours actuellement.\n\n" +
                        "📅 Jour: " + seance.getJour() + "\n" +
                        "⏰ Plage horaire: " + seance.getHeureDebut() + " - " + seance.getHeureFin() + "\n\n" +
                        "Voulez-vous quand même accéder à la liste des étudiants ?";
        
        confirmation.setHeaderText("⚠️ Accès à une séance hors horaire");
        confirmation.setContentText(message);
        
        ButtonType btnOui = new ButtonType("Oui, afficher la liste", ButtonBar.ButtonData.YES);
        ButtonType btnNon = new ButtonType("Non, annuler", ButtonBar.ButtonData.CANCEL_CLOSE);
        confirmation.getButtonTypes().setAll(btnOui, btnNon);
        
        DialogPane dialogPane = confirmation.getDialogPane();
        dialogPane.setStyle("-fx-font-size: 13px;");
        
        Optional<ButtonType> result = confirmation.showAndWait();
        return result.isPresent() && result.get() == btnOui;
    }
}
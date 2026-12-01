// View/Panels/AccueilPanel.java
package View.Panels;

import Controller.AccueilController;
import Utils.StyleConstants;
import javafx.geometry.Insets;
import javafx.scene.control.Label;
import javafx.scene.layout.*;

import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

public class AccueilPanel extends VBox {
    
    private static final Logger LOGGER = Logger.getLogger(AccueilPanel.class.getName());
    
    private AccueilController controller;
    private String emailEnseignant;
    private String nomEnseignant;
    private String prenomEnseignant;
    
    public AccueilPanel(String emailEnseignant, String nomEnseignant, String prenomEnseignant) {
        this.controller = new AccueilController();
        this.emailEnseignant = emailEnseignant;
        this.nomEnseignant = nomEnseignant;
        this.prenomEnseignant = prenomEnseignant;
        
        initUI();
    }
    
    private void initUI() {
        setSpacing(25);
        setPadding(new Insets(20));
        setStyle("-fx-background-color: " + StyleConstants.BACKGROUND_COLOR + ";");
        
        // En-tête avec message de bienvenue
        VBox welcomeBox = creerEnTete();
        
        try {
            // Obtenir les statistiques depuis le contrôleur
            Map<String, Integer> stats = controller.getStatistiquesEnseignant(emailEnseignant);
            
            // Cartes de statistiques principales
            HBox mainStatsBox = creerCartesStatistiques(stats);
            
            getChildren().addAll(welcomeBox, mainStatsBox);
            
            // Ajouter la section des séances d'aujourd'hui
            ajouterSeancesAujourdhui();
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors du chargement des statistiques", e);
            getChildren().add(creerMessageErreur("Erreur lors du chargement des statistiques"));
        }
    }
    
    /**
     * Créer l'en-tête avec le message de bienvenue
     */
    private VBox creerEnTete() {
        VBox welcomeBox = new VBox(10);
        
        Label lblWelcome = new Label("Bonjour, " + prenomEnseignant + " " + nomEnseignant + " 👋");
        lblWelcome.setStyle("-fx-font-size: 28px; -fx-font-weight: bold; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        Label lblSubtitle = new Label("Voici un aperçu de vos activités");
        lblSubtitle.setStyle("-fx-font-size: 14px; " +
                            "-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        
        welcomeBox.getChildren().addAll(lblWelcome, lblSubtitle);
        return welcomeBox;
    }
    
    /**
     * Créer les cartes de statistiques principales
     */
    private HBox creerCartesStatistiques(Map<String, Integer> stats) {
        HBox mainStatsBox = new HBox(20);
        mainStatsBox.setPadding(new Insets(20, 0, 20, 0));
        
        int totalSeances = stats.getOrDefault("totalSeances", 0);
        int totalCours = stats.getOrDefault("COUR", 0);
        int totalTD = stats.getOrDefault("TD", 0);
        int totalTP = stats.getOrDefault("TP", 0);
        
        VBox totalSeancesCard = creerCarteStat("📚", "Séances totales", 
                                               String.valueOf(totalSeances), 
                                               StyleConstants.INFO_COLOR);
        VBox coursCard = creerCarteStat("🎓", "Cours", 
                                       String.valueOf(totalCours), 
                                       "#8b5cf6");
        VBox tdCard = creerCarteStat("📖", "TD", 
                                    String.valueOf(totalTD), 
                                    StyleConstants.SUCCESS_COLOR);
        VBox tpCard = creerCarteStat("🔬", "TP", 
                                    String.valueOf(totalTP), 
                                    StyleConstants.WARNING_COLOR);
        
        mainStatsBox.getChildren().addAll(totalSeancesCard, coursCard, tdCard, tpCard);
        return mainStatsBox;
    }
    
    /**
     * Ajouter la section des séances d'aujourd'hui
     */
    private void ajouterSeancesAujourdhui() {
        try {
            int seancesAujourdhui = controller.getSeancesAujourdhui(emailEnseignant);
            
            if (seancesAujourdhui > 0) {
                HBox todayBox = creerCarteSeancesAujourdhui(seancesAujourdhui);
                getChildren().add(todayBox);
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors du chargement des séances du jour", e);
        }
    }
    
    /**
     * Créer la carte des séances d'aujourd'hui
     */
    private HBox creerCarteSeancesAujourdhui(int nombreSeances) {
        HBox todayBox = new HBox(10);
        todayBox.setPadding(new Insets(15));
        todayBox.setStyle("-fx-background-color: #e0f2fe; -fx-background-radius: 8; " +
                         "-fx-border-color: #0ea5e9; -fx-border-width: 1; -fx-border-radius: 8;");
        
        Label lblTodayIcon = new Label("📅");
        lblTodayIcon.setStyle("-fx-font-size: 24px;");
        
        VBox todayText = new VBox(5);
        Label lblTodayTitle = new Label("Séances aujourd'hui");
        lblTodayTitle.setStyle("-fx-font-size: 14px; -fx-font-weight: bold; -fx-text-fill: #0369a1;");
        
        Label lblTodayCount = new Label("Vous avez " + nombreSeances + " séance(s) aujourd'hui");
        lblTodayCount.setStyle("-fx-font-size: 13px; -fx-text-fill: #0c4a6e;");
        
        todayText.getChildren().addAll(lblTodayTitle, lblTodayCount);
        todayBox.getChildren().addAll(lblTodayIcon, todayText);
        
        return todayBox;
    }
    
    /**
     * Créer une carte de statistique
     */
    private VBox creerCarteStat(String icone, String titre, String valeur, String couleur) {
        VBox carte = new VBox(15);
        carte.setPadding(new Insets(25));
        carte.setStyle("-fx-background-color: " + StyleConstants.CARD_COLOR + "; " +
                      "-fx-background-radius: 12; " +
                      "-fx-border-color: #e2e8f0; -fx-border-width: 1; -fx-border-radius: 12; " +
                      "-fx-effect: dropshadow(gaussian, rgba(0,0,0,0.05), 10, 0, 0, 2);");
        carte.setPrefWidth(200);
        carte.setPrefHeight(150);
        
        HBox iconBox = new HBox();
        Label lblIcone = new Label(icone);
        lblIcone.setStyle("-fx-font-size: 32px;");
        iconBox.getChildren().add(lblIcone);
        
        VBox textBox = new VBox(5);
        Label lblTitre = new Label(titre);
        lblTitre.setStyle("-fx-font-size: 14px; " +
                         "-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        
        Label lblValeur = new Label(valeur);
        lblValeur.setStyle("-fx-font-size: 32px; -fx-font-weight: bold; " +
                          "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        textBox.getChildren().addAll(lblTitre, lblValeur);
        carte.getChildren().addAll(iconBox, textBox);
        
        return carte;
    }
    
    /**
     * Créer un message d'erreur
     */
    private Label creerMessageErreur(String message) {
        Label lblErreur = new Label(message);
        lblErreur.setStyle("-fx-text-fill: " + StyleConstants.DANGER_COLOR + "; -fx-font-size: 14px;");
        return lblErreur;
    }
}
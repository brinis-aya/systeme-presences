// View/InterfaceEnseignantView.java
package View;

import Utils.DatabaseManager;
import Utils.StyleConstants;
import View.Panels.*;
import javafx.application.Application;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.scene.paint.Color;
import javafx.stage.Stage;
import javafx.stage.Screen;
import com.orientechnologies.orient.core.db.ODatabaseSession;

public class InterfaceEnseignantView extends Application {
    
    private ODatabaseSession db;
    private BorderPane mainContainer;
    private StackPane contentArea;
    private ScrollPane scrollContent;
    
    // Variables de l'enseignant connecté
    private int idEnseignant;
    private String emailEnseignant;
    private String nomEnseignant;
    private String prenomEnseignant;
    
    // Dimensions d'écran
    private double screenWidth;
    private double screenHeight;
    
    // Boutons du menu
    private Button btnAccueil;
    private Button btnEtudiants;
    private Button btnEmploiTemps;
    private Button btnStatistiques;
    private Button btnProfilMenu;
    private Button btnDeconnexionMenu;
    
    public InterfaceEnseignantView(int idEnseignant, String email, String nom, String prenom) {
        this.idEnseignant = idEnseignant;
        this.emailEnseignant = email;
        this.nomEnseignant = nom;
        this.prenomEnseignant = prenom;
        
        // Récupérer les dimensions de l'écran
        Screen screen = Screen.getPrimary();
        screenWidth = screen.getBounds().getWidth();
        screenHeight = screen.getBounds().getHeight();
        
        System.out.println("InterfaceEnseignant créé pour: " + prenom + " " + nom);
    }
    
    @Override
    public void start(Stage primaryStage) {
        initialiserBD();
        creerInterface();
        
        // Calculer la taille de la fenêtre (90% de l'écran)
        double windowWidth = screenWidth * 0.9;
        double windowHeight = screenHeight * 0.9;
        
        Scene scene = new Scene(mainContainer, windowWidth, windowHeight);
        primaryStage.setTitle("Tableau de Bord Enseignant - " + prenomEnseignant + " " + nomEnseignant);
        primaryStage.setScene(scene);
        primaryStage.setMaximized(true);
        
        // Redimensionner dynamiquement
        scene.widthProperty().addListener((obs, oldVal, newVal) -> {
            ajusterInterface(newVal.doubleValue(), scene.getHeight());
        });
        
        scene.heightProperty().addListener((obs, oldVal, newVal) -> {
            ajusterInterface(scene.getWidth(), newVal.doubleValue());
        });
        
        primaryStage.show();
    }
    
    private void initialiserBD() {
        this.db = DatabaseManager.getInstance().getSession();
    }
    
    private void creerInterface() {
        mainContainer = new BorderPane();
        mainContainer.setStyle("-fx-background-color: " + StyleConstants.BACKGROUND_COLOR + ";");
        
        // Header
        HBox header = creerHeader();
        mainContainer.setTop(header);
        
        // Menu latéral
        VBox menu = creerMenu();
        mainContainer.setLeft(menu);
        
        // Zone de contenu avec scroll
        contentArea = new StackPane();
        contentArea.setPadding(new Insets(20));
        
        scrollContent = new ScrollPane(contentArea);
        scrollContent.setFitToWidth(true);
        scrollContent.setFitToHeight(true);
        scrollContent.setStyle("-fx-background-color: transparent; -fx-border-color: transparent;");
        scrollContent.setHbarPolicy(ScrollPane.ScrollBarPolicy.AS_NEEDED);
        scrollContent.setVbarPolicy(ScrollPane.ScrollBarPolicy.AS_NEEDED);
        
        mainContainer.setCenter(scrollContent);
        
        // Afficher l'accueil par défaut
        afficherAccueil();
    }
    
    private HBox creerHeader() {
        HBox header = new HBox(20);
        header.setPadding(new Insets(15, 20, 15, 20));
        header.setStyle("-fx-background-color: white; -fx-effect: dropshadow(gaussian, rgba(0,0,0,0.1), 10, 0, 0, 2);");
        header.setPrefHeight(70);
        
        // Logo/Titre
        HBox logoBox = new HBox(10);
        logoBox.setAlignment(Pos.CENTER_LEFT);
        
        Label lblIcone = new Label("👨‍🏫");
        lblIcone.setStyle("-fx-font-size: 24px;");
        
        VBox titreBox = new VBox(2);
        titreBox.setAlignment(Pos.CENTER_LEFT);
        Label lblTitre = new Label("Tableau de Bord Enseignant");
        lblTitre.setStyle("-fx-font-size: 16px; -fx-font-weight: bold; -fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        Label lblSousTitre = new Label("Système de Gestion des Présences");
        lblSousTitre.setStyle("-fx-font-size: 11px; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        
        titreBox.getChildren().addAll(lblTitre, lblSousTitre);
        logoBox.getChildren().addAll(lblIcone, titreBox);
        
        // Espace
        Region espace = new Region();
        HBox.setHgrow(espace, Priority.ALWAYS);
        
        // Info utilisateur
        HBox userBox = new HBox(10);
        userBox.setAlignment(Pos.CENTER_RIGHT);
        
        VBox userInfo = new VBox(2);
        userInfo.setAlignment(Pos.CENTER_RIGHT);
        Label lblUserName = new Label(prenomEnseignant + " " + nomEnseignant);
        lblUserName.setStyle("-fx-font-size: 14px; -fx-font-weight: 600; -fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        Label lblUserRole = new Label("Enseignant");
        lblUserRole.setStyle("-fx-font-size: 11px; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        userInfo.getChildren().addAll(lblUserName, lblUserRole);
        
        Label lblAvatar = new Label("👤");
        lblAvatar.setStyle("-fx-font-size: 20px; -fx-padding: 8px; " +
                          "-fx-background-color: " + StyleConstants.PRIMARY_LIGHT + "; " +
                          "-fx-background-radius: 50%;");
        
        userBox.getChildren().addAll(userInfo, lblAvatar);
        
        header.getChildren().addAll(logoBox, espace, userBox);
        
        return header;
    }
    
    private VBox creerMenu() {
        VBox menu = new VBox(0);
        menu.setPrefWidth(250);
        menu.setMinWidth(200);
        menu.setMaxWidth(300);
        menu.setStyle("-fx-background-color: white; -fx-border-color: #e2e8f0; -fx-border-width: 0 1 0 0;");
        menu.setPadding(new Insets(20, 0, 20, 0));
        
        // Section du profil
        HBox profileSection = creerProfileSection();
        
        // Titre menu
        Label lblMenuTitre = new Label("NAVIGATION");
        lblMenuTitre.setStyle("-fx-font-size: 11px; -fx-font-weight: bold; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + "; " +
                             "-fx-padding: 15 25 10 25; -fx-letter-spacing: 1px;");
        
        // Boutons du menu
        btnAccueil = creerBoutonMenu("🏠", "Accueil", true);
        btnEtudiants = creerBoutonMenu("👥", "Mes Étudiants", false);
        btnEmploiTemps = creerBoutonMenu("📅", "Emploi du Temps", false);
        btnStatistiques = creerBoutonMenu("📊", "Statistiques", false);
        
        btnAccueil.setOnAction(e -> {
            mettreAJourBoutonsMenu(btnAccueil);
            afficherAccueil();
        });
        btnEtudiants.setOnAction(e -> {
            mettreAJourBoutonsMenu(btnEtudiants);
            afficherEtudiants();
        });
        btnEmploiTemps.setOnAction(e -> {
            mettreAJourBoutonsMenu(btnEmploiTemps);
            afficherEmploiTemps();
        });
        btnStatistiques.setOnAction(e -> {
            mettreAJourBoutonsMenu(btnStatistiques);
            afficherStatistiques();
        });
        
        // Séparateur
        Separator sep = new Separator();
        sep.setPadding(new Insets(15, 25, 15, 25));
        
        // Section paramètres
        Label lblParametresTitre = new Label("PARAMÈTRES");
        lblParametresTitre.setStyle("-fx-font-size: 11px; -fx-font-weight: bold; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + "; " +
                                   "-fx-padding: 15 25 10 25; -fx-letter-spacing: 1px;");
        
        btnProfilMenu = creerBoutonParametre("👤", "Mon Profil");
        btnProfilMenu.setOnAction(e -> {
            mettreAJourBoutonsMenu(btnProfilMenu);
            afficherProfil();
        });
        
        btnDeconnexionMenu = creerBoutonDeconnexion();
        btnDeconnexionMenu.setOnAction(e -> {
            DatabaseManager.getInstance().fermerConnexion();
            System.exit(0);
        });
        
        Region espaceBas = new Region();
        VBox.setVgrow(espaceBas, Priority.ALWAYS);
        
        Label lblVersion = new Label("Version 1.0.0");
        lblVersion.setStyle("-fx-font-size: 10px; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + "; " +
                          "-fx-padding: 15 25 5 25;");
        lblVersion.setAlignment(Pos.CENTER);
        
        menu.getChildren().addAll(
            profileSection,
            new Separator(),
            lblMenuTitre, 
            btnAccueil, 
            btnEtudiants,
            btnEmploiTemps,
            btnStatistiques,
            sep,
            lblParametresTitre,
            btnProfilMenu,
            espaceBas,
            btnDeconnexionMenu,
            lblVersion
        );
        
        return menu;
    }
    
    private HBox creerProfileSection() {
        HBox profileSection = new HBox(10);
        profileSection.setPadding(new Insets(15, 20, 15, 20));
        profileSection.setAlignment(Pos.CENTER_LEFT);
        
        Label lblAvatar = new Label("👨‍🏫");
        lblAvatar.setStyle("-fx-font-size: 24px; " +
                          "-fx-background-color: " + StyleConstants.PRIMARY_LIGHT + "; " +
                          "-fx-background-radius: 50%; " +
                          "-fx-min-width: 50px; " +
                          "-fx-min-height: 50px; " +
                          "-fx-alignment: center;");
        
        VBox profileInfo = new VBox(3);
        profileInfo.setAlignment(Pos.CENTER_LEFT);
        
        Label lblName = new Label(prenomEnseignant + " " + nomEnseignant);
        lblName.setStyle("-fx-font-size: 14px; -fx-font-weight: bold; -fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        lblName.setMaxWidth(150);
        lblName.setWrapText(true);
        
        Label lblEmail = new Label(emailEnseignant);
        lblEmail.setStyle("-fx-font-size: 11px; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        lblEmail.setMaxWidth(150);
        lblEmail.setWrapText(true);
        
        Label lblRole = new Label("Enseignant");
        lblRole.setStyle("-fx-font-size: 10px; -fx-text-fill: " + StyleConstants.PRIMARY_COLOR + "; " +
                        "-fx-background-color: " + StyleConstants.PRIMARY_LIGHT + "; " +
                        "-fx-background-radius: 10px; " +
                        "-fx-padding: 2 8 2 8;");
        
        profileInfo.getChildren().addAll(lblName, lblEmail, lblRole);
        profileSection.getChildren().addAll(lblAvatar, profileInfo);
        
        return profileSection;
    }
    
    private Button creerBoutonMenu(String icone, String texte, boolean actif) {
        Button btn = new Button(icone + "  " + texte);
        btn.setAlignment(Pos.CENTER_LEFT);
        btn.setContentDisplay(ContentDisplay.LEFT);
        btn.setPrefWidth(Double.MAX_VALUE);
        btn.setPrefHeight(45);
        btn.setStyle("-fx-background-color: " + (actif ? StyleConstants.PRIMARY_COLOR : "transparent") + "; " +
                    "-fx-text-fill: " + (actif ? "white" : StyleConstants.TEXT_PRIMARY) + "; " +
                    "-fx-font-size: 14px; -fx-font-weight: " + (actif ? "bold" : "normal") + "; " +
                    "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        
        btn.setOnMouseEntered(e -> {
            if (!btn.getStyle().contains(StyleConstants.PRIMARY_COLOR)) {
                btn.setStyle("-fx-background-color: #f1f5f9; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                           "-fx-font-size: 14px; -fx-font-weight: normal; " +
                           "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
            }
        });
        btn.setOnMouseExited(e -> {
            if (!btn.getStyle().contains(StyleConstants.PRIMARY_COLOR)) {
                btn.setStyle("-fx-background-color: transparent; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                           "-fx-font-size: 14px; -fx-font-weight: normal; " +
                           "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
            }
        });
        
        return btn;
    }
    
    private Button creerBoutonParametre(String icone, String texte) {
        Button btn = new Button(icone + "  " + texte);
        btn.setAlignment(Pos.CENTER_LEFT);
        btn.setContentDisplay(ContentDisplay.LEFT);
        btn.setPrefWidth(Double.MAX_VALUE);
        btn.setPrefHeight(45);
        btn.setStyle("-fx-background-color: transparent; " +
                    "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                    "-fx-font-size: 14px; -fx-font-weight: normal; " +
                    "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        
        btn.setOnMouseEntered(e -> {
            btn.setStyle("-fx-background-color: #f1f5f9; " +
                       "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                       "-fx-font-size: 14px; -fx-font-weight: normal; " +
                       "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        });
        btn.setOnMouseExited(e -> {
            btn.setStyle("-fx-background-color: transparent; " +
                       "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                       "-fx-font-size: 14px; -fx-font-weight: normal; " +
                       "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        });
        
        return btn;
    }
    
    private Button creerBoutonDeconnexion() {
        Button btn = new Button("🚪  Déconnexion");
        btn.setAlignment(Pos.CENTER_LEFT);
        btn.setContentDisplay(ContentDisplay.LEFT);
        btn.setPrefWidth(Double.MAX_VALUE);
        btn.setPrefHeight(45);
        btn.setStyle("-fx-background-color: transparent; " +
                    "-fx-text-fill: " + StyleConstants.DANGER_COLOR + "; " +
                    "-fx-font-size: 14px; -fx-font-weight: bold; " +
                    "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        
        btn.setOnMouseEntered(e -> {
            btn.setStyle("-fx-background-color: " + StyleConstants.DANGER_LIGHT + "; " +
                       "-fx-text-fill: " + StyleConstants.DANGER_COLOR + "; " +
                       "-fx-font-size: 14px; -fx-font-weight: bold; " +
                       "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        });
        btn.setOnMouseExited(e -> {
            btn.setStyle("-fx-background-color: transparent; " +
                       "-fx-text-fill: " + StyleConstants.DANGER_COLOR + "; " +
                       "-fx-font-size: 14px; -fx-font-weight: bold; " +
                       "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
        });
        
        return btn;
    }
    
    private void mettreAJourBoutonsMenu(Button boutonActif) {
        Button[] boutons = {btnAccueil, btnEtudiants, btnEmploiTemps, btnStatistiques, btnProfilMenu};
        
        for (Button btn : boutons) {
            if (btn != null) {
                btn.setStyle("-fx-background-color: transparent; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                           "-fx-font-size: 14px; -fx-font-weight: normal; " +
                           "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
            }
        }
        
        if (boutonActif != null) {
            if (boutonActif == btnProfilMenu) {
                boutonActif.setStyle("-fx-background-color: " + StyleConstants.PRIMARY_LIGHT + "; " +
                                   "-fx-text-fill: " + StyleConstants.PRIMARY_COLOR + "; " +
                                   "-fx-font-size: 14px; -fx-font-weight: bold; " +
                                   "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
            } else {
                boutonActif.setStyle("-fx-background-color: " + StyleConstants.PRIMARY_COLOR + "; " +
                                   "-fx-text-fill: white; " +
                                   "-fx-font-size: 14px; -fx-font-weight: bold; " +
                                   "-fx-border-width: 0; -fx-padding: 0 25 0 25;");
            }
        }
    }
    
    // Méthodes pour afficher les panels
    private void afficherAccueil() {
        mettreAJourBoutonsMenu(btnAccueil);
        AccueilPanel accueilPanel = new AccueilPanel(emailEnseignant, nomEnseignant, prenomEnseignant);
        contentArea.getChildren().setAll(accueilPanel);
    }
    
    private void afficherEtudiants() {
        mettreAJourBoutonsMenu(btnEtudiants);
        EtudiantsPanel etudiantsPanel = new EtudiantsPanel(idEnseignant);
        contentArea.getChildren().setAll(etudiantsPanel);
    }
    
    private void afficherProfil() {
        mettreAJourBoutonsMenu(btnProfilMenu);
        ProfilPanel profilPanel = new ProfilPanel(db, idEnseignant, emailEnseignant, nomEnseignant, prenomEnseignant);
        contentArea.getChildren().setAll(profilPanel);
    }
    
    private void afficherEmploiTemps() {
        mettreAJourBoutonsMenu(btnEmploiTemps);
        EmploiTempsPanel emploiTempsPanel = new EmploiTempsPanel(emailEnseignant);
        contentArea.getChildren().setAll(emploiTempsPanel);
    }
    
    private void afficherStatistiques() {
        mettreAJourBoutonsMenu(btnStatistiques);
        StatistiquesPanel statistiquesPanel = new StatistiquesPanel(emailEnseignant, nomEnseignant, prenomEnseignant);
        contentArea.getChildren().setAll(statistiquesPanel);
    }
    
    private void ajusterInterface(double width, double height) {
        if (width < 800) {
            contentArea.setPadding(new Insets(10));
        } else if (width < 1200) {
            contentArea.setPadding(new Insets(15));
        } else {
            contentArea.setPadding(new Insets(20));
        }
    }
    
    public static void main(String[] args) {
        launch(args);
    }
}
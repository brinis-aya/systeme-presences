// View/AuthentificationView.java
package View;

import Controller.AuthentificationController;
import Model.Enseignant;
import Utils.StyleConstants;
import javafx.application.Application;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.scene.paint.Color;
import javafx.scene.text.Font;
import javafx.scene.text.FontWeight;
import javafx.stage.Stage;

public class AuthentificationView extends Application {
    
    private AuthentificationController controller;
    private TextField txtUsername;
    private PasswordField txtPassword;
    private Label lblMessage;
    
    public AuthentificationView() {
        this.controller = new AuthentificationController();
    }
    
    @Override
    public void start(Stage primaryStage) {
        VBox root = creerInterfaceLogin();
        Scene scene = new Scene(root, 450, 600);
        
        primaryStage.setTitle("Authentification Enseignant - Système de Présence");
        primaryStage.setScene(scene);
        primaryStage.setResizable(false);
        primaryStage.show();
    }
    
    private VBox creerInterfaceLogin() {
        VBox container = new VBox(20);
        container.setAlignment(Pos.CENTER);
        container.setPadding(new Insets(40));
        container.setStyle("-fx-background-color: " + StyleConstants.BACKGROUND_COLOR + ";");
        
        // Carte de login
        VBox loginCard = new VBox(25);
        loginCard.setAlignment(Pos.CENTER);
        loginCard.setPadding(new Insets(40, 35, 40, 35));
        loginCard.setMaxWidth(380);
        loginCard.setStyle(StyleConstants.getCardStyle());
        
        // Header avec icône
        VBox header = creerHeader();
        
        // Formulaire
        VBox formContainer = creerFormulaire();
        
        // Bouton de connexion
        Button btnLogin = creerBoutonConnexion();
        
        loginCard.getChildren().addAll(header, formContainer, btnLogin);
        container.getChildren().add(loginCard);
        
        return container;
    }
    
    private VBox creerHeader() {
        VBox header = new VBox(12);
        header.setAlignment(Pos.CENTER);
        
        Label iconLabel = new Label("👨‍🏫");
        iconLabel.setFont(Font.font("Segoe UI Emoji", 48));
        
        Label titleLabel = new Label("Enseignant");
        titleLabel.setFont(Font.font("Segoe UI", FontWeight.BOLD, 26));
        titleLabel.setTextFill(Color.web(StyleConstants.TEXT_PRIMARY));
        
        Label subtitleLabel = new Label("Connectez-vous à votre compte");
        subtitleLabel.setFont(Font.font("Segoe UI", 13));
        subtitleLabel.setTextFill(Color.web(StyleConstants.TEXT_SECONDARY));
        
        header.getChildren().addAll(iconLabel, titleLabel, subtitleLabel);
        
        return header;
    }
    
    private VBox creerFormulaire() {
        VBox formContainer = new VBox(18);
        formContainer.setAlignment(Pos.CENTER);
        formContainer.setPadding(new Insets(10, 0, 0, 0));
        
        // Champ Username
        VBox usernameBox = creerChampUsername();
        
        // Champ Password
        VBox passwordBox = creerChampPassword();
        
        // Message d'erreur/succès
        lblMessage = new Label();
        lblMessage.setFont(Font.font("Segoe UI", FontWeight.SEMI_BOLD, 12));
        lblMessage.setWrapText(true);
        lblMessage.setMaxWidth(300);
        lblMessage.setAlignment(Pos.CENTER);
        lblMessage.setVisible(false);
        
        formContainer.getChildren().addAll(usernameBox, passwordBox, lblMessage);
        
        return formContainer;
    }
    
    private VBox creerChampUsername() {
        VBox usernameBox = new VBox(8);
        
        Label lblUsername = new Label("Nom d'utilisateur");
        lblUsername.setFont(Font.font("Segoe UI", FontWeight.SEMI_BOLD, 13));
        lblUsername.setTextFill(Color.web(StyleConstants.TEXT_PRIMARY));
        
        txtUsername = new TextField();
        txtUsername.setPromptText("Entrez votre nom d'utilisateur");
        txtUsername.setPrefHeight(45);
        txtUsername.setStyle(StyleConstants.getInputStyle());
        
        txtUsername.setOnMouseEntered(e -> 
            txtUsername.setStyle(StyleConstants.getInputFocusStyle()));
        txtUsername.setOnMouseExited(e -> {
            if (!txtUsername.isFocused()) {
                txtUsername.setStyle(StyleConstants.getInputStyle());
            }
        });
        
        usernameBox.getChildren().addAll(lblUsername, txtUsername);
        
        return usernameBox;
    }
    
    private VBox creerChampPassword() {
        VBox passwordBox = new VBox(8);
        
        Label lblPassword = new Label("Mot de passe");
        lblPassword.setFont(Font.font("Segoe UI", FontWeight.SEMI_BOLD, 13));
        lblPassword.setTextFill(Color.web(StyleConstants.TEXT_PRIMARY));
        
        txtPassword = new PasswordField();
        txtPassword.setPromptText("Entrez votre mot de passe");
        txtPassword.setPrefHeight(45);
        txtPassword.setStyle(StyleConstants.getInputStyle());
        
        txtPassword.setOnMouseEntered(e -> 
            txtPassword.setStyle(StyleConstants.getInputFocusStyle()));
        txtPassword.setOnMouseExited(e -> {
            if (!txtPassword.isFocused()) {
                txtPassword.setStyle(StyleConstants.getInputStyle());
            }
        });
        
        // Permettre la connexion avec Enter
        txtPassword.setOnAction(e -> authentifier());
        
        passwordBox.getChildren().addAll(lblPassword, txtPassword);
        
        return passwordBox;
    }
    
    private Button creerBoutonConnexion() {
        Button btnLogin = new Button("Se connecter");
        btnLogin.setPrefSize(300, 48);
        btnLogin.setFont(Font.font("Segoe UI", FontWeight.BOLD, 14));
        btnLogin.setTextFill(Color.WHITE);
        btnLogin.setStyle(StyleConstants.getButtonPrimaryStyle());
        
        btnLogin.setOnMouseEntered(e -> btnLogin.setStyle(
            "-fx-background-color: #4F46E5; " +
            "-fx-background-radius: 10; " +
            "-fx-cursor: hand; " +
            "-fx-text-fill: white; " +
            "-fx-font-weight: bold;"));
        btnLogin.setOnMouseExited(e -> 
            btnLogin.setStyle(StyleConstants.getButtonPrimaryStyle()));
        
        btnLogin.setOnAction(e -> authentifier());
        
        return btnLogin;
    }
    
    private void authentifier() {
        String username = txtUsername.getText().trim();
        String password = txtPassword.getText().trim();
        
        // Validation des champs
        if (username.isEmpty() || password.isEmpty()) {
            afficherMessage("Veuillez remplir tous les champs", false);
            return;
        }
        
        // Appeler le contrôleur
        Enseignant enseignant = controller.authentifier(username, password);
        
        if (enseignant != null) {
            afficherMessage("Connexion réussie! Bienvenue " + enseignant.getNomComplet(), true);
            
            // Attendre un court instant pour montrer le message de succès
            new Thread(() -> {
                try {
                    Thread.sleep(800);
                    javafx.application.Platform.runLater(() -> 
                        ouvrirInterfaceEnseignant(enseignant));
                } catch (InterruptedException ex) {
                    ex.printStackTrace();
                }
            }).start();
        } else {
            afficherMessage("Nom d'utilisateur ou mot de passe incorrect", false);
            txtPassword.clear();
        }
    }
    
    private void ouvrirInterfaceEnseignant(Enseignant enseignant) {
        try {
            Stage stage = (Stage) txtUsername.getScene().getWindow();
            
            // Créer et lancer l'interface enseignant
            InterfaceEnseignantView interfaceEnseignant = new InterfaceEnseignantView(
                enseignant.getIdEnseignant(),
                enseignant.getEmail(),
                enseignant.getNom(),
                enseignant.getPrenom()
            );
            
            Stage newStage = new Stage();
            interfaceEnseignant.start(newStage);
            
            // Fermer la fenêtre de login
            stage.close();
        } catch (Exception e) {
            System.err.println("Erreur lors de l'ouverture de l'interface: " + e.getMessage());
            e.printStackTrace();
            afficherMessage("Erreur lors de l'ouverture de l'interface", false);
        }
    }
    
    private void afficherMessage(String message, boolean success) {
        lblMessage.setText(message);
        lblMessage.setTextFill(Color.web(success ? 
            StyleConstants.SUCCESS_COLOR : StyleConstants.DANGER_COLOR));
        lblMessage.setVisible(true);
    }
    
    public static void main(String[] args) {
        launch(args);
    }
}
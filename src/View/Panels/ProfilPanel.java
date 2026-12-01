// View/Panels/ProfilPanel.java
package View.Panels;

import Utils.StyleConstants;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.scene.text.Font;
import javafx.scene.text.FontWeight;

public class ProfilPanel extends VBox {
    
    private ODatabaseSession db;
    private int idEnseignant;
    private String emailEnseignant;
    private String nomEnseignant;
    private String prenomEnseignant;
    
    public ProfilPanel(ODatabaseSession db, int idEnseignant, String email, String nom, String prenom) {
        this.db = db;
        this.idEnseignant = idEnseignant;
        this.emailEnseignant = email;
        this.nomEnseignant = nom;
        this.prenomEnseignant = prenom;
        
        initialiser();
    }
    
    private void initialiser() {
        this.setSpacing(20);
        this.setAlignment(Pos.TOP_CENTER);
        this.setPadding(new Insets(20));
        
        // En-tête
        HBox header = creerHeader();
        
        // Carte de profil
        VBox carteProfil = creerCarteProfil();
        
        this.getChildren().addAll(header, carteProfil);
    }
    
    private HBox creerHeader() {
        HBox header = new HBox(20);
        header.setAlignment(Pos.CENTER_LEFT);
        
        VBox titreBox = new VBox(5);
        titreBox.setAlignment(Pos.CENTER_LEFT);
        
        Label lblTitre = new Label("👤 Mon Profil");
        lblTitre.setFont(Font.font("Segoe UI", FontWeight.BOLD, 26));
        lblTitre.setStyle("-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        Label lblSousTitre = new Label("Gérez vos informations personnelles");
        lblSousTitre.setFont(Font.font("Segoe UI", 14));
        lblSousTitre.setStyle("-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        
        titreBox.getChildren().addAll(lblTitre, lblSousTitre);
        
        header.getChildren().add(titreBox);
        
        return header;
    }
    
    private VBox creerCarteProfil() {
        VBox container = new VBox(25);
        container.setAlignment(Pos.TOP_CENTER);
        container.setPadding(new Insets(40));
        container.setMaxWidth(700);
        container.setStyle(StyleConstants.getCardStyle());
        
        // Avatar
        HBox avatarBox = new HBox();
        avatarBox.setAlignment(Pos.CENTER);
        
        Label lblAvatar = new Label("👨‍🏫");
        lblAvatar.setStyle("-fx-font-size: 80px; " +
                          "-fx-background-color: " + StyleConstants.PRIMARY_LIGHT + "; " +
                          "-fx-background-radius: 50%; " +
                          "-fx-min-width: 150px; " +
                          "-fx-min-height: 150px; " +
                          "-fx-alignment: center;");
        
        avatarBox.getChildren().add(lblAvatar);
        
        // Informations
        VBox infoBox = new VBox(15);
        infoBox.setAlignment(Pos.CENTER_LEFT);
        infoBox.setMaxWidth(500);
        
        // Prénom
        VBox prenomBox = creerChampInfo("Prénom", prenomEnseignant);
        
        // Nom
        VBox nomBox = creerChampInfo("Nom", nomEnseignant);
        
        // Email
        VBox emailBox = creerChampInfo("Email", emailEnseignant);
        
        
        
        infoBox.getChildren().addAll(prenomBox, nomBox, emailBox);
        
       
        
        
        
        
        
        container.getChildren().addAll(avatarBox, infoBox);
        
        return container;
    }
    
    private VBox creerChampInfo(String label, String valeur) {
        VBox box = new VBox(8);
        box.setAlignment(Pos.CENTER_LEFT);
        
        Label lblLabel = new Label(label);
        lblLabel.setFont(Font.font("Segoe UI", FontWeight.SEMI_BOLD, 13));
        lblLabel.setStyle("-fx-text-fill: " + StyleConstants.TEXT_SECONDARY + ";");
        
        TextField txtValeur = new TextField(valeur);
        txtValeur.setEditable(false);
        txtValeur.setPrefHeight(45);
        txtValeur.setStyle(StyleConstants.getInputStyle());
        
        box.getChildren().addAll(lblLabel, txtValeur);
        
        return box;
    }
}
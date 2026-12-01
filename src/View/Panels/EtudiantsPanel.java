package View.Panels;

import Controller.EtudiantsController;
import Model.Liste;
import Model.Seance;
import Utils.DatabaseManager;
import Utils.StyleConstants;
import View.Dialogs.ListeEtudiantsDialog;
import com.orientechnologies.orient.core.db.ODatabaseSession;
import javafx.collections.FXCollections;
import javafx.collections.ObservableList;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;

import java.util.*;
import java.util.logging.Level;
import java.util.logging.Logger;

public class EtudiantsPanel extends BorderPane {
    
    private static final Logger LOGGER = Logger.getLogger(EtudiantsPanel.class.getName());
    
    private EtudiantsController controller;
    private int idEnseignantConnecte;
    
    private GridPane gridPane;
    private Label lblInfoListe;
    private TextField searchField;
    private List<Liste> toutesLesListes;
    
    public EtudiantsPanel(int idEnseignantConnecte) {
        this.controller = new EtudiantsController();
        this.idEnseignantConnecte = idEnseignantConnecte;
        this.toutesLesListes = new ArrayList<>();
        
        initUI();
        chargerListes();
    }
    
    private void initUI() {
        setStyle("-fx-background-color: #ffffff;");
        
        // En-tête
        VBox topSection = new VBox(25);
        topSection.setPadding(new Insets(40, 40, 25, 40));
        topSection.setStyle("-fx-background-color: #ffffff;");
        
        VBox header = createHeader();
        HBox searchBox = createSearchBox();
        
        topSection.getChildren().addAll(header, searchBox);
        setTop(topSection);
        
        // Grille au centre
        VBox centerSection = new VBox();
        centerSection.setPadding(new Insets(0, 40, 40, 40));
        centerSection.setStyle("-fx-background-color: #ffffff;");
        
        ScrollPane scrollPane = createGridContainer();
        VBox.setVgrow(scrollPane, Priority.ALWAYS);
        
        centerSection.getChildren().add(scrollPane);
        setCenter(centerSection);
        
        // Filtre de recherche
        searchField.textProperty().addListener((obs, oldVal, newVal) -> {
            if (newVal == null || newVal.trim().isEmpty()) {
                afficherListes(toutesLesListes);
            } else {
                filtrerListes(newVal);
            }
        });
    }
    
    private VBox createHeader() {
        VBox headerBox = new VBox(15);
        headerBox.setAlignment(Pos.CENTER_LEFT);
        
        HBox titleRow = new HBox(20);
        titleRow.setAlignment(Pos.CENTER_LEFT);
        
        Label titre = new Label("Listes d'Étudiants");
        titre.setStyle(
            "-fx-font-size: 36px; " +
            "-fx-font-weight: 700; " +
            "-fx-text-fill: #1e293b; " +
            "-fx-letter-spacing: -0.5px;"
        );
        
        lblInfoListe = new Label();
        lblInfoListe.setStyle(
            "-fx-background-color: " + StyleConstants.PRIMARY_COLOR + "; " +
            "-fx-text-fill: white; " +
            "-fx-padding: 8 18; " +
            "-fx-background-radius: 20; " +
            "-fx-font-size: 14px; " +
            "-fx-font-weight: 600;"
        );
        
        titleRow.getChildren().addAll(titre, lblInfoListe);
        
        Region line = new Region();
        line.setPrefHeight(2);
        line.setMaxWidth(Double.MAX_VALUE);
        line.setStyle("-fx-background-color: linear-gradient(to right, " + 
                     StyleConstants.PRIMARY_COLOR + ", #93c5fd, transparent);");
        
        headerBox.getChildren().addAll(titleRow, line);
        return headerBox;
    }
    
    private HBox createSearchBox() {
        HBox searchContainer = new HBox();
        searchContainer.setAlignment(Pos.CENTER);
        searchContainer.setMaxWidth(600);
        
        searchField = new TextField();
        searchField.setPromptText("🔍 Rechercher une liste...");
        searchField.setPrefHeight(50);
        searchField.setStyle(
            "-fx-background-color: #f8fafc; " +
            "-fx-border-color: #e2e8f0; " +
            "-fx-border-width: 2; " +
            "-fx-border-radius: 12; " +
            "-fx-background-radius: 12; " +
            "-fx-padding: 5 20; " +
            "-fx-font-size: 15px; " +
            "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
            "-fx-prompt-text-fill: #94a3b8;"
        );
        
        searchField.focusedProperty().addListener((obs, oldVal, newVal) -> {
            if (newVal) {
                searchField.setStyle(
                    "-fx-background-color: white; " +
                    "-fx-border-color: " + StyleConstants.PRIMARY_COLOR + "; " +
                    "-fx-border-width: 2; " +
                    "-fx-border-radius: 12; " +
                    "-fx-background-radius: 12; " +
                    "-fx-padding: 5 20; " +
                    "-fx-font-size: 15px; " +
                    "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                    "-fx-prompt-text-fill: #94a3b8; " +
                    "-fx-effect: dropshadow(gaussian, rgba(59, 130, 246, 0.3), 15, 0.3, 0, 2);"
                );
            } else {
                searchField.setStyle(
                    "-fx-background-color: #f8fafc; " +
                    "-fx-border-color: #e2e8f0; " +
                    "-fx-border-width: 2; " +
                    "-fx-border-radius: 12; " +
                    "-fx-background-radius: 12; " +
                    "-fx-padding: 5 20; " +
                    "-fx-font-size: 15px; " +
                    "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + "; " +
                    "-fx-prompt-text-fill: #94a3b8;"
                );
            }
        });
        
        HBox.setHgrow(searchField, Priority.ALWAYS);
        searchContainer.getChildren().add(searchField);
        
        return searchContainer;
    }
    
    private ScrollPane createGridContainer() {
        ScrollPane scrollPane = new ScrollPane();
        scrollPane.setFitToWidth(true);
        scrollPane.setStyle(
            "-fx-background-color: white; " +
            "-fx-background: white; " +
            "-fx-border-color: transparent;"
        );
        scrollPane.setHbarPolicy(ScrollPane.ScrollBarPolicy.NEVER);
        scrollPane.setVbarPolicy(ScrollPane.ScrollBarPolicy.AS_NEEDED);
        
        gridPane = new GridPane();
        gridPane.setHgap(15);
        gridPane.setVgap(15);
        gridPane.setPadding(new Insets(10));
        gridPane.setStyle("-fx-background-color: white;");
        
        scrollPane.setContent(gridPane);
        return scrollPane;
    }
    
    private void chargerListes() {
        try {
            toutesLesListes = controller.getToutesLesListes(idEnseignantConnecte);
            afficherListes(toutesLesListes);
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors du chargement des listes", e);
            showAlert("Erreur", e.getMessage());
        }
    }
    
    private void filtrerListes(String recherche) {
        List<Liste> listesFiltrees = controller.filtrerListes(toutesLesListes, recherche);
        afficherListes(listesFiltrees);
    }
    
    private void afficherListes(List<Liste> listes) {
        gridPane.getChildren().clear();
        
        int columns = 3;
        int row = 0;
        int col = 0;
        
        for (Liste liste : listes) {
            VBox card = createCard(liste);
            gridPane.add(card, col, row);
            
            col++;
            if (col >= columns) {
                col = 0;
                row++;
            }
        }
        
        lblInfoListe.setText(listes.size() + " listes");
    }
    
    private VBox createCard(Liste liste) {
        VBox card = new VBox(15);
        card.setAlignment(Pos.TOP_LEFT);
        card.setPadding(new Insets(20));
        card.setMinWidth(200);
        card.setPrefWidth(200);
        card.setMaxWidth(200);
        card.setMinHeight(130);
        card.setPrefHeight(130);
        card.setMaxHeight(130);
        card.setStyle(
            "-fx-background-color: white; " +
            "-fx-background-radius: 12; " +
            "-fx-border-color: #e2e8f0; " +
            "-fx-border-width: 2; " +
            "-fx-border-radius: 12; " +
            "-fx-cursor: hand; " +
            "-fx-effect: dropshadow(gaussian, rgba(0, 0, 0, 0.08), 15, 0.0, 0, 3);"
        );
        
        Label nameLabel = new Label(liste.getNomListe());
        nameLabel.setStyle(
            "-fx-font-size: 15px; " +
            "-fx-font-weight: 600; " +
            "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";"
        );
        nameLabel.setWrapText(true);
        nameLabel.setMaxWidth(160);
        nameLabel.setMinHeight(40);
        nameLabel.setPrefHeight(40);
        nameLabel.setMaxHeight(40);
        nameLabel.setTextOverrun(OverrunStyle.ELLIPSIS);
        
        Region spacer = new Region();
        VBox.setVgrow(spacer, Priority.ALWAYS);
        
        Label arrow = new Label("→");
        arrow.setStyle(
            "-fx-font-size: 20px; " +
            "-fx-text-fill: " + StyleConstants.PRIMARY_COLOR + "; " +
            "-fx-font-weight: bold;"
        );
        
        HBox bottomRow = new HBox();
        bottomRow.setAlignment(Pos.CENTER_RIGHT);
        bottomRow.getChildren().add(arrow);
        
        card.getChildren().addAll(nameLabel, spacer, bottomRow);
        
        // Animations
        card.setOnMouseEntered(e -> {
            card.setStyle(
                "-fx-background-color: white; " +
                "-fx-background-radius: 12; " +
                "-fx-border-color: " + StyleConstants.PRIMARY_COLOR + "; " +
                "-fx-border-width: 2; " +
                "-fx-border-radius: 12; " +
                "-fx-cursor: hand; " +
                "-fx-effect: dropshadow(gaussian, rgba(59, 130, 246, 0.3), 20, 0.0, 0, 5); " +
                "-fx-scale-x: 1.03; " +
                "-fx-scale-y: 1.03;"
            );
        });
        
        card.setOnMouseExited(e -> {
            card.setStyle(
                "-fx-background-color: white; " +
                "-fx-background-radius: 12; " +
                "-fx-border-color: #e2e8f0; " +
                "-fx-border-width: 2; " +
                "-fx-border-radius: 12; " +
                "-fx-cursor: hand; " +
                "-fx-effect: dropshadow(gaussian, rgba(0, 0, 0, 0.08), 15, 0.0, 0, 3);"
            );
        });
        
        card.setOnMouseClicked(e -> ouvrirVisualisationListe(liste));
        
        return card;
    }
    
    private void ouvrirVisualisationListe(Liste liste) {
        try {
            List<Seance> seances = controller.getSeancesDeLaListe(
                idEnseignantConnecte, 
                liste.getIdListe()
            );
            
            if (seances.isEmpty()) {
                showAlert("Information", "Aucune séance trouvée pour cette liste.");
                return;
            }
            
            // Vérifier si plusieurs matières
            if (controller.contientPlusieursMatieres(seances)) {
                // Demander à l'utilisateur de choisir
                afficherChoixMatiere(seances, liste.getNomListe());
            } else {
                // Une seule matière - ouvrir directement
                Seance premiereSeance = controller.getPremiereSeance(seances);
                ouvrirSeance(premiereSeance);
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de l'ouverture de la liste", e);
            showAlert("Erreur", e.getMessage());
        }
    }
    
    private void afficherChoixMatiere(List<Seance> seances, String nomListe) {
        Map<String, List<Seance>> seancesParMatiere = controller.grouperSeancesParMatiere(seances);
        
        Dialog<Seance> dialog = new Dialog<>();
        dialog.setTitle("Choix de la matière");
        dialog.setHeaderText("Cette liste est utilisée dans " + seancesParMatiere.size() + 
                           " matière(s) différentes");
        
        VBox content = new VBox(10);
        content.setPadding(new Insets(10));
        
        Label infoLabel = new Label("Choisissez la matière à visualiser:");
        infoLabel.setStyle("-fx-font-weight: bold; -fx-font-size: 14px;");
        
        ListView<String> listView = new ListView<>();
        ObservableList<String> matieres = FXCollections.observableArrayList();
        Map<String, Seance> matiereToSeance = new HashMap<>();
        
        for (Map.Entry<String, List<Seance>> entry : seancesParMatiere.entrySet()) {
            String matiere = entry.getKey();
            List<Seance> seancesMatiere = entry.getValue();
            
            String texte = seancesMatiere.size() > 1 ? 
                          String.format("%s (%d séances)", matiere, seancesMatiere.size()) : 
                          matiere;
            
            matieres.add(texte);
            matiereToSeance.put(texte, seancesMatiere.get(0));
        }
        
        listView.setItems(matieres);
        listView.setPrefHeight(150);
        listView.getSelectionModel().selectFirst();
        
        content.getChildren().addAll(infoLabel, listView);
        dialog.getDialogPane().setContent(content);
        
        ButtonType btnOK = new ButtonType("Ouvrir", ButtonBar.ButtonData.OK_DONE);
        ButtonType btnAnnuler = new ButtonType("Annuler", ButtonBar.ButtonData.CANCEL_CLOSE);
        dialog.getDialogPane().getButtonTypes().addAll(btnOK, btnAnnuler);
        
        dialog.setResultConverter(buttonType -> {
            if (buttonType == btnOK) {
                String selected = listView.getSelectionModel().getSelectedItem();
                return matiereToSeance.get(selected);
            }
            return null;
        });
        
        Optional<Seance> result = dialog.showAndWait();
        result.ifPresent(this::ouvrirSeance);
    }
    
    private void ouvrirSeance(Seance seance) {
        try {
            ODatabaseSession db = DatabaseManager.getInstance().getSession();
            
            ListeEtudiantsDialog dialog = new ListeEtudiantsDialog(
                db,
                seance.getRid(),
                seance.getMatiere(),
                seance.getTypeSeance(),
                seance.getJour(),
                seance.getHoraire(),
                seance.getSalle(),
                seance.getNiveau(),
                seance.getSpecialite(),
                ListeEtudiantsDialog.Mode.VISUALISATION  // Mode visualisation
            );
            
            dialog.show();
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors de l'ouverture de la séance", e);
            showAlert("Erreur", "Impossible d'ouvrir la visualisation: " + e.getMessage());
        }
    }
    
    private void showAlert(String titre, String msg) {
        Alert alert = new Alert(Alert.AlertType.ERROR);
        alert.setTitle(titre);
        alert.setContentText(msg);
        alert.showAndWait();
    }
}
package View.Panels;

import Controller.StatistiquesController;
import Model.Statistiques;
import Model.Statistiques.StatistiquesMatiere;
import Utils.StyleConstants;
import javafx.application.Platform;
import javafx.collections.FXCollections;
import javafx.collections.ObservableList;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Node;
import javafx.scene.chart.*;
import javafx.scene.control.*;
import javafx.scene.layout.*;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

public class StatistiquesPanel extends VBox {
    
    private static final Logger LOGGER = Logger.getLogger(StatistiquesPanel.class.getName());
    
    private StatistiquesController controller;
    private String emailEnseignant;
    private String nomComplet;
    
    private StackPane contentPane;
    private HBox filtersBox;
    private ComboBox<String> periodeComboBox;
    private ComboBox<String> matiereComboBox;
    private DatePicker dateDebutPicker;
    private DatePicker dateFinPicker;
    private Label statsTitle;
    
    public StatistiquesPanel(String emailEnseignant, String nomEnseignant, String prenomEnseignant) {
        this.controller = new StatistiquesController();
        this.emailEnseignant = emailEnseignant;
        this.nomComplet = prenomEnseignant + " " + nomEnseignant;
        
        initializeUI();
        chargerMatieres();
        chargerStatistiquesMoisEnCours();
    }
    
    private void initializeUI() {
        setSpacing(10);
        setPadding(new Insets(15));
        setStyle("-fx-background-color: " + StyleConstants.BACKGROUND_COLOR + ";");
        
        HBox headerBox = createHeader();
        createFiltersSection();
        
        contentPane = new StackPane();
        contentPane.setPadding(new Insets(10, 0, 0, 0));
        VBox.setVgrow(contentPane, Priority.ALWAYS);
        
        getChildren().addAll(headerBox, filtersBox, contentPane);
    }
    
    private HBox createHeader() {
        HBox headerBox = new HBox(15);
        headerBox.setAlignment(Pos.CENTER_LEFT);
        headerBox.setPadding(new Insets(0, 0, 10, 0));
        
        Label iconLabel = new Label("📊");
        iconLabel.setStyle("-fx-font-size: 28px;");
        
        VBox titleBox = new VBox(3);
        statsTitle = new Label("Statistiques de Présence");
        statsTitle.setStyle("-fx-font-size: 20px; -fx-font-weight: bold; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        Label subtitleLabel = new Label(nomComplet);
        subtitleLabel.setStyle("-fx-font-size: 12px; -fx-text-fill: " + 
                              StyleConstants.TEXT_SECONDARY + ";");
        
        titleBox.getChildren().addAll(statsTitle, subtitleLabel);
        headerBox.getChildren().addAll(iconLabel, titleBox);
        
        return headerBox;
    }
    
    private void createFiltersSection() {
        filtersBox = new HBox(10);
        filtersBox.setPadding(new Insets(10));
        filtersBox.setStyle("-fx-background-color: " + StyleConstants.CARD_COLOR + "; " +
                           "-fx-background-radius: 8; -fx-border-radius: 8; " +
                           "-fx-effect: dropshadow(gaussian, rgba(0,0,0,0.05), 8, 0, 0, 1);");
        filtersBox.setAlignment(Pos.CENTER_LEFT);
        
        Label periodeLabel = new Label("Période:");
        periodeLabel.setStyle("-fx-font-weight: bold; -fx-text-fill: " + 
                             StyleConstants.TEXT_PRIMARY + "; -fx-font-size: 12px;");
        
        periodeComboBox = new ComboBox<>();
        periodeComboBox.getItems().addAll("Mois en cours", "Semaine en cours", "Trimestre", "Personnalisé", "Toutes");
        periodeComboBox.setValue("Mois en cours");
        periodeComboBox.setPrefWidth(130);
        periodeComboBox.setStyle(StyleConstants.getInputStyle());
        
        Label matiereLabel = new Label("Matière:");
        matiereLabel.setStyle("-fx-font-weight: bold; -fx-text-fill: " + 
                             StyleConstants.TEXT_PRIMARY + "; -fx-font-size: 12px;");
        
        matiereComboBox = new ComboBox<>();
        matiereComboBox.getItems().add("Toutes les matières");
        matiereComboBox.setValue("Toutes les matières");
        matiereComboBox.setPrefWidth(180);
        matiereComboBox.setStyle(StyleConstants.getInputStyle());
        
        dateDebutPicker = new DatePicker(LocalDate.now().minusMonths(1));
        dateFinPicker = new DatePicker(LocalDate.now());
        
        dateDebutPicker.setVisible(false);
        dateFinPicker.setVisible(false);
        dateDebutPicker.setPrefWidth(110);
        dateFinPicker.setPrefWidth(110);
        
        Button applyButton = new Button("Appliquer");
        applyButton.setStyle(StyleConstants.getButtonPrimaryStyle());
        applyButton.setOnAction(e -> appliquerFiltres());
        
        periodeComboBox.valueProperty().addListener((obs, oldVal, newVal) -> {
            boolean showDates = "Personnalisé".equals(newVal);
            dateDebutPicker.setVisible(showDates);
            dateFinPicker.setVisible(showDates);
        });
        
        filtersBox.getChildren().addAll(
            periodeLabel, periodeComboBox,
            matiereLabel, matiereComboBox,
            dateDebutPicker, dateFinPicker,
            applyButton
        );
    }
    
    private void chargerMatieres() {
        try {
            List<String> matieres = controller.getMatieresEnseignant(emailEnseignant);
            
            for (String matiere : matieres) {
                if (!matiereComboBox.getItems().contains(matiere)) {
                    matiereComboBox.getItems().add(matiere);
                }
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.WARNING, "Erreur lors du chargement des matières", e);
        }
    }
    
    private void chargerStatistiquesMoisEnCours() {
        LocalDate[] dates = controller.getDatesPourPeriode("Mois en cours");
        chargerStatistiques(dates[0], dates[1], null);
    }
    
    private void chargerStatistiques(LocalDate dateDebut, LocalDate dateFin, String matiereFilter) {
        try {
            LOGGER.info("Chargement des statistiques du " + dateDebut + " au " + dateFin + 
                       " pour l'enseignant: " + emailEnseignant);
            
            contentPane.getChildren().clear();
            
            Statistiques stats = controller.calculerStatistiques(
                emailEnseignant, dateDebut, dateFin, matiereFilter
            );
            
            LOGGER.info("Statistiques calculées: " + stats.getNombreMatieres() + " matières, " +
                       stats.getTotalSeances() + " séances");
            
            DateTimeFormatter formatter = DateTimeFormatter.ofPattern("dd/MM/yyyy");
            statsTitle.setText("Statistiques du " + dateDebut.format(formatter) + 
                             " au " + dateFin.format(formatter));
            
            if (stats == null || stats.getStatsByMatiere().isEmpty()) {
                LOGGER.info("Aucune donnée disponible pour cette période");
                afficherMessageVide();
            } else {
                afficherStatistiques(stats);
            }
            
        } catch (Exception e) {
            LOGGER.log(Level.SEVERE, "Erreur lors du chargement des statistiques", e);
            showAlert("Erreur", "Erreur lors du chargement des statistiques: " + e.getMessage());
        }
    }
    
    private void afficherStatistiques(Statistiques stats) {
        if (stats == null || stats.getStatsByMatiere() == null) {
            LOGGER.warning("Statistiques null ou statsByMatiere null");
            afficherMessageVide();
            return;
        }
        
        VBox mainContent = new VBox(15);
        mainContent.setPadding(new Insets(10));
        
        // Cartes résumé
        HBox summaryBox = createSummaryCards(stats);
        mainContent.getChildren().add(summaryBox);
        
        // Graphiques
        if (stats.getNombreMatieres() <= 3) {
            HBox chartsBox = new HBox(15);
            chartsBox.setPadding(new Insets(0, 0, 15, 0));
            
            VBox barChartBox = createBarChart(stats);
            VBox pieChartBox = createPieChart(stats);
            
            chartsBox.getChildren().addAll(barChartBox, pieChartBox);
            mainContent.getChildren().add(chartsBox);
        } else {
            VBox barChartBox = createBarChart(stats);
            mainContent.getChildren().add(barChartBox);
        }
        
        contentPane.getChildren().add(mainContent);
    }
    
    private HBox createSummaryCards(Statistiques stats) {
        HBox summaryBox = new HBox(10);
        summaryBox.setPadding(new Insets(0, 0, 15, 0));
        
        String rateText = String.format("%.1f%%", stats.getTauxPresenceGlobal());
        String rateColor = stats.getTauxPresenceGlobal() >= 80 ? StyleConstants.SUCCESS_COLOR : 
                          (stats.getTauxPresenceGlobal() >= 60 ? StyleConstants.WARNING_COLOR : 
                           StyleConstants.DANGER_COLOR);
        
        VBox sessionsCard = createCompactCard("📅", String.valueOf(stats.getTotalSeances()), 
                                             "Séances", StyleConstants.INFO_COLOR);
        VBox subjectsCard = createCompactCard("📚", String.valueOf(stats.getNombreMatieres()), 
                                             "Matières", StyleConstants.PRIMARY_COLOR);
        VBox rateCard = createCompactCard("📈", rateText, "Taux présence", rateColor);
        
        summaryBox.getChildren().addAll(sessionsCard, subjectsCard, rateCard);
        return summaryBox;
    }
    
    private VBox createBarChart(Statistiques stats) {
        VBox chartBox = createCompactChart("Taux de présence par matière");
        
        CategoryAxis xAxis = new CategoryAxis();
        NumberAxis yAxis = new NumberAxis(0, 100, 20);
        yAxis.setLabel("%");
        yAxis.setTickLabelFont(new javafx.scene.text.Font(10));
        
        BarChart<String, Number> barChart = new BarChart<>(xAxis, yAxis);
        barChart.setLegendVisible(false);
        barChart.setCategoryGap(stats.getNombreMatieres() > 3 ? 5 : 10);
        barChart.setPrefHeight(250);
        
        XYChart.Series<String, Number> series = new XYChart.Series<>();
        
        for (Map.Entry<String, StatistiquesMatiere> entry : stats.getStatsByMatiere().entrySet()) {
            String matiere = entry.getKey();
            StatistiquesMatiere statsMatiere = entry.getValue();
            
            // Vérifier que matiere n'est pas null
            if (matiere == null) {
                matiere = "Matière inconnue";
            }
            
            int maxLen = stats.getNombreMatieres() > 3 ? 8 : 10;
            String label = matiere.length() > maxLen ? matiere.substring(0, maxLen) + "..." : matiere;
            
            XYChart.Data<String, Number> data = new XYChart.Data<>(label, statsMatiere.getTauxPresence());
            series.getData().add(data);
        }
        
        barChart.getData().add(series);
        
        // Appliquer les couleurs
        int[] index = {0};
        for (XYChart.Data<String, Number> data : series.getData()) {
            double value = data.getYValue().doubleValue();
            data.nodeProperty().addListener((obs, oldNode, newNode) -> {
                if (newNode != null) {
                    String color = value >= 80 ? StyleConstants.SUCCESS_COLOR : 
                                  (value >= 60 ? StyleConstants.WARNING_COLOR : 
                                   StyleConstants.DANGER_COLOR);
                    newNode.setStyle("-fx-bar-fill: " + color + ";");
                    
                    // Ajouter un tooltip avec le nom complet de la matière
                    if (index[0] < stats.getStatsByMatiere().size()) {
                        String[] keys = stats.getStatsByMatiere().keySet().toArray(new String[0]);
                        String fullName = keys[index[0]];
                        Tooltip tooltip = new Tooltip(fullName + ": " + String.format("%.1f%%", value));
                        Tooltip.install(newNode, tooltip);
                    }
                    index[0]++;
                }
            });
        }
        
        chartBox.getChildren().add(barChart);
        return chartBox;
    }
    
    private VBox createPieChart(Statistiques stats) {
        VBox chartBox = createCompactChart("Répartition Présences/Absences");
        
        PieChart pieChart = new PieChart();
        pieChart.setPrefHeight(250);
        pieChart.setLabelsVisible(true);
        pieChart.setLabelLineLength(10);
        pieChart.setStartAngle(90);
        
        ObservableList<PieChart.Data> pieChartData = FXCollections.observableArrayList();
        
        if (stats.getTotalPresents() > 0) {
            pieChartData.add(new PieChart.Data("Présents", stats.getTotalPresents()));
        }
        
        if (stats.getTotalAbsents() > 0) {
            pieChartData.add(new PieChart.Data("Absents", stats.getTotalAbsents()));
        }
        
        pieChart.setData(pieChartData);
        
        // Appliquer les couleurs
        for (int i = 0; i < pieChartData.size(); i++) {
            PieChart.Data data = pieChartData.get(i);
            final int index = i;
            
            data.nodeProperty().addListener((obs, oldNode, newNode) -> {
                if (newNode != null) {
                    Platform.runLater(() -> {
                        String color = ("Présents".equals(data.getName()) || index == 0) ? 
                                      StyleConstants.SUCCESS_COLOR : StyleConstants.DANGER_COLOR;
                        newNode.setStyle("-fx-pie-color: " + color + ";");
                    });
                }
            });
        }
        
        pieChart.parentProperty().addListener((obs, oldParent, newParent) -> {
            if (newParent != null) {
                Platform.runLater(() -> {
                    for (int i = 0; i < pieChartData.size(); i++) {
                        PieChart.Data data = pieChartData.get(i);
                        Node slice = pieChart.lookup(".data" + i + ".chart-pie");
                        if (slice != null) {
                            String color = ("Présents".equals(data.getName()) || i == 0) ? 
                                          StyleConstants.SUCCESS_COLOR : StyleConstants.DANGER_COLOR;
                            slice.setStyle("-fx-pie-color: " + color + ";");
                        }
                    }
                });
            }
        });
        
        chartBox.getChildren().add(pieChart);
        return chartBox;
    }
    
    private VBox createCompactCard(String icon, String value, String title, String color) {
        VBox card = new VBox(5);
        card.setPadding(new Insets(12));
        card.setPrefWidth(120);
        card.setStyle("-fx-background-color: " + StyleConstants.CARD_COLOR + "; " +
                     "-fx-background-radius: 8; -fx-border-radius: 8; " +
                     "-fx-effect: dropshadow(gaussian, rgba(0,0,0,0.05), 8, 0, 0, 1);");
        card.setAlignment(Pos.CENTER);
        
        Label iconLabel = new Label(icon);
        iconLabel.setStyle("-fx-font-size: 20px;");
        
        Label valueLabel = new Label(value);
        valueLabel.setStyle("-fx-font-size: 22px; -fx-font-weight: bold; -fx-text-fill: " + color + ";");
        
        Label titleLabel = new Label(title);
        titleLabel.setStyle("-fx-font-size: 11px; -fx-text-fill: " + StyleConstants.TEXT_SECONDARY + "; " +
                           "-fx-text-alignment: center;");
        titleLabel.setAlignment(Pos.CENTER);
        titleLabel.setWrapText(true);
        
        card.getChildren().addAll(iconLabel, valueLabel, titleLabel);
        return card;
    }
    
    private VBox createCompactChart(String title) {
        VBox container = new VBox(5);
        container.setPadding(new Insets(10));
        container.setStyle("-fx-background-color: " + StyleConstants.CARD_COLOR + "; " +
                          "-fx-background-radius: 8; -fx-border-radius: 8; " +
                          "-fx-effect: dropshadow(gaussian, rgba(0,0,0,0.05), 8, 0, 0, 1);");
        container.setPrefWidth(400);
        
        Label titleLabel = new Label(title);
        titleLabel.setStyle("-fx-font-size: 13px; -fx-font-weight: bold; " +
                           "-fx-text-fill: " + StyleConstants.TEXT_PRIMARY + ";");
        
        container.getChildren().add(titleLabel);
        return container;
    }
    
    private void afficherMessageVide() {
        VBox noDataBox = new VBox(15);
        noDataBox.setAlignment(Pos.CENTER);
        noDataBox.setPadding(new Insets(30));
        
        Label iconLabel = new Label("📊");
        iconLabel.setStyle("-fx-font-size: 48px;");
        
        Label messageLabel = new Label("Aucune donnée disponible");
        messageLabel.setStyle("-fx-font-size: 16px; -fx-text-fill: " + 
                             StyleConstants.TEXT_SECONDARY + ";");
        
        Label detailLabel = new Label("Aucun rapport pour la période sélectionnée");
        detailLabel.setStyle("-fx-font-size: 12px; -fx-text-fill: " + 
                            StyleConstants.TEXT_SECONDARY + ";");
        
        noDataBox.getChildren().addAll(iconLabel, messageLabel, detailLabel);
        contentPane.getChildren().add(noDataBox);
    }
    
    private void appliquerFiltres() {
        String periode = periodeComboBox.getValue();
        LocalDate[] dates;
        
        if ("Personnalisé".equals(periode)) {
            dates = new LocalDate[]{dateDebutPicker.getValue(), dateFinPicker.getValue()};
        } else {
            dates = controller.getDatesPourPeriode(periode);
        }
        
        String matiereFilter = "Toutes les matières".equals(matiereComboBox.getValue()) ? 
                              null : matiereComboBox.getValue();
        
        chargerStatistiques(dates[0], dates[1], matiereFilter);
    }
    
    private void showAlert(String title, String message) {
        Alert alert = new Alert(Alert.AlertType.ERROR);
        alert.setTitle(title);
        alert.setHeaderText(null);
        alert.setContentText(message);
        alert.showAndWait();
    }
}
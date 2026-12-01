package View.Dialogs;

import com.orientechnologies.orient.core.db.ODatabaseSession;
import com.orientechnologies.orient.core.sql.executor.OResult;
import com.orientechnologies.orient.core.sql.executor.OResultSet;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.stage.Stage;
import javafx.stage.Modality;
import javafx.application.Platform;
import javafx.scene.input.MouseButton;
import javafx.stage.FileChooser;
import org.apache.poi.ss.usermodel.*;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;

import java.io.FileOutputStream;
import java.io.File;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Pattern;
import java.util.regex.Matcher;

public class ListeEtudiantsDialog extends Stage {
    
    // Constantes de style
    private static final String CARD_COLOR = "#ffffff";
    private static final String TEXT_PRIMARY = "#1e293b";
    private static final String TEXT_SECONDARY = "#64748b";
    private static final String PRIMARY_COLOR = "#3b82f6";
    private static final String SUCCESS_COLOR = "#10b981";
    private static final String ERROR_COLOR = "#ef4444";
    private static final String BACKGROUND_COLOR = "#f8fafc";
    private static final String WARNING_COLOR = "#f59e0b";
    private static final String BORDER_COLOR = "#e2e8f0";
    
    // Enum pour les modes
    public enum Mode {
        SAISIE("Saisie Présences"),
        VISUALISATION("Visualisation Liste");
        
        private final String titre;
        
        Mode(String titre) {
            this.titre = titre;
        }
        
        public String getTitre() {
            return titre;
        }
    }
    
    // Données
    private ODatabaseSession db;
    private String seanceRid;
    private String matiereNom;
    private String typeSeance;
    private String jour;
    private String horaire;
    private String salleNom;
    private String niveau;
    private String specialite;
    private Mode mode;
    
    // Données des étudiants
    private Map<String, String> presenceMap = new LinkedHashMap<>();
    private Map<String, LocalDateTime> presenceTimeMap = new HashMap<>();
    private Map<String, String[]> etudiantNomPrenomMap = new LinkedHashMap<>();
    private Map<String, String> etudiantInfoMap = new LinkedHashMap<>();
    private String listeRid;
    private String matiereRid;
    
    // Historique
    private List<RapportHistorique> tousLesRapports = new ArrayList<>();
    private Map<String, Map<String, String>> historiqueParEtudiant = new HashMap<>();
    
    // Contrôles UI (communs)
    private VBox etudiantsContenu;
    private GridPane headerGrid;
    private ProgressIndicator progressIndicator;
    private Label lblLoading;
    private ScrollPane scrollPane;
    
    // Contrôles spécifiques au mode SAISIE
    private TextField rfidField;
    private Label lblStats;
    private Label lblDernierScan;
    private Timer absenceTimer;
    private Timer autoSaveTimer; // Timer pour sauvegarde automatique
    private LocalDateTime debutSaisie;
    private Label lblTempsEcoule; // Label pour afficher le temps écoulé
    
    // Services
    private ExecutorService executorService;
    
    // Données supplémentaires
    private String vraiNomMatiere;
    private String vraiNomSalle;
    private String vraiNomNiveau;
    private String vraiNomSpecialite;
    
    // Classe interne pour les rapports historiques
    private class RapportHistorique {
        String idRapport;
        String date;
        String dateFormatee;
        String statutRapport;
        Map<String, String> presences;
        
        RapportHistorique(String idRapport, String date, String statutRapport, Map<String, String> presences) {
            this.idRapport = idRapport;
            this.date = date;
            this.dateFormatee = formaterDate(date);
            this.statutRapport = statutRapport;
            this.presences = presences;
        }
        
        private String formaterDate(String dateComplete) {
            try {
                if (dateComplete == null) return "Date inconnue";
                
                if (dateComplete.contains("GMT")) {
                    String datePart = dateComplete.substring(0, dateComplete.indexOf("GMT")).trim();
                    String[] parts = datePart.split("\\s+");
                    if (parts.length >= 3) {
                        Map<String, String> moisMap = new HashMap<>();
                        moisMap.put("Jan", "Jan"); moisMap.put("Feb", "Fév"); moisMap.put("Mar", "Mar");
                        moisMap.put("Apr", "Avr"); moisMap.put("May", "Mai"); moisMap.put("Jun", "Jun");
                        moisMap.put("Jul", "Jul"); moisMap.put("Aug", "Aoû"); moisMap.put("Sep", "Sep");
                        moisMap.put("Oct", "Oct"); moisMap.put("Nov", "Nov"); moisMap.put("Dec", "Déc");
                        
                        String moisFr = moisMap.getOrDefault(parts[1], parts[1]);
                        return parts[2] + " " + moisFr;
                    }
                } else if (dateComplete.length() >= 10) {
                    String datePart = dateComplete.substring(0, 10);
                    String[] parts = datePart.split("-");
                    if (parts.length == 3) {
                        int month = Integer.parseInt(parts[1]);
                        int day = Integer.parseInt(parts[2]);
                        
                        String[] months = {"Jan", "Fév", "Mar", "Avr", "Mai", "Jun", 
                                          "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"};
                        
                        return day + " " + months[month-1];
                    }
                }
            } catch (Exception e) {
                System.out.println("Erreur formatage date: " + e.getMessage());
            }
            return dateComplete;
        }
    }
    
    // Constructeur principal
    public ListeEtudiantsDialog(ODatabaseSession db, String seanceRid, String matiereNom, 
                                String typeSeance, String jour, String horaire, String salleNom,
                                String niveau, String specialite, Mode mode) {
        this.db = db;
        this.seanceRid = seanceRid;
        this.matiereNom = matiereNom;
        this.typeSeance = typeSeance;
        this.jour = jour;
        this.horaire = horaire;
        this.salleNom = salleNom;
        this.niveau = niveau;
        this.specialite = specialite;
        this.mode = mode;
        this.executorService = Executors.newSingleThreadExecutor();
        
        // Initialiser les noms réels
        this.vraiNomMatiere = matiereNom;
        this.vraiNomSalle = salleNom;
        this.vraiNomNiveau = niveau;
        this.vraiNomSpecialite = specialite;
        
        if (mode == Mode.SAISIE) {
            this.debutSaisie = LocalDateTime.now();
        }
        
        initUI();
    }
    
    // Constructeur avec mode par défaut (rétrocompatibilité)
    public ListeEtudiantsDialog(ODatabaseSession db, String seanceRid, String matiereNom, 
                                String typeSeance, String jour, String horaire, String salleNom,
                                String niveau, String specialite) {
        this(db, seanceRid, matiereNom, typeSeance, jour, horaire, salleNom, 
             niveau, specialite, Mode.SAISIE);
    }
    
    // Initialisation UI
    private void initUI() {
        setTitle(mode.getTitre() + " - " + matiereNom);
        initModality(Modality.APPLICATION_MODAL);
        
        // Taille adaptée au mode
        if (mode == Mode.SAISIE) {
            setWidth(1100);
            setHeight(700);
        } else {
            setWidth(1200);
            setHeight(700);
        }
        
        VBox root = new VBox(8);
        root.setPadding(new Insets(10));
        root.setStyle("-fx-background-color: " + BACKGROUND_COLOR + ";");
        
        // Éléments communs
        HBox headerBox = createHeader();
        HBox loadingBox = createLoadingBox();
        VBox listeBox = createListeEtudiantsHistorique();
        
        // Éléments spécifiques au mode
        HBox buttonBox = null;
        
        if (mode == Mode.SAISIE) {
            buttonBox = createButtonsSaisie();
            // Plus besoin de controlBox séparée, le scanner est dans le header
        } else {
            buttonBox = createButtonsVisualisation();
        }
        
        // Assemblage
        if (mode == Mode.SAISIE) {
            root.getChildren().addAll(headerBox, loadingBox, listeBox, buttonBox);
        } else {
            root.getChildren().addAll(headerBox, loadingBox, listeBox, buttonBox);
        }
        
        Scene scene = new Scene(root);
        setScene(scene);
        
        // Actions spécifiques au mode
        if (mode == Mode.SAISIE) {
            startTimers();
        }
        
        chargerDonnees();
    }
    
    // Création du header (commun) - MODIFIÉ pour inclure le scanner
    private HBox createHeader() {
        HBox headerBox = new HBox(8);
        headerBox.setPadding(new Insets(12));
        headerBox.setAlignment(Pos.CENTER_LEFT);
        headerBox.setStyle("-fx-background-color: " + CARD_COLOR + "; -fx-background-radius: 8; " +
                          "-fx-border-color: " + BORDER_COLOR + "; -fx-border-width: 1; -fx-border-radius: 8;");
        
        // Icône
        StackPane iconContainer = new StackPane();
        iconContainer.setPrefSize(36, 36);
        iconContainer.setStyle("-fx-background-color: #eff6ff; -fx-background-radius: 18;");
        
        // Icône différente selon le mode
        String iconText = mode == Mode.SAISIE ? "✓" : "📊";
        Label lblIcon = new Label(iconText);
        lblIcon.setStyle("-fx-font-size: 16px; -fx-text-fill: " + PRIMARY_COLOR + ";");
        iconContainer.getChildren().add(lblIcon);
        
        // Informations
        VBox infoBox = new VBox(2);
        
        HBox matiereStatsBox = new HBox(15);
        matiereStatsBox.setAlignment(Pos.CENTER_LEFT);
        
        // Nom de la matière
        Label lblTitre = new Label(matiereNom);
        lblTitre.setStyle("-fx-font-size: 16px; -fx-text-fill: " + TEXT_PRIMARY + "; -fx-font-weight: 600;");
        
        // Section avec statistiques et scanner (uniquement en mode SAISIE)
        if (mode == Mode.SAISIE) {
            HBox headerContentBox = new HBox(20);
            headerContentBox.setAlignment(Pos.CENTER_LEFT);
            
            // Partie gauche : matière + statistiques + temps
            VBox leftSection = new VBox(2);
            
            HBox statsTimeBox = new HBox(10);
            statsTimeBox.setAlignment(Pos.CENTER_LEFT);
            
            // Statistiques minimales - présent/total
            Label lblStatsMini = new Label("0/0");
            lblStatsMini.setStyle("-fx-font-size: 14px; -fx-text-fill: " + SUCCESS_COLOR + "; " +
                                "-fx-font-weight: 500;");
            lblStatsMini.setId("statsMini");
            
            // Temps écoulé (2 minutes maintenant)
            lblTempsEcoule = new Label("00:00");
            lblTempsEcoule.setStyle("-fx-font-size: 12px; -fx-text-fill: " + WARNING_COLOR + 
                                  "; -fx-padding: 2 8; -fx-background-color: " + WARNING_COLOR + "15; " +
                                  "-fx-background-radius: 12; -fx-font-weight: 500;");
            lblTempsEcoule.setTooltip(new Tooltip("Temps écoulé depuis le début de la saisie"));
            
            statsTimeBox.getChildren().addAll(lblStatsMini, lblTempsEcoule);
            
            // Texte "Scanner les étudiants"
            lblStats = new Label("Scanner les étudiants");
            lblStats.setStyle("-fx-font-size: 11px; -fx-text-fill: " + TEXT_SECONDARY + "; " +
                            "-fx-font-style: italic;");
            
            leftSection.getChildren().addAll(statsTimeBox, lblStats);
            
            // Partie droite : Scanner RFID
            VBox scannerSection = new VBox(5);
            scannerSection.setAlignment(Pos.CENTER_LEFT);
            scannerSection.setPadding(new Insets(0, 0, 0, 20));
            
            HBox inputContainer = new HBox(8);
            inputContainer.setAlignment(Pos.CENTER_LEFT);
            
            rfidField = new TextField();
            rfidField.setPromptText("Scanner RFID ou entrer matricule...");
            rfidField.setStyle("-fx-font-size: 13px; -fx-padding: 6 10; -fx-background-radius: 6; " +
                             "-fx-border-radius: 6; -fx-border-color: #cbd5e1; -fx-pref-width: 180;");
            
            Button btnScan = new Button("Scanner");
            btnScan.setStyle("-fx-background-color: " + PRIMARY_COLOR + "; -fx-text-fill: white; " +
                           "-fx-font-size: 12px; -fx-padding: 6 12; -fx-background-radius: 6; " +
                           "-fx-cursor: hand;");
            btnScan.setOnAction(e -> {
                String matricule = rfidField.getText().trim();
                if (!matricule.isEmpty()) {
                    traiterScanRFID(matricule);
                    rfidField.clear();
                }
            });
            
            inputContainer.getChildren().addAll(rfidField, btnScan);
            
            lblDernierScan = new Label("Prêt à scanner");
            lblDernierScan.setStyle("-fx-font-size: 10px; -fx-text-fill: " + TEXT_SECONDARY + ";");
            
            scannerSection.getChildren().addAll(inputContainer, lblDernierScan);
            
            // Action clavier pour le champ RFID
            rfidField.setOnAction(e -> {
                String matricule = rfidField.getText().trim();
                if (!matricule.isEmpty()) {
                    traiterScanRFID(matricule);
                    rfidField.clear();
                }
            });
            
            headerContentBox.getChildren().addAll(leftSection, scannerSection);
            matiereStatsBox.getChildren().addAll(lblTitre, headerContentBox);
        } else {
            matiereStatsBox.getChildren().add(lblTitre);
        }
        
        // Détails
        HBox detailsBox = new HBox(12);
        detailsBox.setAlignment(Pos.CENTER_LEFT);
        
        // Création de badges pour les détails - seulement pour le mode SAISIE
        if (mode == Mode.SAISIE) {
            Label lblJour = createDetailBadge("📅 " + jour, PRIMARY_COLOR);
            Label lblHoraire = createDetailBadge("🕐 " + horaire, SUCCESS_COLOR);
            Label lblSalle = createDetailBadge("🏠 " + salleNom, WARNING_COLOR);
            Label lblType = createDetailBadge(typeSeance, ERROR_COLOR);
            
            detailsBox.getChildren().addAll(lblJour, lblHoraire, lblSalle, lblType);
        }
        
        infoBox.getChildren().addAll(matiereStatsBox, detailsBox);
        
        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);
        
        headerBox.getChildren().addAll(iconContainer, infoBox, spacer);
        
        // Bouton d'export uniquement en mode visualisation
        if (mode == Mode.VISUALISATION) {
            Button btnExportExcel = createIconButton("📊", "Exporter vers Excel", PRIMARY_COLOR);
            btnExportExcel.setOnAction(e -> exporterVersExcel());
            headerBox.getChildren().add(btnExportExcel);
        }
        
        return headerBox;
    }
    
    private Label createDetailBadge(String text, String color) {
        Label badge = new Label(text);
        badge.setStyle("-fx-font-size: 10px; -fx-text-fill: " + color + "; " +
                      "-fx-font-weight: 500; -fx-padding: 2 8; " +
                      "-fx-background-color: " + color + "15; -fx-background-radius: 12;");
        return badge;
    }
    
    private Button createIconButton(String icon, String tooltip, String color) {
        Button btn = new Button(icon);
        btn.setStyle("-fx-background-color: " + color + "; -fx-text-fill: white; " +
                    "-fx-font-size: 12px; -fx-font-weight: 500; " +
                    "-fx-padding: 6 12; -fx-background-radius: 6; -fx-cursor: hand;");
        btn.setTooltip(new Tooltip(tooltip));
        return btn;
    }
    
    // Zone de chargement (commun)
    private HBox createLoadingBox() {
        HBox loadingBox = new HBox(10);
        loadingBox.setPadding(new Insets(10));
        loadingBox.setAlignment(Pos.CENTER);
        loadingBox.setVisible(false);
        loadingBox.setStyle("-fx-background-color: " + CARD_COLOR + "; -fx-background-radius: 8; " +
                           "-fx-border-color: " + BORDER_COLOR + "; -fx-border-width: 1; -fx-border-radius: 8;");
        
        progressIndicator = new ProgressIndicator();
        progressIndicator.setPrefSize(20, 20);
        
        lblLoading = new Label("Chargement des données...");
        lblLoading.setStyle("-fx-font-size: 12px; -fx-text-fill: " + PRIMARY_COLOR + "; -fx-font-weight: 500;");
        
        loadingBox.getChildren().addAll(progressIndicator, lblLoading);
        return loadingBox;
    }
    
    // Liste des étudiants avec historique (commun avec adaptabilité)
    private VBox createListeEtudiantsHistorique() {
        VBox listeBox = new VBox(8);
        listeBox.setPadding(new Insets(10));
        listeBox.setStyle("-fx-background-color: " + CARD_COLOR + "; -fx-background-radius: 8; " +
                         "-fx-border-color: " + BORDER_COLOR + "; -fx-border-width: 1; -fx-border-radius: 8;");
        
        HBox titleBox = new HBox(10);
        titleBox.setAlignment(Pos.CENTER_LEFT);
        
        String titre = mode == Mode.SAISIE ? "📋 Liste des étudiants - Historique" : "📊 Liste complète des étudiants";
        Label lblListeTitre = new Label(titre);
        lblListeTitre.setStyle("-fx-font-size: 14px; -fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + ";");
        
        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);
        
        Button btnRefresh = new Button("🔄 Actualiser");
        btnRefresh.setStyle("-fx-background-color: transparent; -fx-border-color: " + BORDER_COLOR + 
                          "; -fx-border-width: 1; -fx-text-fill: " + TEXT_PRIMARY + 
                          "; -fx-font-size: 11px; -fx-padding: 4 12; -fx-cursor: hand; -fx-background-radius: 4;");
        btnRefresh.setTooltip(new Tooltip("Actualiser la liste"));
        btnRefresh.setOnAction(e -> chargerDonnees());
        
        titleBox.getChildren().addAll(lblListeTitre, spacer, btnRefresh);
        
        // Header de tableau
        headerGrid = new GridPane();
        headerGrid.setHgap(1);
        headerGrid.setVgap(1);
        headerGrid.setPadding(new Insets(8));
        headerGrid.setStyle("-fx-background-color: #f1f5f9; -fx-background-radius: 6;");
        
        etudiantsContenu = new VBox(1);
        scrollPane = new ScrollPane(etudiantsContenu);
        scrollPane.setFitToWidth(true);
        scrollPane.setPrefHeight(mode == Mode.SAISIE ? 450 : 500);
        scrollPane.setStyle("-fx-background-color: transparent; -fx-border-color: " + BORDER_COLOR + 
                           "; -fx-border-radius: 6; -fx-background-radius: 6; -fx-padding: 1;");
        scrollPane.setVbarPolicy(ScrollPane.ScrollBarPolicy.AS_NEEDED);
        
        listeBox.getChildren().addAll(titleBox, headerGrid, scrollPane);
        return listeBox;
    }
    
    // Boutons pour le mode SAISIE
    private HBox createButtonsSaisie() {
        HBox box = new HBox(12);
        box.setAlignment(Pos.CENTER_RIGHT);
        box.setPadding(new Insets(10, 0, 0, 0));
        
        // Information de sauvegarde automatique (2 minutes maintenant)
        Label lblAutoSave = new Label("⚠️ Sauvegarde automatique après 2 minutes");
        lblAutoSave.setStyle("-fx-font-size: 11px; -fx-text-fill: " + WARNING_COLOR + ";");
        
        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);
        
        Button btnCancel = new Button("Annuler");
        btnCancel.setStyle("-fx-background-color: transparent; -fx-text-fill: " + TEXT_SECONDARY + "; " +
                          "-fx-font-weight: 500; -fx-padding: 8 20; -fx-background-radius: 6; " +
                          "-fx-cursor: hand; -fx-font-size: 12px; -fx-border-color: " + BORDER_COLOR + 
                          "; -fx-border-width: 1;");
        btnCancel.setOnAction(e -> closeDialog());
        
        Button btnSave = new Button("Enregistrer maintenant");
        btnSave.setStyle("-fx-background-color: " + SUCCESS_COLOR + "; -fx-text-fill: white; " +
                        "-fx-font-weight: 600; -fx-padding: 8 24; -fx-background-radius: 6; " +
                        "-fx-cursor: hand; -fx-font-size: 13px;");
        btnSave.setOnAction(e -> enregistrerSemaine());
        
        box.getChildren().addAll(lblAutoSave, spacer, btnCancel, btnSave);
        return box;
    }
    
    // Boutons pour le mode VISUALISATION
    private HBox createButtonsVisualisation() {
        HBox box = new HBox(12);
        box.setAlignment(Pos.CENTER_RIGHT);
        box.setPadding(new Insets(10));
        
        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);
        
        Button btnExport = new Button("📊 Exporter Excel");
        btnExport.setStyle("-fx-background-color: " + SUCCESS_COLOR + "; -fx-text-fill: white; " +
                          "-fx-font-weight: 500; -fx-padding: 8 20; -fx-background-radius: 6; " +
                          "-fx-cursor: hand; -fx-font-size: 12px;");
        btnExport.setOnAction(e -> exporterVersExcel());
        
        Button btnClose = new Button("Fermer");
        btnClose.setStyle("-fx-background-color: transparent; -fx-text-fill: " + TEXT_SECONDARY + "; " +
                         "-fx-font-weight: 500; -fx-padding: 8 20; -fx-background-radius: 6; " +
                         "-fx-cursor: hand; -fx-font-size: 12px; -fx-border-color: " + BORDER_COLOR + 
                         "; -fx-border-width: 1;");
        btnClose.setOnAction(e -> closeDialog());
        
        box.getChildren().addAll(spacer, btnExport, btnClose);
        return box;
    }
    
    // ==================== LOGIQUE METIER ====================
    
    private void chargerDonnees() {
        progressIndicator.setVisible(true);
        lblLoading.setText("Chargement des données...");
        ((HBox) progressIndicator.getParent()).setVisible(true);
        
        executorService.execute(() -> {
            try {
                Platform.runLater(() -> {
                    try {
                        chargerNomsReelsSync();
                        chargerListeEtudiantsSync();
                        chargerTousLesRapportsSync();
                        
                        if (mode == Mode.SAISIE) {
                            mettreAJourInterfaceAvecHistorique();
                            updateHeaderStats();
                        } else {
                            mettreAJourInterfaceVisualisation();
                        }
                        
                        progressIndicator.setVisible(false);
                        ((HBox) progressIndicator.getParent()).setVisible(false);
                        
                    } catch (Exception e) {
                        e.printStackTrace();
                        afficherErreur(e);
                        progressIndicator.setVisible(false);
                        ((HBox) progressIndicator.getParent()).setVisible(false);
                    }
                });
                
            } catch (Exception e) {
                e.printStackTrace();
                Platform.runLater(() -> {
                    afficherErreur(e);
                    progressIndicator.setVisible(false);
                    ((HBox) progressIndicator.getParent()).setVisible(false);
                });
            }
        });
    }
    
    private void chargerNomsReelsSync() {
        try {
            String querySeance = "SELECT " +
                                "matiere.nomMatiere as nomMatiere, " +
                                "salle.nomSalle as nomSalle, " +
                                "niveau.nomNiveau as nomNiveau, " +
                                "specialite.nomSpecialite as nomSpecialite " +
                                "FROM Seance WHERE @rid = ?";
            
            OResultSet resultSeance = db.query(querySeance, seanceRid);
            
            if (resultSeance.hasNext()) {
                OResult row = resultSeance.next();
                vraiNomMatiere = row.getProperty("nomMatiere") != null ? row.getProperty("nomMatiere").toString() : matiereNom;
                vraiNomSalle = row.getProperty("nomSalle") != null ? row.getProperty("nomSalle").toString() : salleNom;
                vraiNomNiveau = row.getProperty("nomNiveau") != null ? row.getProperty("nomNiveau").toString() : niveau;
                vraiNomSpecialite = row.getProperty("nomSpecialite") != null ? row.getProperty("nomSpecialite").toString() : specialite;
            }
            resultSeance.close();
            
            String queryMatiereRid = "SELECT matiere FROM Seance WHERE @rid = ?";
            OResultSet resultMatiereRid = db.query(queryMatiereRid, seanceRid);
            if (resultMatiereRid.hasNext()) {
                OResult matRow = resultMatiereRid.next();
                Object matObj = matRow.getProperty("matiere");
                if (matObj != null) matiereRid = matObj.toString();
            }
            resultMatiereRid.close();
            
        } catch (Exception e) {
            System.out.println("Erreur chargement noms réels: " + e.getMessage());
        }
    }
    
    private void chargerListeEtudiantsSync() {
        try {
            if (listeRid == null || listeRid.isEmpty()) {
                String queryListe = "SELECT liste FROM Seance WHERE @rid = ?";
                OResultSet resultListe = db.query(queryListe, seanceRid);
                
                if (resultListe.hasNext()) {
                    OResult row = resultListe.next();
                    Object listeObj = row.getProperty("liste");
                    if (listeObj != null) listeRid = listeObj.toString();
                }
                resultListe.close();
            }
            
            if (listeRid.isEmpty()) {
                afficherMessageVide("Aucune liste d'étudiants");
                return;
            }
            
            String queryEtudiants = "SELECT nom, prenom, matricule FROM (SELECT expand(etudiants) FROM Liste WHERE @rid = ?) " +
                                   "ORDER BY nom, prenom";
            OResultSet resultEtudiants = db.query(queryEtudiants, listeRid);
            
            etudiantNomPrenomMap.clear();
            etudiantInfoMap.clear();
            historiqueParEtudiant.clear();
            presenceMap.clear();
            
            while (resultEtudiants.hasNext()) {
                OResult row = resultEtudiants.next();
                String nom = row.getProperty("nom") != null ? row.getProperty("nom").toString() : "";
                String prenom = row.getProperty("prenom") != null ? row.getProperty("prenom").toString() : "";
                String matricule = row.getProperty("matricule") != null ? row.getProperty("matricule").toString() : "";
                
                // Stocker nom et prénom séparément
                etudiantNomPrenomMap.put(matricule, new String[]{nom, prenom});
                // Pour rétrocompatibilité
                etudiantInfoMap.put(matricule, prenom + " " + nom);
                presenceMap.put(matricule, "absent");
                historiqueParEtudiant.put(matricule, new LinkedHashMap<>());
            }
            resultEtudiants.close();
            
        } catch (Exception e) {
            throw e;
        }
    }
    
    private void chargerTousLesRapportsSync() {
        try {
            if (matiereRid == null || matiereRid.isEmpty() || listeRid == null || listeRid.isEmpty()) {
                System.out.println("⚠️ Matière ou liste non définie");
                return;
            }
            
            String query = "SELECT idRapport, date, statut, presences FROM Rapport " +
                          "WHERE matiere = ? AND liste = ? " +
                          "ORDER BY date ASC";
            
            OResultSet result = db.query(query, matiereRid, listeRid);
            
            tousLesRapports.clear();
            
            while (result.hasNext()) {
                OResult row = result.next();
                String idRapport = row.getProperty("idRapport") != null ? 
                    row.getProperty("idRapport").toString() : "";
                
                String date = row.getProperty("date") != null ? 
                    row.getProperty("date").toString() : "Date inconnue";
                
                String statut = row.getProperty("statut") != null ? 
                    row.getProperty("statut").toString() : "INCONNU";
                
                Object presencesObj = row.getProperty("presences");
                String presencesStr = presencesObj != null ? presencesObj.toString() : "{}";
                
                Map<String, String> presences = parsePresencesOrienteDB(presencesStr);
                RapportHistorique rapport = new RapportHistorique(idRapport, date, statut, presences);
                tousLesRapports.add(rapport);
                
                for (Map.Entry<String, String> entry : presences.entrySet()) {
                    String matricule = entry.getKey();
                    String statutPresence = entry.getValue();
                    
                    if (historiqueParEtudiant.containsKey(matricule)) {
                        historiqueParEtudiant.get(matricule).put(rapport.dateFormatee, statutPresence);
                    }
                }
            }
            result.close();
            
        } catch (Exception e) {
            System.out.println("Erreur chargement rapports: " + e.getMessage());
            e.printStackTrace();
        }
    }
    
    private Map<String, String> parsePresencesOrienteDB(String presencesStr) {
        Map<String, String> presences = new HashMap<>();
        
        try {
            if (presencesStr == null || presencesStr.trim().isEmpty()) {
                return presences;
            }
            
            String clean = presencesStr.trim();
            clean = clean.replaceAll("^[\\{\\[\\(]+", "").replaceAll("[\\}\\]\\)]+$", "");
            
            Pattern pattern = Pattern.compile("\"([^\"]+)\"\\s*:\\s*\"([^\"]+)\"");
            Matcher matcher = pattern.matcher(clean);
            
            while (matcher.find()) {
                presences.put(matcher.group(1).trim(), matcher.group(2).trim());
            }
            
            if (presences.isEmpty()) {
                String[] pairs = clean.split(",");
                for (String pair : pairs) {
                    pair = pair.trim();
                    if (!pair.isEmpty()) {
                        String[] parts = pair.split(";");
                        if (parts.length == 2) {
                            String matricule = parts[0].replaceAll("[\"']", "").trim();
                            String statut = parts[1].replaceAll("[\"']", "").trim();
                            presences.put(matricule, statut);
                        }
                    }
                }
            }
        } catch (Exception e) {
            System.out.println("Erreur parsing: " + e.getMessage());
        }
        
        return presences;
    }
    
    // ==================== INTERFACE SAISIE ====================
    
    private void mettreAJourInterfaceAvecHistorique() {
        Platform.runLater(() -> {
            headerGrid.getChildren().clear();
            
            // Configuration des colonnes
            int colIndex = 0;
            
            // Numéro
            Label lblNum = new Label("#");
            lblNum.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                          "; -fx-pref-width: 40; -fx-alignment: center; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblNum, colIndex++, 0);
            
            // Nom (séparé du prénom)
            Label lblNom = new Label("Nom");
            lblNom.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                          "; -fx-pref-width: 120; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblNom, colIndex++, 0);
            
            // Prénom
            Label lblPrenom = new Label("Prénom");
            lblPrenom.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                             "; -fx-pref-width: 120; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblPrenom, colIndex++, 0);
            
            // Matricule
            Label lblMatricule = new Label("Matricule");
            lblMatricule.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                                "; -fx-pref-width: 100; -fx-alignment: center; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblMatricule, colIndex++, 0);
            
            // Dates historiques
            for (RapportHistorique rapport : tousLesRapports) {
                Label lblDate = new Label(rapport.dateFormatee);
                lblDate.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                               "; -fx-pref-width: 60; -fx-font-size: 10px; -fx-alignment: center; -fx-padding: 8 0;");
                lblDate.setTooltip(new Tooltip("Rapport: " + rapport.idRapport + "\n" + rapport.date));
                headerGrid.add(lblDate, colIndex++, 0);
            }
            
            // Aujourd'hui
            Label lblAuj = new Label("Auj.");
            lblAuj.setStyle("-fx-font-weight: bold; -fx-text-fill: " + PRIMARY_COLOR + 
                          "; -fx-pref-width: 50; -fx-font-size: 11px; -fx-alignment: center; -fx-padding: 8 0;");
            lblAuj.setTooltip(new Tooltip("Présence pour cette séance"));
            headerGrid.add(lblAuj, colIndex, 0);
            
            etudiantsContenu.getChildren().clear();
            
            int num = 1;
            for (Map.Entry<String, String[]> entry : etudiantNomPrenomMap.entrySet()) {
                String matricule = entry.getKey();
                String[] nomPrenom = entry.getValue();
                String nom = nomPrenom[0];
                String prenom = nomPrenom[1];
                
                HBox row = createEtudiantRowSaisie(nom, prenom, matricule, num);
                etudiantsContenu.getChildren().add(row);
                num++;
            }
            
            updateHeaderStats();
        });
    }
    
    private HBox createEtudiantRowSaisie(String nom, String prenom, String matricule, int numero) {
        HBox row = new HBox();
        row.setPadding(new Insets(8, 0, 8, 0));
        row.setAlignment(Pos.CENTER_LEFT);
        row.setPrefHeight(36);
        row.setStyle("-fx-background-color: #f8fafc; -fx-border-color: " + BORDER_COLOR + 
                    "; -fx-border-width: 0 0 1 0;");
        row.setId("row_" + matricule);
        
        // Numéro
        Label lblNum = new Label(String.valueOf(numero) + ".");
        lblNum.setStyle("-fx-font-size: 11px; -fx-font-weight: bold; -fx-text-fill: " + TEXT_SECONDARY + 
                       "; -fx-pref-width: 40; -fx-alignment: center;");
        
        // Nom
        Label lblNom = new Label(nom);
        lblNom.setStyle("-fx-font-size: 12px; -fx-text-fill: " + TEXT_PRIMARY + "; -fx-pref-width: 120;");
        
        // Prénom
        Label lblPrenom = new Label(prenom);
        lblPrenom.setStyle("-fx-font-size: 12px; -fx-text-fill: " + TEXT_PRIMARY + "; -fx-pref-width: 120;");
        
        // Matricule
        Label lblMat = new Label(matricule);
        lblMat.setStyle("-fx-font-size: 11px; -fx-text-fill: " + TEXT_SECONDARY + 
                       "; -fx-pref-width: 100; -fx-alignment: center;");
        
        row.getChildren().addAll(lblNum, lblNom, lblPrenom, lblMat);
        
        Map<String, String> historique = historiqueParEtudiant.getOrDefault(matricule, new LinkedHashMap<>());
        
        // Historique des séances
        for (RapportHistorique rapport : tousLesRapports) {
            String statut = historique.getOrDefault(rapport.dateFormatee, "-");
            
            Label lblStat = createClickableStatusLabel(
                matricule, 
                rapport.dateFormatee, 
                statut, 
                true,  // pour l'historique
                rapport.idRapport
            );
            lblStat.setPrefWidth(60);
            row.getChildren().add(lblStat);
        }
        
        // Aujourd'hui
        String statAuj = presenceMap.getOrDefault(matricule, "absent");
        Label lblAuj = createClickableStatusLabel(
            matricule,
            "aujourdhui", 
            statAuj, 
            false,  // pas pour l'historique
            null
        );
        lblAuj.setId("auj_" + matricule);
        lblAuj.setPrefWidth(50);
        row.getChildren().add(lblAuj);
        
        // Interactions
        row.setOnMouseEntered(e -> row.setStyle("-fx-background-color: #f0f9ff; -fx-border-color: " + 
                                              BORDER_COLOR + "; -fx-border-width: 0 0 1 0;"));
        row.setOnMouseExited(e -> {
            String bg = presenceMap.getOrDefault(matricule, "absent").equals("present") ? "#f0fdf4" : "#f8fafc";
            row.setStyle("-fx-background-color: " + bg + "; -fx-border-color: " + 
                        BORDER_COLOR + "; -fx-border-width: 0 0 1 0;");
        });
        row.setOnMouseClicked(e -> {
            if (e.getClickCount() == 2) {
                traiterScanRFID(matricule);
                if (rfidField != null) {
                    rfidField.requestFocus();
                }
            }
        });
        
        return row;
    }
    
    // ==================== INTERFACE VISUALISATION ====================
    
    private void mettreAJourInterfaceVisualisation() {
        Platform.runLater(() -> {
            headerGrid.getChildren().clear();
            
            // Configuration des colonnes
            int colIndex = 0;
            
            // Numéro
            Label lblNum = new Label("#");
            lblNum.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                          "; -fx-pref-width: 40; -fx-alignment: center; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblNum, colIndex++, 0);
            
            // Nom
            Label lblNom = new Label("Nom");
            lblNom.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                          "; -fx-pref-width: 150; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblNom, colIndex++, 0);
            
            // Prénom
            Label lblPrenom = new Label("Prénom");
            lblPrenom.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                             "; -fx-pref-width: 150; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblPrenom, colIndex++, 0);
            
            // Matricule
            Label lblMatricule = new Label("Matricule");
            lblMatricule.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                                "; -fx-pref-width: 100; -fx-alignment: center; -fx-font-size: 11px; -fx-padding: 8 0;");
            headerGrid.add(lblMatricule, colIndex++, 0);
            
            // Dates historiques
            for (RapportHistorique rapport : tousLesRapports) {
                Label lblDate = new Label(rapport.dateFormatee);
                lblDate.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                               "; -fx-pref-width: 80; -fx-font-size: 10px; -fx-alignment: center; -fx-padding: 8 0;");
                lblDate.setTooltip(new Tooltip("Rapport: " + rapport.idRapport));
                headerGrid.add(lblDate, colIndex++, 0);
            }
            
            // Total présences
            Label lblTotal = new Label("Présences");
            lblTotal.setStyle("-fx-font-weight: bold; -fx-text-fill: " + TEXT_PRIMARY + 
                             "; -fx-pref-width: 80; -fx-font-size: 11px; -fx-alignment: center; -fx-padding: 8 0;");
            lblTotal.setTooltip(new Tooltip("Nombre de présences"));
            headerGrid.add(lblTotal, colIndex, 0);
            
            etudiantsContenu.getChildren().clear();
            
            int num = 1;
            for (Map.Entry<String, String[]> entry : etudiantNomPrenomMap.entrySet()) {
                String matricule = entry.getKey();
                String[] nomPrenom = entry.getValue();
                String nom = nomPrenom[0];
                String prenom = nomPrenom[1];
                
                HBox row = createEtudiantRowVisualisation(nom, prenom, matricule, num);
                etudiantsContenu.getChildren().add(row);
                num++;
            }
        });
    }
    
    private HBox createEtudiantRowVisualisation(String nom, String prenom, String matricule, int numero) {
        HBox row = new HBox();
        row.setPadding(new Insets(8, 0, 8, 0));
        row.setAlignment(Pos.CENTER_LEFT);
        row.setPrefHeight(36);
        row.setStyle("-fx-background-color: #f8fafc; -fx-border-color: " + BORDER_COLOR + 
                    "; -fx-border-width: 0 0 1 0;");
        
        // Numéro
        Label lblNum = new Label(String.valueOf(numero) + ".");
        lblNum.setStyle("-fx-font-size: 11px; -fx-font-weight: bold; -fx-text-fill: " + TEXT_SECONDARY + 
                       "; -fx-pref-width: 40; -fx-alignment: center;");
        
        // Nom
        Label lblNom = new Label(nom);
        lblNom.setStyle("-fx-font-size: 12px; -fx-text-fill: " + TEXT_PRIMARY + "; -fx-pref-width: 150;");
        
        // Prénom
        Label lblPrenom = new Label(prenom);
        lblPrenom.setStyle("-fx-font-size: 12px; -fx-text-fill: " + TEXT_PRIMARY + "; -fx-pref-width: 150;");
        
        // Matricule
        Label lblMat = new Label(matricule);
        lblMat.setStyle("-fx-font-size: 11px; -fx-text-fill: " + TEXT_SECONDARY + 
                       "; -fx-pref-width: 100; -fx-alignment: center;");
        
        row.getChildren().addAll(lblNum, lblNom, lblPrenom, lblMat);
        
        Map<String, String> historique = historiqueParEtudiant.getOrDefault(matricule, new LinkedHashMap<>());
        
        int presents = 0;
        
        for (RapportHistorique rapport : tousLesRapports) {
            String statut = historique.getOrDefault(rapport.dateFormatee, "-");
            
            // Utiliser "P" pour présent et "A" pour absent
            String displayText = statut.equals("present") ? "P" : 
                               statut.equals("absent") ? "A" : "-";
            
            Label lblStat = new Label(displayText);
            String color = statut.equals("present") ? SUCCESS_COLOR : 
                          statut.equals("absent") ? ERROR_COLOR : TEXT_SECONDARY;
            lblStat.setStyle("-fx-text-fill: " + color + "; -fx-pref-width: 80; " +
                           "-fx-alignment: center; -fx-font-size: 12px; -fx-font-weight: bold;");
            lblStat.setTooltip(new Tooltip(rapport.dateFormatee + ": " + 
                                          (statut.equals("present") ? "Présent" : 
                                           statut.equals("absent") ? "Absent" : "Non enregistré")));
            
            if ("present".equals(statut)) presents++;
            
            row.getChildren().add(lblStat);
        }
        
        // Nombre de présences
        Label lblPresenceCount = new Label(presents + "");
        lblPresenceCount.setStyle("-fx-font-size: 12px; -fx-font-weight: bold; " +
                                "-fx-text-fill: " + (presents > 0 ? SUCCESS_COLOR : TEXT_SECONDARY) + 
                                "; -fx-pref-width: 80; -fx-alignment: center;");
        lblPresenceCount.setTooltip(new Tooltip("Présent " + presents + " fois sur " + 
                                              tousLesRapports.size() + " séances"));
        row.getChildren().add(lblPresenceCount);
        
        row.setOnMouseEntered(e -> row.setStyle("-fx-background-color: #f0f9ff; -fx-border-color: " + 
                                              BORDER_COLOR + "; -fx-border-width: 0 0 1 0;"));
        row.setOnMouseExited(e -> row.setStyle("-fx-background-color: #f8fafc; -fx-border-color: " + 
                                             BORDER_COLOR + "; -fx-border-width: 0 0 1 0;"));
        
        return row;
    }
    
    // ==================== METHODES COMMUNES ====================
    
    private Label createClickableStatusLabel(String matricule, String dateKey, String currentStatus, 
                                            boolean isHistorique, String rapportId) {
        // Utiliser "P" pour présent et "A" pour absent
        String displayText;
        switch (currentStatus) {
            case "present": displayText = "P"; break;
            case "absent": displayText = "A"; break;
            default: displayText = "-"; break;
        }
        
        Label label = new Label(displayText);
        
        String bgColor;
        String textColor;
        String borderColor = BORDER_COLOR;
        
        if (displayText.equals("P")) {
            bgColor = "#f0fdf4";  // vert clair
            textColor = SUCCESS_COLOR;
        } else if (displayText.equals("A")) {
            bgColor = "#fef2f2";  // rouge clair
            textColor = ERROR_COLOR;
        } else {
            bgColor = "#f8fafc";  // gris clair
            textColor = TEXT_SECONDARY;
        }
        
        label.setStyle("-fx-font-size: 12px" + 
                      "; -fx-font-weight: bold; -fx-text-fill: " + textColor + 
                      "; -fx-alignment: center; -fx-background-color: " + bgColor + 
                      "; -fx-border-color: " + borderColor + "; -fx-border-width: 1;" +
                      "; -fx-border-radius: 4; -fx-background-radius: 4; -fx-padding: 4 0;");
        
        // Tooltip
        String tooltipText;
        if (isHistorique) {
            tooltipText = dateKey + ": " + 
                         (currentStatus.equals("present") ? "Présent" : 
                          currentStatus.equals("absent") ? "Absent" : "Non enregistré") +
                         "\n(Rapport: " + rapportId + ")\nCliquez pour modifier";
        } else {
            tooltipText = "Aujourd'hui: " + 
                         (currentStatus.equals("present") ? "Présent" : "Absent") +
                         "\nCliquez pour modifier";
        }
        label.setTooltip(new Tooltip(tooltipText));
        
        // Gestion du clic pour modifier manuellement
        if (mode == Mode.SAISIE) {
            label.setOnMouseClicked(event -> {
                if (event.getButton() == MouseButton.PRIMARY) {
                    if (isHistorique) {
                        String newStatus = cycleStatusHistorique(currentStatus);
                        updateHistoricalStatus(matricule, dateKey, newStatus, rapportId);
                    } else {
                        String newStatus = currentStatus.equals("present") ? "absent" : "present";
                        presenceMap.put(matricule, newStatus);
                        updateEtudiantRowUI(matricule, newStatus);
                        
                        String[] nomPrenom = etudiantNomPrenomMap.get(matricule);
                        String prenom = nomPrenom != null && nomPrenom.length > 1 ? nomPrenom[1] : "";
                        String statutIcon = newStatus.equals("present") ? "P " : "A ";
                        lblDernierScan.setText(statutIcon + prenom + " (modifié)");
                        lblDernierScan.setStyle("-fx-text-fill: " + 
                            (newStatus.equals("present") ? SUCCESS_COLOR : ERROR_COLOR) + ";");
                        
                        updateHeaderStats();
                    }
                }
            });
        }
        
        return label;
    }
    
    private String cycleStatusHistorique(String currentStatus) {
        switch (currentStatus) {
            case "present": return "absent";
            case "absent": return "-";
            case "-": return "present";
            default: return "present";
        }
    }
    
    private void updateHistoricalStatus(String matricule, String dateKey, String newStatus, String rapportId) {
        try {
            System.out.println("Mise à jour historique - Matricule: " + matricule + 
                             ", Date: " + dateKey + ", Nouveau statut: " + newStatus);
            
            // Trouver le rapport correspondant
            for (RapportHistorique rapport : tousLesRapports) {
                if (rapport.idRapport.equals(rapportId)) {
                    Map<String, String> presences = rapport.presences;
                    
                    if (newStatus.equals("-")) {
                        presences.remove(matricule);
                    } else {
                        presences.put(matricule, newStatus);
                    }
                    
                    // Convertir en format OrientDB
                    StringBuilder presencesStr = new StringBuilder("{");
                    boolean first = true;
                    for (Map.Entry<String, String> entry : presences.entrySet()) {
                        if (!first) presencesStr.append(",");
                        presencesStr.append("\"").append(entry.getKey()).append("\":\"")
                                   .append(entry.getValue()).append("\"");
                        first = false;
                    }
                    presencesStr.append("}");
                    
                    // Mettre à jour dans la base de données
                    String query = "UPDATE Rapport SET presences = ? WHERE idRapport = ?";
                    db.command(query, presencesStr.toString(), rapportId);
                    
                    System.out.println("✅ Historique mis à jour pour le rapport " + rapportId);
                    
                    // Mettre à jour l'interface
                    Platform.runLater(() -> {
                        historiqueParEtudiant.get(matricule).put(dateKey, newStatus.equals("-") ? null : newStatus);
                        chargerDonnees();  // Recharger pour afficher les changements
                    });
                    
                    break;
                }
            }
            
        } catch (Exception e) {
            e.printStackTrace();
            System.out.println("❌ Erreur lors de la mise à jour de l'historique: " + e.getMessage());
        }
    }
    
    private void traiterScanRFID(String matricule) {
        if (mode != Mode.SAISIE) return;
        
        try {
            if (!etudiantNomPrenomMap.containsKey(matricule)) {
                Platform.runLater(() -> {
                    lblDernierScan.setText("A Non trouvé: " + matricule);
                    lblDernierScan.setStyle("-fx-text-fill: " + ERROR_COLOR + ";");
                });
                return;
            }
            
            String ancienStatut = presenceMap.getOrDefault(matricule, "absent");
            String nouveauStatut = ancienStatut.equals("present") ? "absent" : "present";
            
            presenceMap.put(matricule, nouveauStatut);
            
            if (nouveauStatut.equals("present")) {
                presenceTimeMap.put(matricule, LocalDateTime.now());
            } else {
                presenceTimeMap.remove(matricule);
            }
            
            String[] nomPrenom = etudiantNomPrenomMap.get(matricule);
            String prenom = nomPrenom != null && nomPrenom.length > 1 ? nomPrenom[1] : "";
            
            Platform.runLater(() -> {
                updateEtudiantRowUI(matricule, nouveauStatut);
                
                String statutIcon = nouveauStatut.equals("present") ? "P " : "A ";
                lblDernierScan.setText(statutIcon + prenom);
                lblDernierScan.setStyle("-fx-text-fill: " + 
                    (nouveauStatut.equals("present") ? SUCCESS_COLOR : ERROR_COLOR) + ";");
                
                if (rfidField != null) {
                    rfidField.requestFocus();
                }
                
                updateHeaderStats();
            });
            
        } catch (Exception e) {
            e.printStackTrace();
            Platform.runLater(() -> {
                lblDernierScan.setText("A Erreur: " + e.getMessage());
                lblDernierScan.setStyle("-fx-text-fill: " + ERROR_COLOR + ";");
            });
        }
    }
    
    private void updateEtudiantRowUI(String matricule, String statut) {
        if (mode != Mode.SAISIE) return;
        
        Platform.runLater(() -> {
            for (javafx.scene.Node node : etudiantsContenu.getChildren()) {
                if (node instanceof HBox) {
                    HBox row = (HBox) node;
                    if (row.getId() != null && row.getId().equals("row_" + matricule)) {
                        // Trouver le label "Aujourd'hui"
                        for (javafx.scene.Node child : row.getChildren()) {
                            if (child instanceof Label) {
                                Label label = (Label) child;
                                if (label.getId() != null && label.getId().equals("auj_" + matricule)) {
                                    // Mettre à jour le texte et le style
                                    String displayText = statut.equals("present") ? "P" : "A";
                                    label.setText(displayText);
                                    
                                    String bgColor = statut.equals("present") ? "#f0fdf4" : "#fef2f2";
                                    String textColor = statut.equals("present") ? SUCCESS_COLOR : ERROR_COLOR;
                                    
                                    label.setStyle("-fx-font-size: 12px; -fx-font-weight: bold; " +
                                                 "-fx-text-fill: " + textColor + "; -fx-alignment: center; " +
                                                 "-fx-background-color: " + bgColor + "; -fx-border-color: " + 
                                                 BORDER_COLOR + "; -fx-border-width: 1;" +
                                                 "; -fx-border-radius: 4; -fx-background-radius: 4; -fx-padding: 4 0;");
                                    
                                    label.setTooltip(new Tooltip("Aujourd'hui: " + 
                                        (statut.equals("present") ? "Présent" : "Absent") +
                                        "\nCliquez pour modifier"));
                                }
                            }
                        }
                        
                        // Mettre à jour la couleur de fond de la ligne
                        String bg = statut.equals("present") ? "#f0fdf4" : "#f8fafc";
                        row.setStyle("-fx-background-color: " + bg + "; -fx-border-color: " + 
                                    BORDER_COLOR + "; -fx-border-width: 0 0 1 0;");
                        break;
                    }
                }
            }
            updateHeaderStats();
        });
    }
    
    private void updateHeaderStats() {
        if (mode != Mode.SAISIE) return;
        
        Platform.runLater(() -> {
            int present = 0;
            for (String statut : presenceMap.values()) {
                if (statut.equals("present")) present++;
            }
            int total = presenceMap.size();
            
            // Mettre à jour les statistiques dans le header
            Label statsMini = (Label) getScene().getRoot().lookup("#statsMini");
            if (statsMini != null) {
                statsMini.setText(present + "/" + total);
                statsMini.setStyle("-fx-font-size: 14px; -fx-text-fill: " + 
                    (present > 0 ? SUCCESS_COLOR : TEXT_SECONDARY) + "; " +
                    "-fx-font-weight: 500;");
            }
        });
    }
    
    // ==================== METHODES SAISIE ====================
    
    private void startTimers() {
        if (mode != Mode.SAISIE) return;
        
        // Timer pour afficher le temps écoulé
        Timer timeUpdateTimer = new Timer();
        timeUpdateTimer.schedule(new TimerTask() {
            @Override
            public void run() {
                Platform.runLater(() -> {
                    Duration duree = Duration.between(debutSaisie, LocalDateTime.now());
                    long minutes = duree.toMinutes();
                    long secondes = duree.minusMinutes(minutes).getSeconds();
                    
                    String tempsFormate = String.format("%02d:%02d", minutes, secondes);
                    lblTempsEcoule.setText(tempsFormate);
                    
                    // Changer la couleur après 2 minutes (au lieu de 30)
                    if (minutes >= 2) {
                        lblTempsEcoule.setStyle("-fx-font-size: 12px; -fx-text-fill: " + ERROR_COLOR + 
                                              "; -fx-padding: 2 8; -fx-background-color: " + ERROR_COLOR + "15; " +
                                              "-fx-background-radius: 12; -fx-font-weight: 500;");
                        lblTempsEcoule.setTooltip(new Tooltip("Temps écoulé: " + tempsFormate + 
                                                             "\nSauvegarde automatique déclenchée!"));
                    }
                });
            }
        }, 0, 1000); // Mise à jour chaque seconde
        
        // Timer pour sauvegarde automatique après 2 minutes (au lieu de 30)
        autoSaveTimer = new Timer();
        autoSaveTimer.schedule(new TimerTask() {
            @Override
            public void run() {
                Platform.runLater(() -> {
                    System.out.println("⏰ 2 minutes écoulées - Sauvegarde automatique");
                    enregistrerSemaineAutomatiquement();
                });
            }
        }, 2 * 60 * 1000); // 2 minutes en millisecondes (au lieu de 30)
    }
    
    private void enregistrerSemaine() {
        if (mode != Mode.SAISIE) return;
        
        try {
            stopTimers();
            savePresencesToDatabase("SAISI_SEMAINE");
            
        } catch (Exception e) {
            e.printStackTrace();
            Alert alert = new Alert(Alert.AlertType.ERROR);
            alert.setTitle("Erreur");
            alert.setHeaderText("Échec de l'enregistrement");
            alert.setContentText(e.getMessage());
            alert.showAndWait();
        }
    }
    
    private void enregistrerSemaineAutomatiquement() {
        if (mode != Mode.SAISIE) return;
        
        try {
            stopTimers();
            savePresencesToDatabase("AUTO_SAISI_SEMAINE");
            
            Platform.runLater(() -> {
                Alert alert = new Alert(Alert.AlertType.INFORMATION);
                alert.setTitle("Sauvegarde automatique");
                alert.setHeaderText("Sauvegarde effectuée");
                alert.setContentText("Les présences ont été automatiquement sauvegardées après 2 minutes.");
                alert.showAndWait();
                
                closeDialog();
            });
            
        } catch (Exception e) {
            e.printStackTrace();
            Platform.runLater(() -> {
                Alert alert = new Alert(Alert.AlertType.ERROR);
                alert.setTitle("Erreur");
                alert.setHeaderText("Échec de la sauvegarde automatique");
                alert.setContentText(e.getMessage());
                alert.showAndWait();
            });
        }
    }
    
    private void savePresencesToDatabase(String statut) throws Exception {
        DateTimeFormatter dtf = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
        String now = dtf.format(LocalDateTime.now());
        
        StringBuilder presencesStr = new StringBuilder("{");
        boolean first = true;
        for (Map.Entry<String, String> entry : presenceMap.entrySet()) {
            if (!first) presencesStr.append(",");
            presencesStr.append("\"").append(entry.getKey()).append("\":\"")
                       .append(entry.getValue()).append("\"");
            first = false;
        }
        presencesStr.append("}");
        
        int idRapport = (int) (System.currentTimeMillis() % 1000000);
        String nomRapport = "Rapport_cal_" + LocalDateTime.now().format(
            DateTimeFormatter.ofPattern("yyyy-MM-dd"));
        
        String query = "INSERT INTO Rapport SET idRapport = ?, date = ?, " +
                      "nomRapport = ?, matiere = ?, Seance = ?, liste = ?, " +
                      "presences = ?, statut = ?";
        
        db.command(query, idRapport, now, nomRapport, matiereRid, 
                  seanceRid, listeRid, presencesStr.toString(), statut);
        
        int present = 0, absent = 0;
        for (String s : presenceMap.values()) {
            if (s.equals("present")) present++; else absent++;
        }
        
        Alert alert = new Alert(Alert.AlertType.INFORMATION);
        alert.setTitle("Succès");
        alert.setHeaderText("Rapport enregistré (" + statut + ")");
        alert.setContentText("ID: " + idRapport + "\nDate: " + now + 
                           "\nTotal: " + presenceMap.size() + 
                           "\nPrésents: " + present + "\nAbsents: " + absent);
        alert.showAndWait();
        
        if (statut.equals("SAISI_SEMAINE")) {
            closeDialog();
        }
    }
    
    private void stopTimers() {
        if (absenceTimer != null) {
            absenceTimer.cancel();
            absenceTimer = null;
        }
        if (autoSaveTimer != null) {
            autoSaveTimer.cancel();
            autoSaveTimer = null;
        }
    }
    
    // ==================== METHODES VISUALISATION ====================
    
    private void exporterVersExcel() {
        FileChooser fileChooser = new FileChooser();
        fileChooser.setTitle("Exporter vers Excel");
        fileChooser.getExtensionFilters().addAll(
            new FileChooser.ExtensionFilter("Fichiers Excel", "*.xlsx"),
            new FileChooser.ExtensionFilter("Tous les fichiers", "*.*")
        );
        
        String defaultName = "Presences_" + vraiNomMatiere.replaceAll("[^a-zA-Z0-9]", "_") + 
                           "_" + vraiNomSalle.replaceAll("[^a-zA-Z0-9]", "_") + 
                           "_" + LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd_HHmm")) + ".xlsx";
        fileChooser.setInitialFileName(defaultName);
        
        File file = fileChooser.showSaveDialog(this);
        
        if (file != null) {
            executorService.execute(() -> {
                try {
                    Platform.runLater(() -> {
                        progressIndicator.setVisible(true);
                        lblLoading.setText("Exportation en cours...");
                        ((HBox) progressIndicator.getParent()).setVisible(true);
                    });
                    
                    Workbook workbook = new XSSFWorkbook();
                    Sheet sheet = workbook.createSheet("Présences");
                    
                    CellStyle headerStyle = workbook.createCellStyle();
                    headerStyle.setFillForegroundColor(IndexedColors.GREY_25_PERCENT.getIndex());
                    headerStyle.setFillPattern(FillPatternType.SOLID_FOREGROUND);
                    headerStyle.setBorderBottom(BorderStyle.THIN);
                    headerStyle.setBorderTop(BorderStyle.THIN);
                    headerStyle.setBorderLeft(BorderStyle.THIN);
                    headerStyle.setBorderRight(BorderStyle.THIN);
                    Font headerFont = workbook.createFont();
                    headerFont.setBold(true);
                    headerStyle.setFont(headerFont);
                    headerStyle.setAlignment(HorizontalAlignment.CENTER);
                    
                    CellStyle presentStyle = workbook.createCellStyle();
                    presentStyle.setFillForegroundColor(IndexedColors.LIGHT_GREEN.getIndex());
                    presentStyle.setFillPattern(FillPatternType.SOLID_FOREGROUND);
                    presentStyle.setBorderBottom(BorderStyle.THIN);
                    presentStyle.setBorderTop(BorderStyle.THIN);
                    presentStyle.setBorderLeft(BorderStyle.THIN);
                    presentStyle.setBorderRight(BorderStyle.THIN);
                    presentStyle.setAlignment(HorizontalAlignment.CENTER);
                    
                    CellStyle absentStyle = workbook.createCellStyle();
                    absentStyle.setFillForegroundColor(IndexedColors.CORAL.getIndex());
                    absentStyle.setFillPattern(FillPatternType.SOLID_FOREGROUND);
                    absentStyle.setBorderBottom(BorderStyle.THIN);
                    absentStyle.setBorderTop(BorderStyle.THIN);
                    absentStyle.setBorderLeft(BorderStyle.THIN);
                    absentStyle.setBorderRight(BorderStyle.THIN);
                    absentStyle.setAlignment(HorizontalAlignment.CENTER);
                    
                    int rowNum = 0;
                    Row tableHeader = sheet.createRow(rowNum++);
                    String[] headers = {"#", "Nom", "Prénom", "Matricule"};
                    
                    for (int i = 0; i < headers.length; i++) {
                        org.apache.poi.ss.usermodel.Cell cell = tableHeader.createCell(i);
                        cell.setCellValue(headers[i]);
                        cell.setCellStyle(headerStyle);
                    }
                    
                    int colNum = headers.length;
                    for (RapportHistorique rapport : tousLesRapports) {
                        org.apache.poi.ss.usermodel.Cell cell = tableHeader.createCell(colNum);
                        cell.setCellValue(rapport.dateFormatee);
                        cell.setCellStyle(headerStyle);
                        colNum++;
                    }
                    
                    org.apache.poi.ss.usermodel.Cell cell = tableHeader.createCell(colNum);
                    cell.setCellValue("Présences");
                    cell.setCellStyle(headerStyle);
                    
                    int studentNum = 1;
                    for (Map.Entry<String, String[]> entry : etudiantNomPrenomMap.entrySet()) {
                        String matricule = entry.getKey();
                        String[] nomPrenom = entry.getValue();
                        String nom = nomPrenom != null && nomPrenom.length > 0 ? nomPrenom[0] : "";
                        String prenom = nomPrenom != null && nomPrenom.length > 1 ? nomPrenom[1] : "";
                        
                        Row row = sheet.createRow(rowNum++);
                        row.createCell(0).setCellValue(studentNum);
                        row.createCell(1).setCellValue(nom);
                        row.createCell(2).setCellValue(prenom);
                        row.createCell(3).setCellValue(matricule);
                        
                        Map<String, String> historique = historiqueParEtudiant.getOrDefault(matricule, new LinkedHashMap<>());
                        
                        int presents = 0;
                        colNum = 4;
                        
                        for (RapportHistorique rapport : tousLesRapports) {
                            String statut = historique.getOrDefault(rapport.dateFormatee, "-");
                            org.apache.poi.ss.usermodel.Cell presenceCell = row.createCell(colNum);
                            
                            if ("present".equals(statut)) {
                                presenceCell.setCellValue("P");
                                presenceCell.setCellStyle(presentStyle);
                                presents++;
                            } else if ("absent".equals(statut)) {
                                presenceCell.setCellValue("A");
                                presenceCell.setCellStyle(absentStyle);
                            } else {
                                presenceCell.setCellValue("-");
                            }
                            
                            colNum++;
                        }
                        
                        org.apache.poi.ss.usermodel.Cell countCell = row.createCell(colNum);
                        countCell.setCellValue(presents + "");
                        
                        CellStyle countStyle = workbook.createCellStyle();
                        countStyle.setBorderBottom(BorderStyle.THIN);
                        countStyle.setBorderTop(BorderStyle.THIN);
                        countStyle.setBorderLeft(BorderStyle.THIN);
                        countStyle.setBorderRight(BorderStyle.THIN);
                        countStyle.setAlignment(HorizontalAlignment.CENTER);
                        Font countFont = workbook.createFont();
                        countFont.setBold(true);
                        countStyle.setFont(countFont);
                        
                        if (presents > 0) {
                            countStyle.setFillForegroundColor(IndexedColors.LIGHT_GREEN.getIndex());
                        } else {
                            countStyle.setFillForegroundColor(IndexedColors.GREY_25_PERCENT.getIndex());
                        }
                        countStyle.setFillPattern(FillPatternType.SOLID_FOREGROUND);
                        countCell.setCellStyle(countStyle);
                        
                        studentNum++;
                    }
                    
                    for (int i = 0; i < colNum + 1; i++) {
                        sheet.autoSizeColumn(i);
                    }
                    
                    try (FileOutputStream fileOut = new FileOutputStream(file)) {
                        workbook.write(fileOut);
                        workbook.close();
                        
                        Platform.runLater(() -> {
                            progressIndicator.setVisible(false);
                            ((HBox) progressIndicator.getParent()).setVisible(false);
                            showAlert("Succès", "Exportation réussie!\nFichier: " + file.getName(), 
                                    Alert.AlertType.INFORMATION);
                        });
                    }
                    
                } catch (Exception e) {
                    Platform.runLater(() -> {
                        progressIndicator.setVisible(false);
                        ((HBox) progressIndicator.getParent()).setVisible(false);
                        showAlert("Erreur", "Erreur lors de l'exportation: " + e.getMessage(), 
                                Alert.AlertType.ERROR);
                    });
                }
            });
        }
    }
    
    // ==================== METHODES UTILITAIRES ====================
    
    private void closeDialog() {
        stopTimers();
        if (executorService != null) {
            executorService.shutdown();
        }
        close();
    }
    
    private void afficherMessageVide(String msg) {
        Platform.runLater(() -> {
            Label lbl = new Label(msg);
            lbl.setStyle("-fx-font-size: 12px; -fx-text-fill: " + TEXT_SECONDARY + 
                        "; -fx-padding: 20; -fx-alignment: center;");
            etudiantsContenu.getChildren().add(lbl);
        });
    }
    
    private void afficherErreur(Exception e) {
        Platform.runLater(() -> {
            Label lbl = new Label("❌ Erreur: " + e.getMessage());
            lbl.setStyle("-fx-text-fill: " + ERROR_COLOR + "; -fx-font-size: 11px; " +
                       "-fx-padding: 10; -fx-alignment: center;");
            etudiantsContenu.getChildren().add(lbl);
        });
    }
    
    private void showAlert(String titre, String message, Alert.AlertType type) {
        Alert alert = new Alert(type);
        alert.setTitle(titre);
        alert.setHeaderText(null);
        alert.setContentText(message);
        alert.showAndWait();
    }
}
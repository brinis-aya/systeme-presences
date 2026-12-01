
// App.java
import javafx.application.Application;
import javafx.stage.Stage;
import Utils.DatabaseManager;
import View.AuthentificationView;

public class App extends Application {
    
    @Override
    public void start(Stage primaryStage) {
        // Initialiser le gestionnaire de base de données
        DatabaseManager.getInstance();
        
        // Lancer la vue d'authentification
        AuthentificationView authentificationView = new AuthentificationView();
        authentificationView.start(primaryStage);
    }
    
    @Override
    public void stop() {
        // Fermer la connexion à la base de données
        DatabaseManager.getInstance().fermerConnexion();
    }

    public static void main(String[] args) {
        launch(args);
    }
}
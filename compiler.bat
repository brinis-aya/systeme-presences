@echo off
echo ================================
echo Compilation du projet JavaFX...
echo ================================

javac --module-path lib/javafx-sdk-17.0.17/lib ^
--add-modules javafx.controls,javafx.fxml ^
-cp "lib/*" ^
-d bin ^
src\DAO\*.java ^
src\Model\*.java ^
src\Controller\*.java ^
src\Utils\*.java ^
src\View\*.java ^
src\View\Panels\*.java ^
src\View\Dialogs\*.java ^
src\App.java

IF ERRORLEVEL 1 (
    echo.
    echo ❌ ERREUR DE COMPILATION
    pause
    exit /b
)

echo.
echo ================================
echo Lancement de l'application...
echo ================================

java --module-path lib/javafx-sdk-17.0.17/lib ^
--add-modules javafx.controls,javafx.fxml ^
-cp "bin;lib/*" ^
App

pause

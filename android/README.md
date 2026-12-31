# Application Android

Application Java (Camera2) : aperçu caméra, bouton « Prendre une photo », enregistrement dans la galerie, envoi au serveur (`POST /reconnaitre`) et affichage du nom reconnu.

## Récupérer l'APK sans installer Android Studio
Le dépôt contient un projet Android complet et une fabrication automatique (GitHub Actions) :

1. Sur GitHub, onglet **Actions**, ouvrir la dernière exécution « Fabriquer l'APK Android ».
2. En bas de la page, dans **Artifacts**, télécharger `app-debug-apk` (un zip contenant `app-debug.apk`).
3. Copier `app-debug.apk` sur le téléphone et l'installer (autoriser l'installation d'applications inconnues).

Pour relancer une fabrication : onglet Actions, **Fabriquer l'APK Android**, bouton **Run workflow**.
Chaque fabrication signe l'APK avec une clé de test différente : désinstaller l'ancienne version avant d'installer la nouvelle.

## Adresse du serveur
Dans `app/src/main/java/com/example/myapplication/MainActivity.java`, la constante `ADRESSE_SERVEUR` vise le serveur en ligne.
Pour un serveur local (PC sur le même Wi-Fi), la remplacer par `"http://IP_DU_PC:5000/reconnaitre"` (sans espace) et pousser le changement : l'APK est refabriqué.
Les délais d'attente sont longs (70 et 90 secondes) car un serveur gratuit en ligne peut mettre une minute à se réveiller.

## Avec Android Studio (facultatif)
Ouvrir le dossier `android/` dans Android Studio (**Open**), puis **Run** ou **Build > Build APK(s)**.

## Remarques
- `usesCleartextTraffic="true"` autorise aussi le HTTP non chiffré (serveur local) : à retirer pour un vrai usage.
- Au premier lancement, accepter la permission caméra.

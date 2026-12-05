# Application Android

Application Java (Camera2) : aperçu caméra, bouton « Prendre une photo », enregistrement dans la galerie, envoi au serveur (`POST /reconnaitre`) et affichage du nom reconnu.

## Créer le projet dans Android Studio
1. **New Project > Empty Views Activity**, langage **Java**, package `com.example.myapplication`, minSdk 21.
2. Remplacer les fichiers du projet par ceux de ce dossier :
   - `app/src/main/java/com/example/myapplication/MainActivity.java`
   - `app/src/main/res/layout/activity_main.xml`
   - `app/src/main/AndroidManifest.xml` (permissions caméra et Internet, `usesCleartextTraffic`)
3. Dans `MainActivity.java`, remplacer `ADRESSE_IP_DU_SERVEUR` par l'adresse du PC serveur, **sans espace** :
   `"http://192.168.1.20:5000/reconnaitre"` (exemple).
4. Brancher l'appareil (débogage USB activé) et cliquer sur **Run**, ou générer l'APK : **Build > Build APK(s)**.

## Remarques
- L'appareil et le PC serveur doivent être sur le même réseau Wi-Fi.
- `usesCleartextTraffic="true"` autorise le HTTP non chiffré : acceptable pour un test en réseau local, à remplacer par HTTPS pour un vrai usage.
- Au premier lancement, accepter la permission caméra.

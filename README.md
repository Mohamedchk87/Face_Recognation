# Reconnaissance de personnes par tablette Android : ACP vs réseau de neurones

> Projet PROJ942 (Polytech), équipe de 4 étudiants.
> On prend une photo avec une tablette Android, un serveur Python reconnaît la personne et renvoie son nom à l'écran.
> Le projet compare **deux méthodes de reconnaissance** sur notre propre dataset : une **ACP** (eigenfaces, méthode classique) et un **réseau de neurones pré-entraîné** (OpenCV YuNet + SFace).

## En bref

| | ACP (eigenfaces) | IA (YuNet + SFace) |
|---|---|---|
| Idée | Résumer chaque photo par quelques nombres calculés **sur notre dataset** | Utiliser un réseau **déjà entraîné sur des millions de visages** |
| Entraînement | Nécessaire (calcul sur nos photos) | Aucun : on calcule juste l'empreinte de chaque photo |
| Ajouter une personne | Recalculer le modèle | Ajouter son empreinte à la liste |
| Prétraitement | Niveaux de gris 100x100, recadrage carré | Détection du visage + alignement automatiques |
| Précision mesurée (mêmes images, voir plus bas) | **81,8 %** (84,8 % avec recadrage carré) | **100 %** sur 33 photos testées |
| Temps de calcul par photo (CPU de portable) | environ 54 ms | environ 130 ms (détection du visage incluse) |
| Taille du modèle | quelques Mo | environ 37 Mo (deux fichiers ONNX) |

Les deux méthodes sont notées sur **exactement les mêmes images** (script `comparaison/comparer.py`). Le dataset est petit : lire les précautions de la section [Résultats](#résultats-et-limites).

## Comment ça marche

```mermaid
flowchart LR
    A[Tablette Android<br/>photo Camera2] -- "POST /reconnaitre<br/>(image JPEG)" --> B[Serveur Flask<br/>PC Ubuntu]
    B --> C{Modèle}
    C -->|ACP| D[Projection + plus proche voisin]
    C -->|IA| E[Empreinte 128 nombres<br/>+ similarité cosinus]
    D --> F[Nom + score en JSON]
    E --> F
    F --> A
```

1. L'application Android prend la photo (Camera2), l'enregistre dans la galerie et l'envoie en HTTP au serveur.
2. Le serveur Flask sauvegarde la photo et la passe au module de reconnaissance.
3. Le module compare la photo aux personnes connues et renvoie du JSON : `{"nom": "...", "score": 0.7}`.
4. La tablette affiche `Resultat : <nom> (score ...)`.

## Les deux méthodes expliquées simplement

### ACP (analyse en composantes principales, « eigenfaces »)
- Chaque photo est passée en niveaux de gris, redimensionnée en 100x100 pixels et transformée en une longue liste de 10 000 nombres.
- L'ACP calcule l'« image moyenne » et les directions qui expliquent le mieux les différences entre visages de notre dataset.
- Chaque photo devient un petit point dans cet espace réduit. Pour reconnaître une nouvelle photo, on la projette de la même façon et on cherche le **point connu le plus proche**.
- Point faible : le modèle ne connaît que nos photos. Il est sensible à la lumière, à la pose et à l'appareil photo (c'est pour cela qu'il se trompe plus sur les photos de la tablette).

### IA : YuNet + SFace (OpenCV)
- **YuNet** trouve le visage dans la photo, **SFace** le transforme en une « empreinte » de 128 nombres.
- Deux photos de la même personne donnent des empreintes proches (similarité cosinus élevée).
- On compare l'empreinte de la photo à celles du dataset et on garde la plus proche.
- Point fort : le réseau a déjà appris à ignorer la lumière et la pose, donc il généralise mieux avec peu de photos.

## Résultats et limites

Évaluation « une photo laissée de côté » : pour chaque photo, on retire la photo, on prépare le modèle avec toutes les autres, puis on regarde si la personne reconnue est la bonne. Les deux méthodes sont notées sur les **mêmes 34 images** (33 testées, voir plus bas), avec `comparaison/comparer.py`.

| Méthode | Précision globale | Personne 1 | Personne 2 | Personne 3 | Personne 4 | Temps / photo |
|---|---|---|---|---|---|---|
| ACP (de base) | **81,8 %** | 62 % | 100 % | 100 % | 40 % | 54 ms |
| ACP (carré central) | **84,8 %** | 75 % | 100 % | 100 % | 40 % | 54 ms |
| IA (YuNet + SFace) | **100 %** | 100 % | 100 % | 100 % | 100 % | 130 ms |

Ce qu'on en retient :
- Sur ce dataset, l'IA ne fait aucune erreur, alors que l'ACP se trompe surtout sur les deux personnes qui ont le moins de photos (40 % et 62 %).
- L'ACP est plus rapide (54 ms contre 130 ms par photo sur un CPU de portable, détection du visage comprise pour l'IA), mais les deux sont largement assez rapides pour notre usage.
- Le recadrage carré central améliore l'ACP de 3 points (84,8 % contre 81,8 %), surtout pour la personne 1 (75 % contre 62 %).

Limites, à garder en tête :
- **Dataset très petit** : 33 photos testées pour 4 personnes (de 5 à 10 photos chacune). 100 % ne veut pas dire « parfait » : un dataset plus grand donnera sûrement quelques erreurs.
- **16 photos sur 50 inutilisables** (fichier illisible ou aucun visage détecté). Une cinquième personne n'a qu'une seule photo exploitable : elle sert de personne à reconnaître, mais n'est pas notée.
- **Photos d'une même personne très semblables** (même séance), ce qui avantage les deux méthodes.
- **Photos de la tablette** : avec l'ACP, la reconnaissance en conditions réelles était mauvaise (plusieurs personnes confondues). L'IA fonctionne de bout en bout avec la tablette, mais sa précision sur ces photos n'a pas encore été mesurée de façon systématique.

Pour refaire la mesure avec votre propre dataset :

```bash
python3 comparaison/comparer.py dataset
```

Le script affiche le tableau (précision globale, par personne, temps de calcul) et l'enregistre dans `comparaison/resultats.md`.

## Structure du dépôt

```
.
├── README.md
├── requirements.txt
├── acp/                      Méthode 1 : ACP
│   ├── pretraitement.py      gris, recadrage, redimensionnement
│   ├── entrainer.py          entraînement + évaluation (tirages aléatoires)
│   └── recognition_service.py
├── ia/                       Méthode 2 : réseau de neurones
│   ├── reco_ia.py            détection + empreinte d'un visage
│   ├── recognition_ia.py     comparaison aux empreintes du dataset
│   ├── evaluer_ia.py         calcule les empreintes + précision
│   ├── telecharger_modeles.sh
│   └── modeles/              (fichiers ONNX, non versionnés)
├── comparaison/
│   └── comparer.py           ACP vs IA sur les mêmes images
├── serveur/
│   └── serveur_AI.py         serveur Flask (modèle IA)
├── android/                  application Android (Java, Camera2)
├── dataset/                  vos photos (non versionnées, voir dataset/README.md)
└── docs/API.md               routes du serveur
```

## Installation et lancement

Prérequis : Python 3.10 ou plus.

```bash
pip install -r requirements.txt
sh ia/telecharger_modeles.sh          # télécharge YuNet et SFace (environ 37 Mo)
```

Mettre le dataset dans `dataset/<Prenom>/img1.jpg ...` (voir `dataset/README.md`), puis :

```bash
# 1) Modèle IA : empreintes du dataset + précision
python3 ia/evaluer_ia.py dataset

# 2) (optionnel) Modèle ACP : entraînement et précision
python3 acp/entrainer.py dataset --carre

# 3) Comparaison équitable des deux méthodes
python3 comparaison/comparer.py dataset

# 4) Lancer le serveur
python3 serveur/serveur_AI.py
```

Le serveur écoute sur le port 5000. Pour le tester sans tablette :

```bash
curl -X POST -H "Content-Type: image/jpeg" --data-binary @une_photo.jpg http://localhost:5000/reconnaitre
```

### Installer sur un nouveau PC Ubuntu

```bash
git clone https://github.com/Mohamedchk87/Face_Recognation
cd Face_Recognation
sh installer_ubuntu.sh
```

Le script installe Python, les bibliothèques et télécharge les deux modèles IA. Il reste à **recopier le dataset** (jamais publié) dans `dataset/<Prenom>/`, depuis une clé USB ou l'ancien PC, puis à lancer `python3 ia/evaluer_ia.py dataset` pour recalculer les empreintes.

Options du serveur : `SEUIL=0.36 python3 serveur/serveur_AI.py` active la réponse « inconnu » ; sans `SEUIL`, le serveur répond toujours la personne la plus proche. Les photos reçues sont enregistrées sous `serveur/photos/photo_<Nom>_<horodatage>.jpg`.

### Application Android
Le projet Android est complet dans `android/`, et l'APK se fabrique automatiquement sur GitHub (onglet **Actions**, sans installer Android Studio). Voir [`android/README.md`](android/README.md).

L'application vise par défaut le serveur en ligne. Pour un serveur local, remplacer `ADRESSE_SERVEUR` dans `MainActivity.java` par `http://IP_DU_PC:5000/reconnaitre` (sans espace, `hostname -I` sous Linux) : le téléphone et le PC doivent alors être sur le **même réseau Wi-Fi** (un partage de connexion de téléphone convient très bien, certains réseaux d'école bloquent la communication entre appareils).

## Boucle de confirmation (apprentissage en continu)

Le serveur permet de dire « le résultat était correct » ou « c'était en fait X » (`POST /confirmer`). La photo est alors copiée dans `serveur/retours/<Nom>/`, ajoutée immédiatement aux empreintes connues, et inscrite dans `serveur/journal.csv`. La route `/stats` donne le taux de réussite réel. L'écran de confirmation côté Android reste à écrire.

## Dataset et vie privée

Le dataset est composé de photos des membres de l'équipe. **Il n'est pas publié** : `dataset/`, `serveur/photos/` et `serveur/retours/` sont ignorés par Git (voir `.gitignore`). Ne publiez jamais de photos de personnes sans leur accord.

## Pistes d'amélioration
- Mesurer la précision de l'IA sur des photos prises à la tablette, avec un dataset complet et propre.
- Seuil de similarité pour répondre « inconnu » quand personne ne ressemble.
- Écran de confirmation dans l'application Android.
- Passer le serveur en HTTPS et ajouter une authentification avant tout usage réel : une application de reconnaissance faciale manipule des données biométriques.

## Gestion de projet
Projet réalisé en équipe avec GitHub (code) et Trello (tableau des tâches), dans le cadre du module PROJ942 de Polytech : traitement d'image, communication tablette-serveur, architecture et gestion de projet.

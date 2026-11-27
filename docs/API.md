# Routes du serveur (`serveur/serveur_AI.py`)

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/reconnaitre` | Corps = image JPEG. Renvoie `{"fichier","nom","score","distance"}` |
| POST | `/photos` | Sauvegarde une photo sans reconnaissance |
| GET | `/photos` | Liste des photos reçues |
| GET | `/photos/<nom>` | Télécharge une photo |
| GET | `/voir` | Page web avec les photos reçues et la personne reconnue |
| GET | `/personnes` | Personnes connues |
| POST | `/confirmer` | JSON `{"fichier","nom"}` : confirme ou corrige un résultat, ajoute la photo aux retours |
| GET | `/stats` | `{"total","corrects","taux_pourcent"}` d'après `journal.csv` |

`score` est la similarité cosinus (entre 0 et 1) avec la personne la plus proche. Si aucun visage n'est détecté, le nom renvoyé est `aucun visage` et le score vaut 0.

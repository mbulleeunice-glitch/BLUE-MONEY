# Backend BLUE-MONEY

Socle initial de l'API Flask. Les routes métier et l'authentification seront
ajoutées après validation des contrats API et du modèle de données.

## Installation

Depuis ce dossier, installez les dépendances dans l'environnement virtuel
Python du projet :

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Tests

```powershell
..\venv\Scripts\python.exe -m pytest
```

## Authentification

L'API expose les routes suivantes :

- `POST /auth/register` : inscription avec `full_name`, `phone` et `password`.
- `POST /auth/login` : connexion avec `phone` et `password`.
- `POST /auth/logout` : fermeture de la session active.
- `GET /auth/me` : consultation du profil authentifié.

Les mots de passe sont hachés avec `scrypt`. Le prototype utilise actuellement un dépôt mémoire par instance Flask; il sera remplacé par le modèle PostgreSQL validé avant toute utilisation persistante.

## Lancement local

Depuis ce dossier :

```powershell
..\venv\Scripts\python.exe -m flask --app "app:create_app" run
```

L'endpoint `GET /health` vérifie uniquement que l'application Flask répond.
Il ne vérifie pas la connexion à une base de données.

# BLUE-MONEY

Prototype academique d'application de monnaie electronique utilisant exclusivement de l'argent fictif en XAF.

## Backend

Le backend Flask se trouve dans `backend/`. Depuis ce dossier, installer les dependances avec :

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configurer la base de donnees :

```powershell
Copy-Item .env.example .env   # puis adapter SECRET_KEY et DATABASE_URL
..\venv\Scripts\python.exe -m flask --app "app:create_app" db upgrade
..\venv\Scripts\python.exe -m flask --app "app:create_app" seed-db --demo
```

Puis lancer les tests et le serveur :

```powershell
..\venv\Scripts\python.exe -m pytest
..\venv\Scripts\python.exe -m flask --app "app:create_app" run
```

Pour utiliser l'application depuis un telephone ou un autre ordinateur du meme
reseau local, lancez plutot :

```powershell
powershell -ExecutionPolicy Bypass -File .\run_lan.ps1
```

Le script affiche l'adresse `http://<IP-locale>:5000/login` a ouvrir sur les
autres appareils. L'interface web integree permet les transferts, les demandes
de depot/retrait et leur approbation par un agent.

PostgreSQL est le SGBD cible ; sans `DATABASE_URL`, l'application utilise SQLite
pour le developpement local et les tests. La documentation detaillee (variables
d'environnement, migrations, endpoints, tokens mobiles, comptes de demonstration)
se trouve dans `backend/README.md`.

## Regle Git obligatoire

Aucun membre ne doit travailler directement sur main. Avant de commencer une fonctionnalite ou une correction, chaque collaborateur cree une branche Git dediee, nommee selon la convention du projet. Chaque branche correspond a un perimetre precis du cahier des charges. Le travail est teste et soumis par pull request avant toute fusion dans main.

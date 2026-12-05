# BLUE-MONEY

Prototype academique d'application de monnaie electronique utilisant exclusivement de l'argent fictif en XAF.

## Backend

Le backend Flask se trouve dans `backend/`. Depuis ce dossier, installer les dependances avec :

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Puis lancer les tests et le serveur :

```powershell
..\venv\Scripts\python.exe -m pytest
..\venv\Scripts\python.exe -m flask --app "app:create_app" run
```

## Regle Git obligatoire

Aucun membre ne doit travailler directement sur main. Avant de commencer une fonctionnalite ou une correction, chaque collaborateur cree une branche Git dediee, nommee selon la convention du projet. Chaque branche correspond a un perimetre precis du cahier des charges. Le travail est teste et soumis par pull request avant toute fusion dans main.

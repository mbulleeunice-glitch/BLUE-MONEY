# MoniPay — client mobile BLUE-MONEY

Application Flutter de démonstration qui consomme **l'API réelle** du backend
BLUE-MONEY. Aucune donnée n'est simulée : soldes, transferts, dépôts, retraits
et approbations agent passent par le backend.

> Prototype académique — argent fictif XAF uniquement.

## Fonctionnalités

- connexion et inscription avec token Bearer ;
- tableau de bord : solde renvoyé par le serveur, dernières opérations ;
- transfert immédiat avec clé d'idempotence ;
- demande de dépôt ou de retrait, puis suivi de son statut ;
- espace agent : file d'attente des dépôts/retraits et approbation ;
- historique filtrable (type, statut) et paginé ;
- portefeuille : numéro, devise, statut et solde.

Les montants XAF restent des entiers (le backend les envoie sous forme de
chaînes) : l'application ne calcule jamais un solde et recharge `GET /wallet`
après chaque opération.

## Prérequis

- Flutter stable (Dart `^3.14.3`) avec un émulateur ou un téléphone ;
- backend BLUE-MONEY accessible sur le réseau.

## 1. Lancer le backend

Depuis `backend/` :

```powershell
powershell -ExecutionPolicy Bypass -File .\run_lan.ps1
```

Le script affiche l'IP locale, par exemple `http://192.168.1.42:5000`.
Vérification depuis le téléphone : ouvrir `http://192.168.1.42:5000/health`.

## 2. Configurer l'URL de l'API

L'URL est définie à la compilation avec `--dart-define`.

| Contexte                | Commande                                                              |
| ----------------------- | --------------------------------------------------------------------- |
| Émulateur Android       | `flutter run` (défaut : `http://10.0.2.2:5000`)                       |
| Téléphone sur le Wi-Fi  | `flutter run --dart-define=API_BASE_URL=http://192.168.1.42:5000`     |
| Simulateur iOS          | `flutter run --dart-define=API_BASE_URL=http://127.0.0.1:5000`        |

Sans slash final. Le backend n'utilise **aucun préfixe `/api`**.

## 3. Comptes de démonstration

| Rôle   | Téléphone       | Mot de passe |
| ------ | --------------- | ------------ |
| Client | `+237650000001` | `Secret123!` |
| Client | `+237650000002` | `Secret123!` |
| Agent  | `+237650000099` | `Agent123!`  |
| Admin  | `+237650000000` | `Admin123!`  |

## 4. Parcours de test conseillé

1. Se connecter avec le client `+237650000001` (`Secret123!`).
2. Faire un transfert de `1 000` FCFA vers `+237650000002`.
3. Le solde se recharge automatiquement ; l'opération apparaît dans
   l'historique.
4. Toujours côté client, créer une demande de dépôt de `5 000` FCFA.
5. Se déconnecter, puis se connecter avec l'agent `+237650000099`
   (`Agent123!`).
6. Ouvrir **Espace agent**, onglet **Dépôts**, puis **Approuver** la demande.
7. Se reconnecter avec le client : le dépôt apparaît comme terminé et le
   nouveau solde est calculé par le serveur.

Les appareils peuvent être différents : le backend reste l'unique source de
vérité.

## 5. Structure du code

```text
lib/
  core/
    config/app_config.dart        URL de l'API (dart-define)
    errors/api_exception.dart     erreurs HTTP du backend
    utils/                        formatage, idempotence, messages
  models/                         session, portefeuille, transaction, demande
  services/
    api_service.dart              client HTTP + Bearer
    auth_service.dart             login / register / me / logout
    wallet_service.dart           solde, historique, transfert, dépôts/retraits
    app_session.dart              session en mémoire
  screens/
    auth/                         connexion, inscription
    dashboard/                    accueil et actions
    transfer/                     transfert
    cash/                         dépôt / retrait
    agent/                        approbation agent
    history/                      historique paginé
    wallet/                       détail du portefeuille
  widgets/                        montants, statuts, lignes, erreurs
```

## 6. Choix techniques

- **Token en mémoire** : `AppSession` ne persiste pas le token. Fermer
  complètement l'application demande une reconnexion. Pour un vrai produit,
  utiliser `flutter_secure_storage`.
- **Idempotence** : une clé aléatoire est générée par tentative. En cas
  d'échec réseau, le même formulaire réutilise la même clé ; un rejeu renvoie
  l'opération d'origine (`"replayed": true`).
- **Aucun paquet ajouté** : `dart:io` (`HttpClient`) et `Random.secure`
  suffisent.
- **HTTP en développement** : `AndroidManifest.xml` active
  `usesCleartextTraffic` et `Info.plist` autorise les chargements non chiffrés.
  Ces réglages sont à retirer pour un déploiement réel en HTTPS.

## 7. Tests

```powershell
flutter test
```

Les tests couvrent la lecture des montants (chaînes, pas de flottants), les
sessions et rôles, les portefeuilles, les transactions et les demandes.

## 8. Dépannage

- **Connexion au serveur impossible** : vérifier que le téléphone et le PC
  sont sur le même Wi-Fi, que le backend écoute sur `0.0.0.0:5000`, que le
  pare-feu Windows autorise le port 5000, et que l'URL passée à
  `--dart-define` est correcte.
- **HTTP bloqué sur Android** : vérifier la présence de
  `android:usesCleartextTraffic="true"` (déjà configuré ici).
- **HTTP bloqué sur iOS** : vérifier l'exception ATS (déjà configurée ici).
- **401 après un moment** : le token expire (7 jours par défaut) ; se
  reconnecter.
- **Montant refusé** : minimum `100` XAF, maximum `1 000 000` XAF par
  opération, plafonds journalier et mensuel côté serveur.

# Backend BLUE-MONEY

API Flask et interface web du prototype de monnaie electronique fictive
(XAF uniquement). Les donnees sont persistees via SQLAlchemy, avec PostgreSQL
comme SGBD cible et SQLite comme solution de repli pour le developpement local
et les tests.

## Prerequis

- Python 3.11+
- PostgreSQL 15+ (recommande) ou SQLite (repli local)

## Installation

Depuis ce dossier, installez les dependances dans l'environnement virtuel du
projet :

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Configuration

Copiez `.env.example` vers `.env` et adaptez les valeurs :

```powershell
Copy-Item .env.example .env
```

Variables reconnues :

| Variable                | Description                                              | Defaut                    |
| ----------------------- | -------------------------------------------------------- | ------------------------- |
| `SECRET_KEY`            | Cle de signature des sessions et des tokens              | valeur aleatoire par run  |
| `DATABASE_URL`          | URL SQLAlchemy de la base                                | `sqlite:///blue_money.db` |
| `AUTH_TOKEN_MAX_AGE`    | Duree de validite des tokens mobiles (secondes)          | `604800` (7 jours)        |
| `CORS_ORIGINS`          | Origines navigateur autorisees, separees par des virgules | vide (meme origine)       |
| `SESSION_COOKIE_SAMESITE` | Politique SameSite du cookie de session                | `Lax`                     |
| `SESSION_COOKIE_SECURE` | Cookie uniquement en HTTPS                               | `false`                   |

Les URL `postgres://` et `postgresql://` sont normalisees automatiquement vers
le driver `psycopg` (`postgresql+psycopg://`). Flask charge `.env`
automatiquement au lancement de la CLI (via `python-dotenv`).

## Base de donnees

Appliquer les migrations puis creer les donnees de reference :

```powershell
..\venv\Scripts\python.exe -m flask --app "app:create_app" db upgrade
..\venv\Scripts\python.exe -m flask --app "app:create_app" seed-db
```

`seed-db` cree les roles, devises, regles de frais, limites et comptes
systeme. L'option `--demo` ajoute aussi les comptes de demonstration :

```powershell
..\venv\Scripts\python.exe -m flask --app "app:create_app" seed-db --demo
# ou uniquement les comptes de demo (idempotent)
..\venv\Scripts\python.exe -m flask --app "app:create_app" seed-demo
```

Pour regenerer une migration apres modification des modeles :

```powershell
..\venv\Scripts\python.exe -m flask --app "app:create_app" db migrate -m "description"
..\venv\Scripts\python.exe -m flask --app "app:create_app" db upgrade
```

### Comptes de demonstration

| Role   | Telephone      | Mot de passe |
| ------ | -------------- | ------------ |
| Client | `+237650000001` | `Secret123!` |
| Client | `+237650000002` | `Secret123!` |
| Agent  | `+237650000099` | `Agent123!`  |
| Admin  | `+237650000000` | `Admin123!`  |

Soldes initiaux : 25 000 XAF (client 1), 10 000 XAF (client 2), 0 XAF
(agent et admin).

## Lancement

### En local

```powershell
..\venv\Scripts\python.exe -m flask --app "app:create_app" run
```

Ouvrez ensuite <http://127.0.0.1:5000/login>.

### Depuis des telephones et autres ordinateurs

Le serveur doit ecouter sur toutes les interfaces du reseau local :

```powershell
powershell -ExecutionPolicy Bypass -File .\run_lan.ps1
```

Le script affiche l'adresse a ouvrir depuis un autre appareil, par exemple
`http://192.168.1.42:5000/login`.

Si un appareil distant ne peut pas se connecter, ouvrez le port dans le
pare-feu Windows (invite administrateur) :

```powershell
New-NetFirewallRule -DisplayName "BLUE-MONEY 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow
```

L'ordinateur qui execute le backend et les autres appareils doivent etre sur
le meme reseau Wi-Fi/LAN. Aucun compte ni argent reel n'est utilise.

### Interface web integree

L'application sert une interface responsive sur `/login` apres connexion :

- tableau de bord avec solde et historique ;
- transfert vers un autre numero de telephone ;
- demande de depot et demande de retrait ;
- onglet **Demandes** : un client voit ses propres demandes, un agent ou un
  admin voit toutes les demandes et peut les approuver.

Scenario multi-appareils :

1. Le client se connecte sur son telephone et cree une demande de depot ou de
   retrait. La reference s'affiche et la demande apparait dans **Demandes**.
2. L'agent se connecte sur un autre ordinateur ou telephone, ouvre
   **Demandes**, puis clique sur **Approuver**.
3. Le solde du client est mis a jour depuis le ledger. Le client actualise son
   tableau de bord pour voir le nouveau solde.

Un transfert entre deux clients fonctionne de la meme facon : l'emetteur saisit
le numero du destinataire, et le destinataire retrouve l'operation dans son
historique.

## Authentification pour les clients mobiles

L'interface web utilise le cookie de session Flask. Pour une application
mobile ou un client API separe, `POST /auth/login` et `POST /auth/register`
renvoient aussi un token signe :

```json
{
  "authenticated": true,
  "user": { "full_name": "Client Demo", "phone": "+237650000001" },
  "roles": ["CUSTOMER"],
  "token": "...",
  "token_type": "Bearer"
}
```

Envoyez ensuite ce token sur chaque requete protegee :

```http
Authorization: Bearer <token>
```

Le token expire apres `AUTH_TOKEN_MAX_AGE` secondes. `POST /auth/logout`
ferme la session cookie ; un client mobile doit simplement supprimer son token.

Le guide complet d'integration mobile (URL de base, endpoints, formats de
montants, erreurs, adaptation Flutter et scenario agent) se trouve dans
[`API_MOBILE.md`](API_MOBILE.md).

## Tests

```powershell
..\venv\Scripts\python.exe -m pytest
```

Les tests utilisent une base SQLite isolee, recreee a chaque session.

## API

### Authentification

- `POST /auth/register` : inscription (`full_name`, `phone`, `password`,
  `email` optionnel). Cree un role client, un portefeuille XAF, un compte
  ledger et le cache de solde. Ouvre aussi la session.
- `POST /auth/login` : connexion (`phone`, `password`). Renvoie le token.
- `POST /auth/logout` : fermeture de la session active.
- `GET /auth/me` : profil, roles et etat d'authentification.

### Portefeuille et operations

Toutes ces routes exigent une session authentifiee ou un token Bearer.

- `GET /wallet` : portefeuille et solde de l'utilisateur.
- `GET /wallet/transactions` : historique pagine. Filtres `type`, `status`,
  `page`, `per_page`.
- `POST /wallet/transfer` : virement vers un numero de telephone.
  Champs : `receiver_phone`, `amount`, `idempotency_key` (obligatoire),
  `description` (optionnel).
- `GET /wallet/deposits` : demandes de depot. Un client voit les siennes ; un
  agent ou un admin voit toutes les demandes. Filtres `status`
  (valeurs separees par des virgules), `page`, `per_page`.
- `POST /wallet/deposits` : creation d'une demande de depot (`amount`,
  `idempotency_key` optionnel).
- `POST /wallet/deposits/<reference>/approve` : approbation par un agent ou
  un admin (`idempotency_key` obligatoire).
- `GET /wallet/withdrawals` : demandes de retrait, avec la meme logique de
  perimetre que les depots.
- `POST /wallet/withdrawals` : creation d'une demande de retrait (`amount`,
  `idempotency_key` optionnel).
- `POST /wallet/withdrawals/<reference>/approve` : approbation par un agent
  ou un admin (`idempotency_key` obligatoire).

### Regles financieres

- Les montants sont des `Numeric(20,2)` : aucun flottant.
- Le ledger en partie double est la source de verite ; le solde du
  portefeuille est un cache recalcule depuis les ecritures.
- Chaque operation financiere verifie que le debit egale le credit avant
  validation.
- Les ecritures du ledger sont immuables (garde-fous ORM).
- Les operations financieres et les demandes acceptent une cle
  d'idempotence ; un rejeu renvoie l'operation d'origine avec
  `"replayed": true`.
- Les statuts valides sont `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`,
  `CANCELLED`.

## Depannage reseau

- Verifiez que le backend et les autres appareils sont sur le meme reseau.
- Utilisez l'adresse IP locale affichee par `run_lan.ps1`, pas `127.0.0.1`.
- Autorisez Python (ou le port 5000) dans le pare-feu Windows.
- Si le reseau Wi-Fi isole les clients (client isolation), desactivez cette
  option sur la box ou utilisez un point d'acces partage.
- Pour un deploiement durable, utilisez un serveur WSGI (waitress, gunicorn)
  et HTTPS plutot que le serveur de developpement Flask.

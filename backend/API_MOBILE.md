# Intégration de l'application mobile — BLUE-MONEY

Ce document décrit tout ce dont un client mobile (Flutter) a besoin pour parler
au backend BLUE-MONEY : URL de base, authentification, endpoints, formats,
erreurs et scénario agent.

Le backend est l'unique autorité financière. L'application mobile ne calcule ni
ne modifie jamais un solde : elle affiche ce que renvoie l'API.

## 1. URL de base

Le backend n'utilise **aucun préfixe `/api`**. Les chemins sont directement
`/auth/...` et `/wallet/...`.

| Contexte                        | URL de base                          |
| ------------------------------- | ------------------------------------ |
| Téléphone réel sur le même Wi-Fi | `http://<IP-locale>:5000`            |
| Émulateur Android               | `http://10.0.2.2:5000`               |
| Simulateur iOS                  | `http://127.0.0.1:5000`              |
| Backend local sur le PC         | `http://127.0.0.1:5000`              |

L'IP locale est affichée par `run_lan.ps1` (par exemple
`http://192.168.1.42:5000`). Le backend doit être lancé ainsi, depuis
`backend/` :

```powershell
powershell -ExecutionPolicy Bypass -File .\run_lan.ps1
```

Vérification rapide depuis le téléphone, dans un navigateur :

```text
http://192.168.1.42:5000/health
```

Réponse attendue : `{"status":"ok"}`.

### HTTP en développement

Android bloque le HTTP non chiffré par défaut. Pour les tests sur le réseau
local, ajoutez `android:usesCleartextTraffic="true"` à la balise `<application>`
de `android/app/src/main/AndroidManifest.xml`. Sur iOS, ajoutez une exception
ATS pour le développement. Ces réglages sont à retirer pour un déploiement
réel en HTTPS.

## 2. Authentification

L'API accepte deux modes :

- cookie de session Flask (utilisé par l'interface web intégrée) ;
- **token Bearer signé** (mode recommandé pour le mobile).

Le token est renvoyé par `POST /auth/login` et `POST /auth/register`.

### Connexion

```http
POST /auth/login
Content-Type: application/json
```

```json
{
  "phone": "+237650000001",
  "password": "Secret123!"
}
```

Réponse `200` :

```json
{
  "authenticated": true,
  "user": {
    "full_name": "Client Demo",
    "phone": "+237650000001"
  },
  "roles": ["CUSTOMER"],
  "token": "eyJ...signature...",
  "token_type": "Bearer"
}
```

`roles` peut contenir `CUSTOMER`, `AGENT`, `ADMIN` (et `SUPERVISOR`). C'est ce
qui permet à l'application d'afficher l'écran agent.

### Inscription

```http
POST /auth/register
Content-Type: application/json
```

```json
{
  "full_name": "Nom Prénom",
  "phone": "+237650000003",
  "password": "Secret123!",
  "email": "nom@exemple.com"
}
```

`email` est optionnel. Réponse `201` : même structure que la connexion. Le
compte créé reçoit automatiquement le rôle `CUSTOMER`, un portefeuille XAF et
un solde initial de `0`.

Règles : nom d'au moins 2 caractères, mot de passe d'au moins 8 caractères,
téléphone unique au format international (`+237...`), email unique s'il est
fourni.

### Requêtes protégées

Ajoutez ce header sur **toutes** les routes `/wallet/...` et `/auth/me` :

```http
Authorization: Bearer <token>
```

### Profil courant

```http
GET /auth/me
Authorization: Bearer <token>
```

Réponse `200` :

```json
{
  "authenticated": true,
  "user": {
    "full_name": "Client Demo",
    "phone": "+237650000001"
  },
  "roles": ["CUSTOMER"]
}
```

`/auth/me` sert au démarrage de l'application pour vérifier qu'un token stocké
est encore valide.

### Déconnexion

```http
POST /auth/logout
Authorization: Bearer <token>
```

Réponse `200` :

```json
{ "authenticated": false }
```

Sur mobile, supprimez surtout le token du stockage sécurisé. Le token déjà
émis reste techniquement valide jusqu'à son expiration : l'API ne tient pas de
liste de révocation.

### Durée de vie

Le token expire après `AUTH_TOKEN_MAX_AGE` secondes (7 jours par défaut). Il
n'y a pas de refresh token : sur une réponse `401`, supprimez le token et
revenez à l'écran de connexion. Stockez le token avec `flutter_secure_storage`
(pas dans `SharedPreferences` en clair).

## 3. Endpoints

| Méthode | Chemin                                   | Rôle requis     | Description                          |
| ------- | ---------------------------------------- | --------------- | ------------------------------------ |
| GET     | `/health`                                | public          | Vérification de disponibilité        |
| POST    | `/auth/register`                         | public          | Inscription + token                  |
| POST    | `/auth/login`                            | public          | Connexion + token                    |
| GET     | `/auth/me`                               | authentifié     | Profil et rôles                      |
| POST    | `/auth/logout`                           | authentifié     | Fermeture de session                 |
| GET     | `/wallet`                                | authentifié     | Portefeuille et solde                |
| GET     | `/wallet/transactions`                   | authentifié     | Historique paginé                    |
| POST    | `/wallet/transfer`                       | authentifié     | Transfert immédiat                   |
| GET     | `/wallet/deposits`                       | authentifié     | Demandes de dépôt                    |
| POST    | `/wallet/deposits`                       | authentifié     | Créer une demande de dépôt           |
| POST    | `/wallet/deposits/<reference>/approve`   | agent ou admin  | Approuver un dépôt                   |
| GET     | `/wallet/withdrawals`                    | authentifié     | Demandes de retrait                  |
| POST    | `/wallet/withdrawals`                    | authentifié     | Créer une demande de retrait         |
| POST    | `/wallet/withdrawals/<reference>/approve`| agent ou admin  | Approuver un retrait                 |

## 4. Formats

### Montants

Les montants sont toujours des **chaînes décimales**, jamais des flottants :

- `"balance": "25000"`
- `"amount": "5000"`
- `"fee_amount": "0"`

En XAF, la devise a 0 décimale, donc les valeurs ressemblent à `"25000"`. Le
format reste une chaîne pour éviter toute perte de précision ; ne convertissez
pas en `double` pour les calculs. En Dart, utilisez `Decimal` (package
`decimal`) ou conservez la chaîne et formatez-la à l'affichage.

En entrée, l'API accepte un nombre JSON (`5000`) ou une chaîne (`"5000"`).
Envoyez de préférence une chaîne entière pour XAF :

```json
{ "amount": "5000" }
```

Un montant doit être strictement positif, sans décimales pour XAF. Toute
valeur invalide renvoie `422 INVALID_AMOUNT`.

### Dates

Les dates sont en ISO 8601 UTC, par exemple `"2026-12-12T09:30:00+00:00"`.
`created_at` et `completed_at` peuvent être `null`.

### Statuts de transaction

`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`.

### Statuts de demande (dépôt/retrait)

`CREATED`, `SUBMITTED`, `APPROVED`, `COMPLETED`, `REJECTED`, `EXPIRED`,
`CANCELLED`.

Une demande créée par un client est en `SUBMITTED`. Seules les demandes
`SUBMITTED` ou `APPROVED` peuvent être approuvées.

## 5. Portefeuille et historique

### Solde

```http
GET /wallet
Authorization: Bearer <token>
```

```json
{
  "wallet": {
    "id": "e1d2b617-0409-4b12-bc7d-b1571bb25e34",
    "wallet_number": "BM-WAL-1FCEE54F3673",
    "currency": "XAF",
    "status": "ACTIVE",
    "balance": "25000"
  }
}
```

Le solde est un cache recalculé depuis le ledger côté serveur. Après une
opération, rechargez `/wallet` : ne décrémentez jamais le solde localement.

### Historique

```http
GET /wallet/transactions?page=1&per_page=20&type=TRANSFER&status=COMPLETED
Authorization: Bearer <token>
```

Paramètres optionnels : `type`, `status`, `page`, `per_page` (maximum 100).

```json
{
  "items": [
    {
      "id": "7f0c...",
      "reference": "BM-TRX-2026-1A2B3C4D",
      "type": "TRANSFER",
      "status": "COMPLETED",
      "currency": "XAF",
      "amount": "2500",
      "fee_amount": "0",
      "direction": "DEBIT",
      "counterparty": "+237650000002",
      "description": "Remboursement",
      "created_at": "2026-12-12T09:30:00+00:00",
      "completed_at": "2026-12-12T09:30:00+00:00"
    }
  ],
  "page": 1,
  "per_page": 20,
  "total": 1,
  "pages": 1
}
```

`direction` vaut `DEBIT` si l'utilisateur a envoyé l'argent, `CREDIT` s'il l'a
reçu, `null` sinon. `counterparty` est le numéro de téléphone de l'autre partie
(ou `null`). Ces deux champs dépendent du portefeuille consulté : ils ne sont
pas stockés tels quels.

## 6. Transfert

```http
POST /wallet/transfer
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "receiver_phone": "+237650000002",
  "amount": "2500",
  "idempotency_key": "3f1d9c0e-8a2b-4f6d-9c11-2b7e5a4d8c90",
  "description": "Remboursement"
}
```

- `receiver_phone` : obligatoire, format international.
- `amount` : obligatoire, strictement positif.
- `idempotency_key` : **obligatoire**, 1 à 128 caractères.
- `description` : optionnel, 255 caractères maximum.

Réponse `201` :

```json
{
  "transaction": {
    "id": "7f0c...",
    "reference": "BM-TRX-2026-1A2B3C4D",
    "type": "TRANSFER",
    "status": "COMPLETED",
    "currency": "XAF",
    "amount": "2500",
    "fee_amount": "0",
    "direction": "DEBIT",
    "counterparty": "+237650000002",
    "description": "Remboursement",
    "created_at": "2026-12-12T09:30:00+00:00",
    "completed_at": "2026-12-12T09:30:00+00:00"
  },
  "replayed": false
}
```

Le transfert est immédiat : il ne nécessite pas d'approbation agent. Le débit
est `amount + fee_amount`, le destinataire reçoit `amount`. Si le solde est
insuffisant : `409 INSUFFICIENT_FUNDS`.

Erreurs métier courantes : `404 RECIPIENT_NOT_FOUND`, `409
RECIPIENT_INACTIVE`, `404 RECIPIENT_WALLET_NOT_FOUND`, `422 SAME_WALLET`,
`422 CURRENCY_MISMATCH`, `422 LIMIT_EXCEEDED`, `422 DAILY_LIMIT_EXCEEDED`,
`422 MONTHLY_LIMIT_EXCEEDED`.

## 7. Dépôts et retraits (avec agent)

### Créer une demande

```http
POST /wallet/deposits
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "amount": "5000",
  "idempotency_key": "optionnel-mais-recommande"
}
```

Réponse `201` :

```json
{
  "deposit": {
    "reference": "BM-DEP-2026-748CB2E2",
    "type": "DEPOSIT",
    "amount": "5000",
    "currency": "XAF",
    "status": "SUBMITTED",
    "wallet_number": "BM-WAL-1FCEE54F3673",
    "customer_phone": "+237650000001",
    "customer_name": "Client Demo",
    "requested_at": "2026-12-12T09:30:00+00:00",
    "approved_at": null,
    "transaction_reference": null
  },
  "replayed": false
}
```

Pour un retrait, remplacez `/deposits` par `/withdrawals` : la réponse est sous
la clé `withdrawal`, avec `"type": "WITHDRAWAL"`. Un retrait est refusé dès la
création si le solde disponible est insuffisant (`409 INSUFFICIENT_FUNDS`),
car le montant est vérifié une première fois puis de nouveau à l'approbation.

### Lister les demandes

```http
GET /wallet/deposits?status=SUBMITTED&page=1&per_page=50
GET /wallet/withdrawals?status=SUBMITTED&page=1&per_page=50
Authorization: Bearer <token>
```

Réponse :

```json
{
  "items": [ { "reference": "BM-DEP-2026-748CB2E2", "status": "SUBMITTED", "amount": "5000", "...": "..." } ],
  "page": 1,
  "per_page": 50,
  "total": 1,
  "pages": 1,
  "scope": "own"
}
```

- Client : `scope` vaut `"own"` et la liste ne contient que ses demandes.
- Agent/admin : `scope` vaut `"all"` et la liste contient toutes les demandes,
  avec `customer_phone` et `customer_name` pour identifier le client.

`status` accepte plusieurs valeurs séparées par des virgules, par exemple
`?status=SUBMITTED,APPROVED`.

### Approuver (agent/admin)

```http
POST /wallet/deposits/BM-DEP-2026-748CB2E2/approve
Authorization: Bearer <agent-token>
Content-Type: application/json
```

```json
{ "idempotency_key": "approve-748cb2e2-1" }
```

Réponse `201` (ou `200` en rejeu) :

```json
{
  "transaction": {
    "id": "8a1d...",
    "reference": "BM-TRX-2026-9E8D7C6B",
    "type": "DEPOSIT",
    "status": "COMPLETED",
    "currency": "XAF",
    "amount": "5000",
    "fee_amount": "0",
    "direction": null,
    "counterparty": null,
    "description": "Depot BM-DEP-2026-748CB2E2",
    "created_at": "2026-12-12T09:35:00+00:00",
    "completed_at": "2026-12-12T09:35:00+00:00"
  },
  "replayed": false
}
```

La route équivalente pour un retrait est
`POST /wallet/withdrawals/<reference>/approve`.

Seul un agent actif ou un administrateur peut approuver. Un client reçoit
`403 FORBIDDEN`. Une demande déjà `COMPLETED` renvoie la transaction d'origine
avec `"replayed": true` et le statut HTTP `200`.

## 8. Idempotence

Les opérations financières utilisent une clé d'idempotence :

- transfert : clé **obligatoire** ;
- approbation de dépôt/retrait : clé **obligatoire** ;
- création de demande de dépôt/retrait : clé optionnelle mais recommandée.

Générez une clé aléatoire (UUID v4) par tentative utilisateur et réutilisez la
**même** clé si vous réessayez après une coupure réseau. Un rejeu avec la même
clé et le même contenu renvoie l'opération d'origine, `"replayed": true`, avec
HTTP `200` au lieu de `201`. Ne réutilisez jamais une clé pour une opération
différente : vous recevrez `409 IDEMPOTENCY_CONFLICT`.

## 9. Erreurs

Format uniforme :

```json
{
  "error": {
    "code": "INSUFFICIENT_FUNDS",
    "message": "Le solde disponible est insuffisant pour ce transfert."
  }
}
```

| HTTP | Codes fréquents                                                                 |
| ---- | ------------------------------------------------------------------------------- |
| 401  | `UNAUTHENTICATED`, `INVALID_CREDENTIALS`                                        |
| 403  | `ACCOUNT_INACTIVE`, `FORBIDDEN`                                                 |
| 404  | `NOT_FOUND`, `WALLET_NOT_FOUND`, `RECIPIENT_NOT_FOUND`, `DEPOSIT_NOT_FOUND`, `WITHDRAWAL_NOT_FOUND` |
| 405  | `METHOD_NOT_ALLOWED`                                                            |
| 409  | `INSUFFICIENT_FUNDS`, `PHONE_ALREADY_USED`, `EMAIL_ALREADY_USED`, `INVALID_REQUEST_STATUS`, `WALLET_INACTIVE`, `IDEMPOTENCY_CONFLICT` |
| 422  | `INVALID_AMOUNT`, `INVALID_PHONE`, `INVALID_PASSWORD`, `INVALID_FULL_NAME`, `INVALID_DESCRIPTION`, `INVALID_IDEMPOTENCY_KEY`, `SAME_WALLET`, `CURRENCY_MISMATCH`, `LIMIT_EXCEEDED`, `DAILY_LIMIT_EXCEEDED`, `MONTHLY_LIMIT_EXCEEDED` |

Affichez `error.message` tel quel : il est déjà rédigé en français pour
l'utilisateur final.

## 10. Règles et limites actuelles

- Devise unique : XAF, 0 décimale. Aucun autre portefeuille n'est exposé.
- Frais actuels (données de démonstration) : `0` pour transfert, dépôt,
  retrait. Le champ `fee_amount` reste présent dans les réponses.
- Limites client : minimum `100` XAF, maximum `1 000 000` XAF par opération,
  plafond journalier `5 000 000` XAF, plafond mensuel `20 000 000` XAF.
- Les soldes ne sont jamais exposés pour les comptes système.
- Les montants sont validés côté backend, même si l'application valide aussi.

## 11. Cas d'usage agent

1. L'agent se connecte avec un compte dont `roles` contient `AGENT`.
2. `GET /wallet/deposits?status=SUBMITTED` et
   `GET /wallet/withdrawals?status=SUBMITTED` renvoient toutes les demandes en
   attente (`scope: "all"`).
3. L'agent choisit une demande et appelle la route `/approve` avec une clé
   d'idempotence.
4. Après succès, rechargez les deux listes et, si besoin, le portefeuille du
   client concerné (l'agent peut consulter son propre solde, pas celui du
   client via `/wallet`).
5. Le client recharge `GET /wallet` et `GET /wallet/transactions` pour voir le
   nouveau solde et l'écriture correspondante.

## 12. Adaptations Flutter (branche `feature/mobile-app`)

L'application `frontend/monipay_mobile` existe sur la branche
`feature/mobile-app`. Elle fonctionne actuellement en données simulées et son
contrat ne correspond pas encore au backend réel.

### Configuration

Dans `lib/core/config/app_config.dart` :

```dart
abstract final class AppConfig {
  // Sans /api et sans slash final.
  static const String apiBaseUrl = 'http://192.168.1.42:5000';
  static const bool useMockData = false;
}
```

Pour l'émulateur Android, utilisez `http://10.0.2.2:5000`.

### Correspondance des appels actuels

| Code mobile actuel                | Backend réel                          |
| --------------------------------- | ------------------------------------- |
| `POST auth/login`                 | `POST /auth/login`                    |
| body `{username, password}`       | body `{phone, password}`              |
| réponse `accessToken`             | réponse `token`                       |
| réponse `displayName`             | réponse `user.full_name`              |
| `GET wallet/balance`              | `GET /wallet`                         |
| réponse `balanceXaf`              | réponse `wallet.balance` (chaîne)     |
| `GET transactions`                | `GET /wallet/transactions`            |
| `GET transactions/history`        | `GET /wallet/transactions?per_page=50`|
| réponse `transactions`            | réponse `items`                       |
| champ `amountXaf`                 | champ `amount` (chaîne)               |
| champ `createdAt`                 | champ `created_at`                    |

### En-tête d'authentification

Le `ApiService` actuel n'envoie pas de token. Ajoutez un token mémorisé et le
header `Authorization` :

```dart
class ApiService {
  ApiService({this.token});

  final String? token;

  Future<Map<String, dynamic>> get(String path) => _request('GET', path);

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) => _request('POST', path, body: body);

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final normalized = path.startsWith('/') ? path.substring(1) : path;
    final uri = Uri.parse('${AppConfig.apiBaseUrl}/$normalized');
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);
    try {
      final request = method == 'GET'
          ? await client.getUrl(uri)
          : await client.postUrl(uri);
      request.headers
        ..set(HttpHeaders.acceptHeader, ContentType.json.mimeType)
        ..contentType = ContentType.json;
      if (token != null) {
        request.headers.set(
          HttpHeaders.authorizationHeader,
          'Bearer $token',
        );
      }
      if (body != null) request.write(jsonEncode(body));

      final response = await request.close().timeout(
        const Duration(seconds: 30),
      );
      final raw = await response.transform(utf8.decoder).join();
      final decoded = raw.isEmpty ? <String, dynamic>{} : jsonDecode(raw);

      if (response.statusCode < 200 || response.statusCode >= 300) {
        final message = decoded is Map<String, dynamic>
            ? decoded['error']?['message'] as String?
            : null;
        throw ApiException(
          message ?? 'La requête API a échoué.',
          statusCode: response.statusCode,
        );
      }
      return decoded as Map<String, dynamic>;
    } finally {
      client.close(force: true);
    }
  }
}
```

### Lecture des montants

Ne faites pas `int.tryParse` directement sur la valeur : le contrat est une
chaîne décimale, et d'autres devises pourraient avoir des décimales. Le plus
simple pour XAF est de parser en `Decimal` puis d'afficher :

```dart
final balance = Decimal.parse(json['balance'] as String);
```

### Transfert depuis l'application

```dart
await apiService.post('/wallet/transfer', body: {
  'receiver_phone': receiverPhone,
  'amount': amount.toString(),
  'idempotency_key': const Uuid().v4(),
  'description': description.isEmpty ? null : description,
});
```

Puis rechargez `GET /wallet` et `GET /wallet/transactions`.

### Dépôt, retrait et approbation

Les écrans correspondants n'existent pas encore dans l'application mobile. Il
faut ajouter :

- formulaire de dépôt → `POST /wallet/deposits` ;
- formulaire de retrait → `POST /wallet/withdrawals` ;
- écran agent avec les deux listes et un bouton d'approbation ;
- rechargement du solde après chaque action.

## 13. Comptes de démonstration

| Rôle   | Téléphone      | Mot de passe |
| ------ | -------------- | ------------ |
| Client | `+237650000001` | `Secret123!` |
| Client | `+237650000002` | `Secret123!` |
| Agent  | `+237650000099` | `Agent123!`  |
| Admin  | `+237650000000` | `Admin123!`  |

Soldes initiaux : 25 000 XAF (client 1), 10 000 XAF (client 2), 0 XAF (agent
et admin).

## 14. Test rapide en ligne de commande

```powershell
# Connexion
$login = Invoke-RestMethod -Method Post `
  -Uri http://192.168.1.42:5000/auth/login `
  -ContentType "application/json" `
  -Body '{"phone":"+237650000001","password":"Secret123!"}'

# Solde
Invoke-RestMethod -Uri http://192.168.1.42:5000/wallet `
  -Headers @{ Authorization = "Bearer $($login.token)" }
```

## 15. Points de sécurité

- Prototype académique : argent fictif XAF uniquement.
- Le token reste valide jusqu'à expiration ; pas de révocation côté serveur.
- Utilisez HTTPS et un serveur WSGI (waitress/gunicorn) hors développement.
- Ne stockez jamais le token en clair dans les préférences partagées.
- Ne faites jamais confiance à un solde calculé localement.

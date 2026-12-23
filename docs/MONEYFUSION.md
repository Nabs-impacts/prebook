# Money Fusion : intégration paiement Prebook

## Rôle et sélection

Money Fusion est le fournisseur de paiement par défaut (`PAYMENT_PROVIDER=moneyfusion`). iPay Money reste disponible dans le registre avec `PAYMENT_PROVIDER=ipay_money` et `fake` reste réservé au développement et aux tests. Le registre est construit au démarrage à partir de `PAYMENT_PROVIDER` pour les routes et les tâches de réconciliation.

## Configuration

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `PAYMENT_PROVIDER` | `moneyfusion` | `moneyfusion`, `ipay_money` ou `fake` |
| `MONEYFUSION_API_URL` | vide | URL secrète de création de paiement fournie par Money Fusion |
| `MONEYFUSION_STATUS_BASE_URL` | `https://pay.moneyfusion.net` | Base de consultation `GET /paiementNotif/{token}` |
| `MONEYFUSION_WEBHOOK_PATH_SECRET` | vide | Secret de chemin du webhook, comparé en temps constant |
| `MONEYFUSION_WEBHOOK_RATE_LIMIT_ATTEMPTS` | `600` | Tentatives autorisées par fenêtre et par IP |
| `MONEYFUSION_WEBHOOK_RATE_LIMIT_WINDOW_SECONDS` | `60` | Fenêtre de limitation du webhook |
| `MONEYFUSION_ORDER_TTL_MINUTES` | `30` | Durée de vie du lien avant passage en échec |
| `FRONTEND_BASE_URL` | `https://prebook.example` | Base HTTPS des URL de retour client |
| `API_PUBLIC_BASE_URL` | `http://localhost:8000` | Base HTTPS utilisée pour construire l'URL publique du webhook |

En production, si `PAYMENT_PROVIDER=moneyfusion`, `MONEYFUSION_API_URL` et `MONEYFUSION_WEBHOOK_PATH_SECRET` sont obligatoires, `MONEYFUSION_API_URL`, `MONEYFUSION_STATUS_BASE_URL`, `API_PUBLIC_BASE_URL` et `FRONTEND_BASE_URL` doivent être en HTTPS, et le provider `fake` est interdit. Les identifiants et le secret de chemin ne sont jamais affichés dans les réponses publiques, les journaux ou les messages d'erreur ; le chemin du webhook est masqué dans les journaux de requêtes.

## Création d'un paiement

`MoneyFusionProvider.create_payment(order, buyer_phone=...)` appelle `POST MONEYFUSION_API_URL` avec :

```json
{
  "totalPrice": 7500,
  "article": [{ "nom": "Commande <uuid>", "prix": 7500 }],
  "numeroSend": "+22790123456",
  "nomclient": "Nom de l'acheteur",
  "personal_Info": [{ "order_id": "<uuid>" }],
  "return_url": "https://frontend/orders/<uuid>",
  "webhook_url": "https://api/api/v1/webhooks/payments/moneyfusion/<secret>"
}
```

La somme des `article[].prix` est égale à `totalPrice`, lui-même issu du prix ebook côté serveur. `numeroSend` est le téléphone obligatoire validé et normalisé au format Niger `+227` suivi de 8 chiffres. Le téléphone est transmis au fournisseur puis oublié : il n'est jamais stocké en base ni journalisé. Si un nouveau lien devait être créé, le téléphone doit être redemandé au client.

La réponse attendue est `{"statut": true, "token": "...", "url": "..."}`. Le token est stocké dans `Order.provider_reference` et l'URL dans `Order.payment_url`; le token n'est jamais renvoyé par l'API publique. Une réponse HTTP 4xx ou `statut=false` produit un refus de création, sans nouvelle tentative automatique. `payment_expires_at` vaut maintenant plus `MONEYFUSION_ORDER_TTL_MINUTES`.

## Consultation du statut et montants

`GET {MONEYFUSION_STATUS_BASE_URL}/paiementNotif/{token}` est appelé sans authentification. Les statuts `data.statut` sont mappés ainsi :

- `paid` vers paiement réussi ;
- `pending` vers paiement en attente ;
- `failure` et `no paid` vers tentative en échec, sans passage immédiat de la commande en échec terminal.

`data.Montant` est enregistré comme `Order.net_amount` et `data.frais` sert au contrôle du montant. `data.moyen` alimente `Order.payment_method_used`, `data.numeroTransaction` sert de référence de transaction. Un paiement n'est accepté que si le statut est `paid` et si `Montant + frais >= Order.amount`. Si le montant est insuffisant ou absent, la commande passe en revue manuelle avec motif `amount_mismatch`, sans livraison. Les statistiques déduisent les frais de `amount - net_amount`.

## Webhook

Route dédiée : `POST /api/v1/webhooks/payments/moneyfusion/{MONEYFUSION_WEBHOOK_PATH_SECRET}`. Tout autre chemin, y compris `/api/v1/webhooks/payments/moneyfusion` sans secret, répond `404`. Le secret de chemin est comparé en temps constant ; l'absence de signature documentée est compensée par ce secret de chemin et par la revérification systématique du statut. Le webhook n'est pas bloqué par la maintenance, comme tous les chemins `/api/v1/webhooks`.

Le corps n'est pas cru sur parole : seul `tokenPay` est extrait. Si le token ne correspond à aucune commande, la réponse reste `200` et aucun traitement n'a lieu. La commande est retrouvée par `(provider, provider_reference)`, puis `get_status` est appelé à nouveau. Les événements sont idempotents sur le couple `(tokenPay, statut vérifié)`. La réponse est renvoyée rapidement en `200` et le traitement s'exécute en tâche de fond. Une limitation de débit généreuse par IP protège la route.

## Expiration, réconciliation et remboursements

Une commande Money Fusion reste `pending` jusqu'à `payment_expires_at`. Avant l'expiration, un statut `pending`, `failure` ou `no paid` ne la fait pas passer en échec terminal. À l'expiration, une dernière consultation est effectuée : un paiement confirmé est encaissé, sinon la commande passe en `failed`. La tâche de réconciliation périodique interroge les commandes en attente selon l'espacement progressif existant par commande et applique ce même contrôle final à l'expiration. Une consultation en erreur réseau laisse la commande en attente pour la passe suivante.

Money Fusion n'expose pas d'API de remboursement documentée. Le passage en `refunded` reste une action manuelle via l'endpoint admin existant, qui révoque les jetons de téléchargement. Aucun appel de remboursement automatique n'est effectué.

## Procédure de test

1. Renseigner les variables Money Fusion dans `.env`, activer `PAYMENT_PROVIDER=moneyfusion`, et exposer l'API en HTTPS public pour que Money Fusion joigne le webhook.
2. Créer une commande depuis le frontend avec un numéro nigérien valide et vérifier la redirection vers `url`.
3. Vérifier dans la réponse de création que `provider_reference` n'est pas exposé et que le téléphone n'apparaît pas dans les journaux ou la base.
4. Régler le statut côté Money Fusion ou effectuer un paiement sandbox, contrôler le webhook `200`, le passage en `paid`, `net_amount`, `payment_method_used`, puis la livraison email.
5. Rejouer le webhook et vérifier l'absence de double traitement. Tester un token inconnu, un mauvais secret de chemin et le chemin générique sans secret (`404`).
6. Tester un montant insuffisant pour obtenir `manual_review`, puis un statut `failure` avant expiration (commande encore `pending`) et après expiration (commande `failed`).

## Points à confirmer avec Money Fusion

- Disponibilité et procédure exacte d'un mode test/sandbox.
- Nécessité d'enregistrer une IP fixe d'encaissement et délai de prise en compte.
- Moyens de paiement réellement disponibles au Niger.
- Délai et conditions de reversement des fonds.
- Politique de nouvelle tentative et de signature éventuelle des webhooks.
- Confirmation du format définitif de `personal_Info` et des champs `Montant`, `frais`, `moyen`, `numeroTransaction`.
- Procédure de remboursement, absente de l'API documentée.

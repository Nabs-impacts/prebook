# Progression

## Étapes

| Étape | Statut |
| --- | --- |
| 1. Structure du backend | Terminée |
| 2. Modèles base de données | Terminée |
| 3. Authentification et rôles | Terminée |
| 4. Réglages du site | Terminée |
| 5. Catalogue et avis | Terminée |
| 6. Upload vidéo | Terminée |
| 7. Commandes et paiements | Terminée |
| 8. Tatouage PDF et téléchargement sécurisé | Terminée |
| 9. Statistiques admin | Terminée |
| 10. Optimisation et tests | À faire |
| 11. Frontend utilisateur (`Frontend/Frontend-user`) | Terminée |
| 12. Frontend admin (`Frontend/Frontend-admin`) | Terminée |

## Décisions prises

- Python 3.12 avec FastAPI, SQLAlchemy 2.0 async, Alembic, PostgreSQL, Redis, ARQ, Pydantic v2 et pydantic-settings.
- Architecture router vers service vers repository.
- Configuration centralisée par variables d'environnement avec `.env` et `.env.example`.
- Logs JSON structurés et request-id propagé dans chaque réponse et chaque erreur.
- Erreurs HTTP renvoyées dans une enveloppe JSON uniforme.
- Images Docker multi-stage et exécution avec un utilisateur non-root.
- Health check `GET /api/v1/health` vérifiant PostgreSQL et Redis avec retour `503` en cas de dépendance indisponible.
- Tests unitaires et de contrat HTTP avec pytest et pytest-asyncio, sans dépendance à une base réelle.
- Validation effectuée : `ruff check`, `ruff format --check`, `mypy`, `pytest` (7 tests), `alembic current`, build Docker et health check réel sur PostgreSQL et Redis.
- Conteneur API exécuté avec l'utilisateur non-root `prebook` (uid 1001).
- Modèles créés : `User`, `Ebook`, `Order`, `Review`, `SiteSetting`, `DownloadToken`, `WatermarkedFile` et `PageView`.
- Identifiants UUID générés côté Python, horodatages timezone-aware avec valeurs par défaut côté PostgreSQL.
- Enums PostgreSQL natifs `user_role` et `order_status` stockés avec leurs valeurs métier, supprimés explicitement au downgrade.
- `SiteSetting.value` stocké en JSONB et `SiteSetting.key` utilisé comme clé primaire.
- Index composites pour le catalogue publié, les commandes par utilisateur, ebook, statut et date, les avis approuvés par ebook, et les statistiques de pages vues.
- Contraintes de clés étrangères : suppression d'un utilisateur met `orders.user_id` à NULL, suppression d'un ebook est restreinte si des commandes existent, avis et fichiers liés à une commande supprimés en cascade.
- Contrainte d'unicité sur `provider` et `provider_reference` pour l'idempotence des paiements.
- Relations SQLAlchemy en `lazy="raise"` pour empêcher les chargements implicites et les N+1.
- Migration initiale `6d13fbe94f4d` appliquée, vérifiée en upgrade, downgrade puis upgrade, et validée par `alembic check`.
- Mots de passe hachés avec Argon2 (`argon2-cffi`) et vérification sans révéler l'existence d'un compte.
- JWT signés HS256 : access token de 15 minutes, refresh token de 7 jours avec `jti` et type de jeton. Les refresh tokens sont stockés hachés (SHA-256) dans Redis et consommés atomiquement pour la rotation.
- Révocation des refresh tokens par utilisateur lors d'une désactivation, d'un changement de mot de passe ou d'une suppression. Le logout révoque aussi le `jti` de l'access token jusqu'à son expiration.
- Rate limiting du login dans Redis : 5 tentatives par minute par couple IP/email, réponse `429` au-delà.
- Dépendances `require_admin` et `require_super_admin` basées sur l'utilisateur rechargé depuis la base, afin de prendre en compte immédiatement les désactivations et changements de rôle.
- Règles métier appliquées côté service : auto-suppression et auto-désactivation interdites, dernier super administrateur actif protégé, gestion des administrateurs réservée au super administrateur.
- Table `admin_audit_logs` alimentée à chaque login réussi et à chaque création, modification ou suppression d'administrateur. `admin_id` est mis à NULL à la suppression de l'acteur, `target_id` reste conservé sans clé étrangère.
- Migration `c3a9e5f7b2d1` appliquée et validée par `alembic upgrade`, `alembic downgrade -1`, `alembic upgrade head` et `alembic check`.
- CLI `python -m app.cli create-super-admin` avec email et mot de passe lus depuis `--email`/`--password` ou `SUPER_ADMIN_EMAIL`/`SUPER_ADMIN_PASSWORD`, testée sur PostgreSQL.
- Tests pytest portés à 28 : login réussi et échoué, message générique, compte inactif, rate limiting, rotation et réutilisation des refresh tokens, logout, rôles et permissions, auto-suppression, dernier super administrateur, pagination, audit et révocation après changement de mot de passe.
- Validation finale : `ruff check`, `ruff format --check`, `mypy app tests`, `pytest` (28 tests), `alembic check`.
- Réglages du site stockés dans `site_settings` (JSONB) avec schéma Pydantic strict `extra="forbid"` et valeurs par défaut : `maintenance_mode`, `maintenance_message`, `show_reviews_count`, `show_purchases_count`.
- `SettingsService` lit d'abord Redis (`settings:site`, TTL 300 s), puis charge tous les réglages en une seule requête SQL et met le résultat complet en cache. Chaque modification invalide puis réécrit le cache.
- Les mises à jour partielles utilisent un `INSERT ... ON CONFLICT DO UPDATE` groupé et refusent les clés inconnues, les valeurs nulles et les payloads vides.
- `GET /api/v1/public/settings` renvoie les quatre réglages publics avec `Cache-Control: public, max-age=30` et un `ETag` fort, avec réponse `304` sur `If-None-Match`.
- `GET` et `PATCH /api/v1/admin/settings` sont protégés par `require_admin` et chaque clé modifiée crée une entrée `admin_audit_logs` avec `target_key`, `old_value` et `new_value`.
- Migration `d7b2f4a9c1e6` ajoutant `target_key`, `old_value`, `new_value` à `admin_audit_logs` et la valeur d'enum `settings_updated`.
- Middleware de maintenance : réponse `503` JSON avec message configurable et `Retry-After`, sauf pour `/api/v1/health`, `/api/v1/auth/*`, `/api/v1/admin/*` et `/api/v1/public/settings`. Le middleware lit les réglages via le service et le cache Redis, sans requête SQL directe.
- Helper `SettingsService.resolve_optional_counts` pour les futurs endpoints catalogue : les compteurs désactivés renvoient `None` sans exécuter leur requête de comptage.
- Tests pytest portés à 38 : valeurs par défaut, mise à jour partielle, clés inconnues et payload vide, cache et invalidation, ETag, maintenance et routes exemptées, droits d'accès et audit des réglages.
- Validation finale de l'étape 4 : `ruff format`, `ruff check`, `mypy app tests`, `pytest` (38 tests), `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head` et `alembic check`.
- Catalogue public exposé sous `/api/v1/ebooks` : liste paginée avec champs légers (`summary`), détail complet avec note moyenne calculée par sous-requête SQL agrégée, et avis approuvés paginés.
- Colonnes `summary` et `deleted_at` ajoutées à `ebooks`, avec index `ix_ebooks_is_published_deleted_at_created_at` et `ix_orders_ebook_id_status` via la migration `e5c1a7b3d902`.
- Slug généré automatiquement à la création à partir du titre, translittéré en ASCII et rendu unique par suffixe numérique ; il reste stable lors d'une modification de titre pour préserver les URLs.
- Les compteurs `reviews_count` et `purchases_count` passent par `resolve_optional_counts` : désactivés, ils valent `null` sans aucune requête de comptage. Pour les listes, les compteurs manquants sont calculés par agrégation groupée `IN (...)` puis mis en cache, ce qui évite tout N+1.
- Compteurs stockés séparément dans Redis par ebook (`catalog:counter:reviews:*`, `catalog:counter:purchases:*`, TTL 600 s) et invalidés lors de l'approbation ou de la suppression d'un avis, avec un hook `on_order_paid` prêt pour l'étape commandes.
- Réponses publiques de liste, détail et avis mises en cache Redis avec version de catalogue (`catalog:version`) incrémentée à chaque modification admin, approbation ou suppression d'avis. Les clés incluent les drapeaux d'affichage des compteurs.
- `ETag` fort et `Cache-Control: public, max-age=60` sur les GET publics, avec `304` sur `If-None-Match`. `SettingsService.resolve_optional_counts` accepte désormais des réglages déjà chargés pour éviter des lectures Redis répétées.
- Avis publics créés avec `is_approved = false`, validation stricte Pydantic, suppression itérative des balises HTML et échappement des caractères restants. Rate limiting Redis par IP (`3` dépôts par heure par défaut, configurables).
- Administration du catalogue sous `/api/v1/admin/ebooks` : création, modification, publication, dépublication et suppression. La publication exige une couverture et un PDF ; la suppression est logique si des commandes existent.
- Interface `StorageBackend` avec implémentation `LocalStorageBackend` : PDF dans un dossier privé non monté, couvertures dans un dossier public servi sous `/media`. Ajout de `python-multipart`, d'un volume Docker `storage_data` et des limites de taille configurables.
- Modération sous `/api/v1/admin/reviews` : liste filtrée `pending`/`approved`/`all`, approbation et suppression. Les changements approuvés invalident compteurs et caches publics.
- Tests pytest portés à 50 : liste/détail, brouillon invisible, création et modération d'avis, XSS, rate limiting, compteurs actifs/désactivés sans requête, cache et invalidation, droits admin, slugs uniques, uploads, suppression logique et pagination.
- Validation finale de l'étape 5 : `ruff check`, `ruff format --check`, `mypy app tests`, `pytest` (50 tests), `alembic upgrade head` et `alembic check` sur PostgreSQL temporaire. Les plans `EXPLAIN` confirment l'usage des index de catalogue, d'avis approuvés et de commandes payées.

- Stockage R2 ajouté via `aioboto3` : `R2StorageBackend` expose l'API S3 compatible, est sélectionné par `STORAGE_BACKEND=local|r2` et conserve les PDF privés. Les couvertures utilisent `R2_PUBLIC_BASE_URL`, les PDF passent par une URL présignée de courte durée (`PRESIGNED_URL_TTL_SECONDS`, 300 s par défaut).
- Variables R2 et Cloudflare Stream ajoutées à la configuration et à `.env.example`, avec limites d'upload vidéo configurables (`VIDEO_MAX_DURATION_SECONDS`, `VIDEO_MAX_SIZE_BYTES`).
- Modèle `Video` avec enums natifs `video_provider` et `video_status`, index sur `ebook_id`, `(provider, provider_video_id)` et `status`. `Ebook.preview_video_id` devient une clé étrangère UUID vers `videos.id` avec `ON DELETE SET NULL`, ce qui garantit au plus une vidéo active par ebook.
- Migration `f8a2c4d6e910` appliquée, testée en upgrade, downgrade puis upgrade sur PostgreSQL temporaire et validée par `alembic check`.
- Interface `VideoProvider` avec `CloudflareStreamProvider` (httpx async, direct creator upload, synchronisation, suppression) et `ExternalUrlProvider` (validation YouTube/Vimeo et génération du lien embed).
- Endpoints admin : création d'URL d'upload direct, attachement d'une vidéo externe, synchronisation manuelle du statut et détachement avec suppression distante. Le remplacement conserve l'ancienne vidéo active jusqu'à ce que la nouvelle soit `ready`, puis bascule le pointeur et supprime l'ancienne.
- Webhook `POST /api/v1/webhooks/cloudflare-stream` avec vérification HMAC SHA-256 du header `Webhook-Signature`, mise à jour du statut, de la durée, de la miniature et du flux HLS, invalidation du cache catalogue et exemption du mode maintenance. Le traitement est idempotent, y compris pour les rejeux et les vidéos inconnues.
- Le détail public renvoie un objet `video` (`provider`, `hls_url`, `thumbnail_url`, `duration_seconds`, `embed_url`) uniquement lorsque le statut est `ready`, sans aucun appel Cloudflare : tout provient de PostgreSQL et du cache Redis.
- Tests pytest portés à 63 : upload direct, webhook valide/invalide/rejoué, exemption maintenance, refresh, remplacement, suppression distante, vidéos externes valides et invalides, visibilité publique selon le statut, droits admin et backend R2 mocké (upload, suppression, URL présignée, sélection).
- Validation finale de l'étape 6 : `ruff format --check`, `ruff check`, `mypy app tests`, `pytest` (63 tests), migrations sur PostgreSQL temporaire et aller-retour ORM `Ebook`/`Video`.

- Intégration iPay Money par lien de paiement hébergé, conformément à `docs/ipay-money-api.md`. `IPayMoneyProvider` crée les liens via `POST /external_payments` avec les en-têtes `Authorization`, `Ipay-Target-Environment` et `Ipay-Payment-Type`, stocke la `reference` secrète et la `page_url`, et fixe `payment_expires_at` à 30 minutes. Les GET `/external_payments/{reference}` (public) et `/payments/{reference}` (authentifié, `Ipay-Payment-Type: mobile`) servent respectivement à la consultation du lien et à la vérification de transaction.
- `PaymentProvider` expose `create_payment`, `get_status`, `verify_webhook` et des types `ProviderStatus`/`WebhookEvent`. Le registre ne contient plus de table de correspondance par méthode : `PAYMENT_METHOD_PROVIDERS` et les réglages `payment_*_enabled` sont supprimés au profit du seul réglage `payments_enabled`. Le provider `fake` reste piloté par `PAYMENT_FAKE_ENABLED` et interdit en production.
- Commandes sans compte : `POST /api/v1/orders` ne demande plus de moyen de paiement, lit le prix dans `ebooks.price` (XOF entier), applique un rate limiting Redis par IP et accepte `Idempotency-Key`. La réponse contient `public_id`, statut, montant, devise, `payment_url` et `payment_expires_at`; la référence iPay n'est jamais renvoyée.
- Le lien expiré est recréé à la volée lors de la consultation du statut (`GET /api/v1/orders/{public_id}/status`) ou de la réconciliation, avec une nouvelle référence et une nouvelle `page_url`. Une commande `expired` reste éligible à un paiement tardif jusqu'à la dernière vérification.
- Webhook `POST /api/v1/webhooks/payments/ipay_money` : comparaison à temps constant du header statique `Secret-Hash`, réponse `204` immédiate puis traitement en tâche de fond, exemption du mode maintenance. La commande est retrouvée par `data.external_payment_reference`; `data.reference` est conservée comme référence de transaction iPay. Idempotence Redis sur `(reference, status)`, transitions indépendantes de l'ordre des notifications.
- Avant tout passage à `paid`, le service re-vérifie le lien et, si possible, la transaction via `GET /payments/{reference}`. Le montant brut `amount` doit être supérieur ou égal au montant de la commande; s'il est absent ou inférieur, la commande passe en `manual_review` avec une entrée `admin_audit_logs` et aucune livraison. Un `payment_failed` enregistre `payment_failure_reason` sans fermer la commande, ce qui autorise un nouvel essai sur le même lien. Un `payment_refunded` vérifie la transaction, passe la commande à `refunded` et révoque les tokens de téléchargement.
- Machine d'états : `pending -> paid|failed|expired|manual_review|refunded`, `expired -> paid|failed|manual_review|refunded`, `manual_review -> paid|failed|refunded`, `paid -> refunded`; `failed` et `refunded` sont terminaux. Une transition interdite renvoie `409` côté admin; les tâches de fond ignorent les transitions devenues impossibles.
- Réconciliation ARQ toutes les 2 minutes : commandes `pending` de moins de 2 heures avec espacement exponentiel par commande (2, 4, 8, 16 puis 30 minutes) via Redis, puis dernière vérification des commandes `expired`. La création d'un lien en timeout n'est jamais rejouée automatiquement : la commande est marquée en erreur et le client peut recréer une commande.
- Administration des commandes sous `/api/v1/admin/orders` : filtres sans méthode de paiement, plus les endpoints `POST /api/v1/admin/orders/{id}/refund` et `POST /api/v1/admin/orders/{id}/recheck`, chacun journalisé dans `admin_audit_logs` (`order_refunded`, `order_rechecked`, `payment_manual_review`).
- Migration `a9d4e6f8b1c3` : ajout de `payment_expires_at` et `payment_failure_reason`, suppression de `payment_method`, `payment_instructions` et de l'index `(payment_method, created_at)`, ajout des valeurs d'enum `expired`, `manual_review`, `payment_manual_review`, `order_refunded`, `order_rechecked`, remplacement des réglages par méthode par `payments_enabled`. Validée en `upgrade`, `downgrade -1`, `upgrade head` et `alembic check` sur PostgreSQL 16.
- Tests pytest portés à 96 (1 skip sandbox optionnel) : création de lien, consultation, recréation après expiration, webhook valide/invalide/rejoué/hors ordre, montant insuffisant, échec non terminal, remboursement, réconciliation après webhook perdu, absence de fuite de la référence dans les logs et réponses publiques, endpoints admin et réglage global `payments_enabled`.
- Validation finale de l'étape 7 : `ruff format`, `ruff check`, `mypy app tests`, `pytest` (96 tests), `alembic upgrade`, `alembic downgrade -1`, `alembic upgrade head` et `alembic check`.

## Points à confirmer avec iPay Money

`docs/ipay-money-api.md` décrit l'API de liens de paiement et les webhooks. Les points suivants restent à confirmer avec le support :

- `external_payment_reference` du webhook correspond-il exactement à la `reference` renvoyée à la création du lien ? L'implémentation le suppose.
- `GET /payments/{reference}` fonctionne-t-il avec la `reference` iPay d'un paiement effectué via un lien ? Le service tente cette vérification et retombe sur la consultation du lien en cas de `404`.
- Le champ `page_url` contient-il la `reference` secrète ? Si oui, la renvoyer au client exposerait la référence de consultation, contrairement à la recommandation de la doc.
- Le champ `amount` du webhook inclut-il les frais lorsque ceux-ci sont supportés par le client ? Le contrôle de montant utilise `amount` (brut), conformément à la règle métier.
- Comportement des liens de paiement en sandbox (moyens simulés, numéros de test), non documenté.
- Limites de débit des endpoints de création et de consultation.
- Possibilité de fournir un identifiant de commande ou des métadonnées lors de la création du lien.
- Confirmation que `Secret-Hash` est bien un secret partagé statique sans HMAC ni timestamp.

## Prochaine étape

Étape 10 : optimisation et tests.

## Décisions de l'étape 8

- `WatermarkService` combine `pypdf` pour la fusion page par page d'une surcouche `reportlab`, puis `pikepdf` pour les métadonnées et le chiffrement. Le tatouage visible contient le nom, l'email masqué et le début de l'identifiant de commande ; le tatouage invisible combine les métadonnées Info/XMP et un texte non rendu `PBWM:{watermark_id}` répété sur chaque page.
- Le PDF final est chiffré avec un mot de passe propriétaire aléatoire non stocké et un mot de passe utilisateur vide. Les permissions interdisent la modification et l'extraction. C'est une dissuasion documentée dans `CONTEXT.md`, pas une protection absolue.
- Le travail PDF s'exécute dans un thread via `asyncio.to_thread` et la taille maximale du PDF source est configurable par `WATERMARK_MAX_SOURCE_BYTES`.
- `fulfill_order` est idempotente : verrou de ligne sur la commande, sortie immédiate hors statut `paid`, réutilisation d'un `WatermarkedFile` existant et de `Order.fulfillment_status = done`. ARQ réessaie avec un backoff exponentiel et marque `failed` avec audit après la dernière tentative.
- Les tokens de téléchargement utilisent 32 octets URL-safe, seul leur hash SHA-256 est stocké, avec une durée de 7 jours et 5 téléchargements par défaut configurables. La consommation est un `UPDATE` conditionnel atomique qui vérifie expiration, révocation et quota.
- `DownloadEvent` enregistre le token, la commande, le hash d'IP et le user-agent à chaque téléchargement. Un remboursement révoque les tokens existants via la méthode déjà utilisée par les paiements.
- Le renvoi de lien est limité par IP et par commande dans Redis, révoque les anciens tokens et répond toujours de façon générique.
- Le backend local streame le fichier tatoué depuis le dossier privé ; R2 renvoie une redirection 302 vers une URL présignée courte avec `Content-Disposition` et `Cache-Control: no-store`.
- L'email de livraison utilise `EmailSender` avec `SMTPEmailSender` (`aiosmtplib`) ou `FakeEmailSender` en test. Les logs ne contiennent ni lien complet ni secret, seulement l'identifiant de commande et l'email masqué.
- Migration `e4f6a8b0c2d4` : enum `fulfillment_status`, colonne `orders.fulfillment_status`, `download_tokens.created_at` et `revoked_at`, table `download_events`, unicité du fichier tatoué par commande et nouvelles valeurs d'audit. Validée en upgrade, downgrade puis upgrade sur PostgreSQL.
- Tests pytest portés à 112 (1 skip sandbox optionnel) : tatouage visible et invisible, trace après suppression des métadonnées, fichiers différents par achat, idempotence, exclusion des commandes en revue manuelle ou remboursées, expiration et quota, concurrence sur le dernier téléchargement, révocation après remboursement, renvoi générique, droits admin, régénération, révocation et traçage admin.
- Validation finale de l'étape 8 : `ruff check`, `ruff format --check`, `mypy app tests`, `pytest` (112 tests), et `alembic upgrade`, `downgrade -1`, `upgrade head`, `alembic check`.


## Décisions de l'étape 9

- Tracking public `POST /api/v1/track/pageview` en `204`, exempté de maintenance, avec validation stricte et normalisation du chemin : query string et fragment supprimés, UUID, identifiants numériques et hex longs remplacés par `:id`, slashes multiples compactés.
- Aucune IP brute ni cookie : `visitor_hash = HMAC-SHA256(sel journalier, IP + user-agent)`. Le sel est aléatoire, stocké dans Redis sous `stats:visitor_salt:{date}` avec un TTL de 48 h, donc le hash change chaque jour et n'est pas corrélable dans le temps.
- Le referrer est réduit à son domaine (`www.` retiré) avant stockage, ou `None` pour un accès direct. Les user-agents de bots connus sont ignorés silencieusement.
- Rate limiting Redis par IP (`TRACK_RATE_LIMIT_ATTEMPTS`, `TRACK_RATE_LIMIT_WINDOW_SECONDS`) : au-delà de la limite, l'événement est abandonné mais la réponse reste `204`.
- L'endpoint n'écrit jamais en base : il pousse un événement JSON dans la liste Redis `stats:pageviews:queue`. Toute erreur Redis est journalisée sans IP et absorbée pour ne jamais casser le site.
- Tâche ARQ `flush_page_views` toutes les 30 secondes : lecture par lot, insertion groupée dans `page_views`, commit puis `LTRIM`. Une tâche `aggregate_daily_stats` tourne toutes les 10 minutes sur le jour courant et la veille ; `purge_page_views` supprime quotidiennement les `PageView` de plus de 90 jours (`STATS_PAGEVIEW_RETENTION_DAYS`).
- Table `daily_stats` avec index unique `(date, ebook_id) NULLS NOT DISTINCT` pour que la ligne globale (`ebook_id NULL`) soit unique, et upsert `ON CONFLICT` idempotent. L'agrégation recalcule les valeurs complètes au lieu de les incrémenter, donc une relance ne double rien.
- Les limites de jours utilisent `STATS_TIMEZONE` (défaut `Africa/Niamey`) via `zoneinfo`, avec conversion en UTC pour interroger les colonnes `timestamptz`. La dépendance `tzdata` garantit le fuseau dans l'image Docker.
- Les ventes sont comptées par `paid_at` ; les commandes créées par `created_at`. `revenue` stocke le brut payé et `refunded_amount` les remboursements ; le net est `revenue - refunded_amount`. Une commande remboursée reste comptée dans `orders_paid` et alimente `orders_refunded`.
- `Order.payment_method_used` et `Order.net_amount` sont ajoutés par la migration `b6e8f0a2c4d6` et alimentés depuis le webhook iPay (`data.payment_method`, `data.net_amount`) avec repli sur la vérification de transaction.
- Les endpoints admin `/api/v1/admin/stats/*` sont protégés par `require_admin`, avec `from`/`to` (30 derniers jours par défaut), plafond de période, cache Redis de 60 s et fusion du jour courant calculé en direct. L'export CSV est réservé au `super_admin` et streamé par lots.
- Pages et referrers utilisent des requêtes `PageView` bornées à la période demandée (index `created_at`, `path` et `created_at + referrer`), sans scan complet de la table. Les autres agrégats passent par `daily_stats`, sauf le jour courant.
- Index ajoutés ou confirmés : `page_views.created_at`, `page_views.path`, `page_views.created_at + referrer`, `orders.paid_at`, `orders.status`, `daily_stats.date`. Les plans `EXPLAIN` confirment l'usage des index avec `enable_seqscan=off`.
- Migration `b6e8f0a2c4d6` validée par `alembic upgrade`, `downgrade -1`, `upgrade head` et `alembic check`. Test manuel d'upsert avec `NULLS NOT DISTINCT` réussi sur PostgreSQL 16.
- Tests pytest portés à 128 (1 skip sandbox optionnel) : normalisation du chemin et du referrer, bots, rate limiting, sel journalier, absence d'accès base dans la requête, insertion par lot, idempotence de l'agrégation, frontière de fuseau horaire, remboursements soustraits, jours vides à zéro, comparaison de période, cache, droits admin/super_admin sur l'export, purge de rétention et webhook qui renseigne `payment_method_used` et `net_amount`.
- Validation finale de l'étape 9 : `ruff format`, `ruff check`, `mypy app tests`, `pytest` (128 passed, 1 skipped), `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head`, `alembic check` et `EXPLAIN`.

## Décisions du Frontend utilisateur

- Structure créée à la racine : `Frontend/Frontend-user` (React 19 + TypeScript + Vite + React Router) et dossier `Frontend/Frontend-admin` préparé.
- Client HTTP typé strictement sur les schémas FastAPI (`/api/v1/public/settings`, `/api/v1/ebooks`, `/api/v1/ebooks/{slug}`, `/api/v1/ebooks/{slug}/reviews`, `/api/v1/orders`, `/api/v1/orders/{public_id}/status`, `/api/v1/downloads/{token}`, `/api/v1/downloads/resend`, `/api/v1/track/pageview`), avec prise en charge de l'enveloppe d'erreur uniforme et du mode maintenance (`503` + réglage `maintenance_mode`).
- Page d'accueil `/` affichant directement la page de vente complète lorsqu'un seul ebook est publié (ou la grille catalogue sinon), avec aperçu vidéo (`external_url` / `cloudflare_stream`), avis paginés et soumission d'avis modérés.
- Checkout avec `Idempotency-Key` UUID, respect de `payments_enabled`, redirection vers `/orders/:publicId` avec lien de paiement hébergé (`payment_url`), polling automatique toutes les 5 secondes en statut `pending`, renvoi de lien de téléchargement et page `/downloads/:token` et `/downloads/resend`.
- Proxy Vite configuré sur `/api` et `/media` vers `http://localhost:8000` (et `VITE_API_BASE_URL` optionnel).
- Validation : `npm run typecheck` (`tsc -b --noEmit`) et `npm run build` (`vite build`) réussis, aucun commentaire dans le code.

## Décisions du Frontend admin

- Application créée dans `Frontend/Frontend-admin` (React 19 + TypeScript + Vite sur le port `5174`, proxy `/api` et `/media` vers `http://localhost:8000`).
- Authentification JWT (`login`, `refresh`, `logout`, `me`) avec rotation des refresh tokens gérée de façon centralisée sur `401` sans double consommation concurrente.
- Pages implémentées et alignées sur les schémas FastAPI :
  - Statistiques (`overview`, `timeseries`, `ebooks`, `pages`, `referrers`, `payments`, `funnel`, export CSV réservé au `super_admin`).
  - Ebooks et vidéos (CRUD, publication/dépublication, upload PDF et couverture, URL vidéo externe, upload direct Cloudflare Stream, synchronisation et détachement).
  - Commandes et DRM (filtres, détail, `recheck`, `refund`, liste/régénération/révocation des tokens et événements de téléchargement, traçage de PDF tatoué).
  - Modération des avis (`pending`/`approved`/`all`, approbation et suppression).
  - Réglages du site (`payments_enabled`, `show_reviews_count`, `show_purchases_count`, `maintenance_mode`, `maintenance_message`).
  - Gestion des administrateurs réservée au `super_admin` (création, activation/désactivation, réinitialisation du mot de passe, suppression).
- Validation : `npm run typecheck` (`tsc -b --noEmit`) et `npm run build` (`vite build`) réussis, aucun commentaire dans le code.
- Ajout des éléments frontend générés/indésirables au `.gitignore` racine (`node_modules/`, `*.tsbuildinfo`, `.vite/`, caches, journaux npm/yarn/pnpm, rapports de couverture/tests) et désindexation des fichiers `tsconfig.tsbuildinfo` dans `Frontend/Frontend-user` et `Frontend/Frontend-admin`.

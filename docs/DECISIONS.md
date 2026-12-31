# Décisions techniques

Ce document archive les décisions détaillées du projet. L'état d'avancement synthétique reste dans `PROGRESS.md`.

## Socle

- Python 3.12, FastAPI, SQLAlchemy 2.0 async, Alembic, PostgreSQL, Redis, ARQ, Pydantic v2 et pydantic-settings.
- Architecture router vers service vers repository.
- Configuration centralisée par variables d'environnement avec `.env` et `.env.example`.
- Logs JSON structurés et request-id propagé dans chaque réponse et chaque erreur.
- Erreurs HTTP renvoyées dans une enveloppe JSON uniforme.
- Images Docker multi-stage et exécution avec un utilisateur non-root.
- Tests unitaires et de contrat HTTP avec pytest et pytest-asyncio, sans dépendance à une base réelle pour la majorité des cas.

## Modèles

- Modèles : `User`, `Ebook`, `Order`, `Review`, `SiteSetting`, `DownloadToken`, `WatermarkedFile`, `Video`, `PageView`, `AdminAuditLog`.
- Identifiants UUID générés côté Python, horodatages timezone-aware.
- Enums PostgreSQL natifs stockés avec leurs valeurs métier.
- `SiteSetting.value` en JSONB et `SiteSetting.key` comme clé primaire.
- Index composites pour le catalogue publié, les commandes, les avis approuvés et les statistiques.
- Relations SQLAlchemy en `lazy="raise"` pour empêcher les N+1.
- Suppression logique des ebooks lorsqu'une commande existe.

## Authentification et administration

- Mots de passe hachés avec Argon2 (`argon2-cffi`).
- JWT HS256 : access token de 15 minutes, refresh token de 7 jours avec `jti` et type.
- Refresh tokens stockés hachés en SHA-256 dans Redis, rotation atomique et révocation.
- Révocation des refresh tokens lors d'une désactivation, d'un changement de mot de passe ou d'une suppression.
- Rate limiting du login dans Redis : 5 tentatives par minute par couple IP/email.
- Dépendances `require_admin` et `require_super_admin` rechargeant l'utilisateur depuis la base.
- Auto-suppression et auto-désactivation interdites, dernier super administrateur actif protégé.
- Table `admin_audit_logs` alimentée à chaque login réussi et chaque mutation administrative.
- CLI `python -m app.cli create-super-admin` avec arguments ou variables d'environnement.

## Réglages et maintenance

- Réglages dans `site_settings` avec schéma Pydantic strict `extra="forbid"`.
- Valeurs par défaut : `maintenance_mode`, `maintenance_message`, `show_reviews_count`, `show_purchases_count`, `payments_enabled`.
- `SettingsService` lit Redis puis charge tous les réglages en une requête SQL, avec cache de 300 secondes.
- Mises à jour partielles via `INSERT ... ON CONFLICT DO UPDATE` groupé, refus des clés inconnues et des payloads vides.
- `GET /api/v1/public/settings` avec `Cache-Control`, `ETag` fort et `304`.
- Middleware de maintenance : `503` JSON avec `Retry-After`, sauf routes de santé, auth, admin et réglages publics.
- `resolve_optional_counts` évite les requêtes de comptage lorsque les compteurs sont désactivés.

## Catalogue et avis

- Catalogue public sous `/api/v1/ebooks` : liste paginée avec champs légers, détail complet, avis approuvés paginés.
- Slug généré depuis le titre, translittéré en ASCII, unique par suffixe et stable lors d'une modification de titre.
- Compteurs d'avis et d'achats dans Redis, calculés par agrégation groupée pour éviter les N+1.
- Cache Redis versionné par `catalog:version`, invalidé à chaque mutation admin ou modération.
- `ETag` fort et `Cache-Control` sur les GET publics.
- Avis publics créés avec `is_approved = false`, validation stricte, suppression itérative des balises HTML et échappement.
- Rate limiting Redis par IP pour les avis.
- Administration du catalogue : création, modification, publication, dépublication et suppression.
- Publication exigeant une couverture et un PDF.
- Stockage local avec PDF privé et couvertures publiques sous `/media`.
- Modération admin des avis avec invalidation des compteurs et caches publics.

## Stockage et vidéo

- `StorageBackend` avec `LocalStorageBackend` et `R2StorageBackend`.
- R2 sélectionné par `STORAGE_BACKEND=r2`, PDF privés et couvertures via `R2_PUBLIC_BASE_URL`.
- Le montage statique `/media` n'est enregistré qu'avec `STORAGE_BACKEND=local` ; en R2, les médias publics sont servis par `R2_PUBLIC_BASE_URL` et le répertoire local `/app/storage/public` n'est pas requis au démarrage.
- PDF servis par URL présignée courte pour R2.
- Modèle `Video` avec enums `video_provider` et `video_status`, index sur ebook, provider et statut.
- `Ebook.preview_video_id` pointe vers `videos.id` avec `ON DELETE SET NULL`.
- `CloudflareStreamProvider` : upload direct, synchronisation, suppression.
- `ExternalUrlProvider` : validation YouTube/Vimeo et génération du lien embed.
- Remplacement d'une vidéo conservant l'ancienne jusqu'à ce que la nouvelle soit prête.
- Webhook Cloudflare Stream avec HMAC SHA-256, idempotence, mise à jour du statut et invalidation du cache.
- Détail public renvoyant uniquement les vidéos prêtes, sans appel Cloudflare à la lecture.

## Commandes et paiements

- Paiement iPay Money par lien hébergé, conformément à `docs/ipay-money-api.md`.
- `IPayMoneyProvider` crée les liens via `POST /external_payments` avec les en-têtes iPay, stocke la référence secrète et la page de paiement, et fixe l'expiration à 30 minutes.
- `GET /external_payments/{reference}` et `GET /payments/{reference}` servent à la consultation et à la vérification.
- `PaymentProvider` expose `create_payment`, `get_status` et `verify_webhook`.
- Le registre utilise le seul réglage `payments_enabled`. Le provider `fake` est piloté par `PAYMENT_FAKE_ENABLED` et interdit en production.
- Commandes sans compte via `POST /api/v1/orders`, prix lu en base en XOF, rate limiting Redis par IP et `Idempotency-Key`.
- La réponse contient `public_id`, statut, montant, devise, `payment_url` et `payment_expires_at`, jamais la référence iPay.
- Le lien expiré est recréé à la volée lors de la consultation du statut ou de la réconciliation.
- Webhook `POST /api/v1/webhooks/payments/{provider}` : comparaison à temps constant du header `Secret-Hash`, réponse `204` immédiate, traitement en arrière-plan, exemption de maintenance.
- Idempotence Redis sur `(reference, status)` et transitions indépendantes de l'ordre des notifications.
- Avant `paid`, vérification du lien et si possible de la transaction. Un montant insuffisant passe la commande en `manual_review` avec audit et sans livraison.
- Un `payment_failed` enregistre la raison sans fermer la commande.
- Un `payment_refunded` vérifie la transaction, passe la commande en `refunded` et révoque les jetons.
- Machine d'états : `pending -> paid|failed|expired|manual_review|refunded`, `expired -> paid|failed|manual_review|refunded`, `manual_review -> paid|failed|refunded`, `paid -> refunded`.
- Réconciliation ARQ toutes les 2 minutes pour les commandes pending récentes, avec backoff exponentiel, puis dernière vérification des expirées.
- Administration des commandes : filtres, remboursement et revérification, journalisés dans `admin_audit_logs`.
- Le fournisseur fake garde son état en mémoire et n'est branché que dans les tests.

## Tatouage et téléchargement

- `WatermarkService` combine pypdf pour la fusion page par page, ReportLab pour la surcouche et pikepdf pour les métadonnées et le chiffrement.
- Tatouage visible : nom, email masqué et début de l'identifiant de commande.
- Tatouage invisible : métadonnées Info/XMP et texte non rendu `PBWM:{watermark_id}` répété sur chaque page.
- PDF final chiffré avec un mot de passe propriétaire aléatoire non stocké.
- Permissions interdisant modification et extraction.
- Travail PDF exécuté dans un thread via `asyncio.to_thread`, avec taille source maximale configurable.
- `fulfill_order` idempotente : verrou de ligne, sortie si déjà traitée, réutilisation du fichier tatoué existant.
- ARQ réessaie avec backoff exponentiel et marque `failed` avec audit après la dernière tentative.
- Tokens de téléchargement de 32 octets URL-safe, seul le hash SHA-256 est stocké, durée de 7 jours et 5 téléchargements par défaut.
- Consommation atomique par `UPDATE` conditionnel vérifiant expiration, révocation et quota.
- `DownloadEvent` enregistre token, commande, hash d'IP et user-agent.
- Renvoi de lien limité par IP et par commande, révoquant les anciens tokens, avec réponse générique.
- Backend local : streaming depuis le dossier privé. R2 : redirection 302 vers une URL présignée courte.
- Email de livraison via `EmailSender` avec `SMTPEmailSender` ou `FakeEmailSender` en test.
- Logs sans lien complet ni secret, seulement identifiant de commande et email masqué.

## Statistiques

- Tracking public `POST /api/v1/track/pageview` en `204`, exempté de maintenance.
- Normalisation du chemin : query string et fragment supprimés, UUID et identifiants remplacés par `:id`, slashes compactés.
- Aucune IP brute ni cookie : `visitor_hash = HMAC-SHA256(sel journalier, IP + user-agent)`.
- Sel aléatoire dans Redis avec TTL de 48 heures.
- Referrer réduit à son domaine, bots connus ignorés.
- Rate limiting Redis par IP ; au-delà de la limite l'événement est abandonné mais la réponse reste `204`.
- L'endpoint n'écrit pas en base : il pousse dans la liste Redis `stats:pageviews:queue`.
- Tâche ARQ `flush_page_views` toutes les 30 secondes, insertion groupée puis `LTRIM`.
- `aggregate_daily_stats` toutes les 10 minutes sur le jour courant et la veille.
- `purge_page_views` supprime les vues de plus de 90 jours.
- Table `daily_stats` avec index unique `(date, ebook_id) NULLS NOT DISTINCT` et upsert idempotent.
- Fuseau `STATS_TIMEZONE` (`Africa/Niamey` par défaut) via zoneinfo, conversion UTC pour les colonnes `timestamptz`.
- Ventes comptées par `paid_at`, commandes par `created_at`, revenu brut et remboursements séparés.
- Endpoints admin `/api/v1/admin/stats/*` protégés par `require_admin`, cache Redis de 60 secondes.
- Export CSV réservé au `super_admin` et streamé par lots.
- Index sur `page_views.created_at`, `page_views.path`, `page_views.created_at + referrer`, `orders.paid_at`, `orders.status`, `daily_stats.date`.

## Frontend utilisateur

- `Frontend/Frontend-user` : React 19, TypeScript, Vite, React Router.
- Client HTTP typé sur les schémas FastAPI, avec enveloppe d'erreur et mode maintenance.
- Page d'accueil affichant une page de vente complète pour un ebook unique ou une grille catalogue.
- Aperçu vidéo, avis paginés et soumission d'avis modérés.
- Checkout avec `Idempotency-Key` UUID, respect de `payments_enabled` et redirection vers le lien hébergé.
- Polling du statut toutes les 5 secondes pendant `pending`.
- Pages de renvoi et de téléchargement.
- Proxy Vite `/api` et `/media` vers `http://localhost:8000`, avec `VITE_API_BASE_URL` optionnel.

## Page de vente du frontend utilisateur

- Contenu marketing centralisé et typé dans `src/content/landing.ts`, marqué provisoire ; aucun texte de vente n'est dispersé dans les composants.
- Données marchandes lues depuis l'API : titre, prix, vidéo, couverture, notes et `purchases_count`.
- Un composant par section : header, hero, parcours, bonus, prix, preuve sociale, message fort, FAQ, footer et dialogue de commande.
- Illustrations SVG/CSS locales : courbe de progression dessinée au défilement via `requestAnimationFrame`, étoile à dégradés, grille légère.
- Respect de `prefers-reduced-motion` : courbe affichée entièrement, transitions neutralisées.
- Police Inter auto-hébergée en WOFF2 ; vidéo chargée au clic ; images sous la ligne de flottaison en `loading="lazy"` avec dimensions fixes.
- Boutons d'achat branchés sur le flux existant : formulaire nom/email, `POST /orders` avec `Idempotency-Key`, redirection vers `payment_url`.
- Barre d'achat collante mobile affichée après le hero via `IntersectionObserver`.
- Carrousel de témoignages en scroll-snap CSS, navigation clavier, flèches et pagination, sans bibliothèque externe.
- SEO : métadonnées dynamiques, Open Graph, JSON-LD `Product`, `sitemap.xml`, `robots.txt`, un seul `h1`.
- Tests Vitest sur le compteur conditionnel, le bouton d'achat, la FAQ et le carrousel.

## Frontend admin

- `Frontend/Frontend-admin` : React 19, TypeScript, Vite, port `5174`.
- Authentification JWT avec rotation centralisée sur `401` et sans double consommation concurrente.
- Statistiques : overview, timeseries, ebooks, pages, referrers, payments, funnel et export CSV super admin.
- Ebooks et vidéos : CRUD, publication, upload PDF et couverture, vidéo externe, upload direct Cloudflare Stream, synchronisation et détachement.
- Commandes et DRM : filtres, détail, recheck, refund, jetons et événements, régénération, révocation et traçage de PDF.
- Modération des avis : pending, approved, all, approbation et suppression.
- Réglages du site.
- Gestion des administrateurs réservée au super admin.

## Docker

- `docker-compose.yml` utilise le contexte `./Backend`.
- Services : `postgres`, `redis`, `migrate`, `api`, `worker`, `frontend-user`, `frontend-admin`.
- `migrate` exécute `alembic upgrade head` puis s'arrête.
- `api` attend la fin des migrations et expose un healthcheck sur `/api/v1/health`.
- `worker` exécute `arq app.tasks.worker.WorkerSettings`.
- Frontends multi-stage `node:20-alpine` puis `nginx:1.27-alpine`.
- Nginx proxifie `/api/` et `/media/` vers `http://api:8000`, accepte 60 Mo et sert le fallback SPA.
- `CORS_ORIGINS` inclut `http://localhost:5173` et `http://localhost:5174`.

## Points à confirmer avec iPay Money

- `external_payment_reference` du webhook correspond-il exactement à la référence renvoyée à la création du lien ?
- `GET /payments/{reference}` fonctionne-t-il avec la référence iPay d'un paiement effectué via un lien ?
- Le champ `page_url` contient-il la référence secrète ?
- Le champ `amount` du webhook inclut-il les frais lorsque ceux-ci sont supportés par le client ?
- Comportement des liens de paiement en sandbox.
- Limites de débit des endpoints de création et de consultation.
- Possibilité de fournir un identifiant de commande ou des métadonnées lors de la création du lien.
- Confirmation que `Secret-Hash` est un secret partagé statique sans HMAC ni timestamp.


## Durcissement et déploiement production

- La configuration refuse de démarrer en production si `SECRET_KEY` est faible, `DEBUG` actif, `CORS_ORIGINS` contient `*`, `FRONTEND_BASE_URL` n'est pas HTTPS, le paiement fake est actif ou un secret iPay/SMTP/R2 requis manque.
- OpenAPI, Swagger et ReDoc sont désactivés quand `DOCS_ENABLED=false`, valeur forcée en production.
- Middlewares : identifiant de requête, journalisation, maintenance, en-têtes de sécurité, limite de taille et compression.
- `GET /api/v1/health` ne vérifie que le processus ; `GET /api/v1/ready` vérifie PostgreSQL et Redis et répond `503` si une dépendance est indisponible.
- Sentry est optionnel, sans PII, avec nettoyage récursif des emails, jetons, secrets et références avant envoi.
- Les journaux JSON masquent emails, jetons Bearer et champs sensibles.
- PostgreSQL et Redis utilisent des timeouts, des limites de pool et un `application_name` explicite.
- Les URLs vidéo externes doivent être HTTPS, sans identifiants, sans IP privée ou locale et sur un domaine supporté.
- Les demandes de téléchargement sont limitées par IP, en plus de la limitation du renvoi d'email et des tentatives par commande.
- Un super admin peut réinitialiser le mot de passe d'un administrateur ; l'action est auditée. Une commande CLI de secours existe.
- `docker-compose.prod.yml` sépare API, worker, PostgreSQL, Redis et Caddy ; PostgreSQL et Redis ne publient aucun port hôte.
- Les sauvegardes PostgreSQL sont chiffrées, vérifiées par SHA-256 et soumises à rotation.
- La CI exécute ruff, mypy, pytest avec couverture, `pip-audit`, les migrations et le build Docker.
- Les tests de charge utilisent un script k6 versionné, avec seuils p95 et scénario de commande optionnel selon la disponibilité du provider de paiement.


## Money Fusion comme fournisseur par défaut

- `PAYMENT_PROVIDER=moneyfusion` est la valeur par défaut ; iPay Money reste dans le registre et `fake` reste réservé au développement et aux tests. Les routers et tâches utilisent le provider issu de la configuration.
- `MoneyFusionProvider` crée un paiement via l'URL secrète `MONEYFUSION_API_URL`, avec `totalPrice`, `article`, `numeroSend`, `nomclient`, `personal_Info`, `return_url` et `webhook_url`. Le token est stocké dans `provider_reference` et l'URL dans `payment_url` ; le token n'est jamais exposé publiquement.
- Le téléphone acheteur est obligatoire sur `POST /orders`, validé et normalisé au format Niger `+227` suivi de 8 chiffres, transmis au provider puis jamais stocké ni journalisé. Le checkout frontend collecte ce champ.
- Le webhook Money Fusion utilise un secret de chemin comparé en temps constant sur `/api/v1/webhooks/payments/moneyfusion/{secret}`, répond `200`, ignore les tokens inconnus, ne fait pas confiance au corps et revérifie le statut via `paiementNotif`. Le chemin générique `/webhooks/payments/moneyfusion` répond `404`. Le secret de chemin est masqué dans les journaux.
- `Montant` est enregistré dans `net_amount`, `moyen` dans `payment_method_used`, et le paiement n'est accepté que si le statut est `paid` avec `Montant + frais >= amount` ; sinon revue manuelle `amount_mismatch`.
- Un statut `failure` ou `no paid` reste une tentative non terminale : la commande demeure `pending` jusqu'à `MONEYFUSION_ORDER_TTL_MINUTES`, avec dernière vérification puis passage à `failed`. La réconciliation périodique applique ce contrôle en conservant l'espacement progressif par commande.
- Les remboursements Money Fusion restent manuels via l'endpoint admin existant, avec révocation des jetons de téléchargement. La documentation et les points à confirmer figurent dans `docs/MONEYFUSION.md`.
- La validation de production exige HTTPS pour les URLs Money Fusion, l'URL publique API et le frontend, et les secrets requis conditionnellement au provider actif. Le webhook Money Fusion utilise par défaut une limite généreuse de 600 tentatives par minute et par IP.


## Coupons et commandes gratuites

- Les commandes dont le total serveur est nul (`amount=0`, ebook gratuit ou coupon couvrant le prix) sont créées avec `provider="free"`, finalisées immédiatement en `PAID` et ne contactent aucun provider de paiement. Le téléphone n'est pas requis et `payments_enabled` ne bloque pas une commande gratuite.
- Un anti-doublon gratuit par ebook et email (comparaison insensible à la casse) renvoie `delivery_email` sans exposer l'ancienne commande : `public_id` est nullable dans la réponse, aucune nouvelle commande ni notification n'est créée.
- Les coupons supportent un pourcentage (1 à 100, arrondi FCFA au plus proche via `(montant * valeur + 50) // 100`) ou un montant fixe, avec portée globale ou limitée à un ebook, dates de validité, activation et quota `max_uses`.
- `max_uses` compte les commandes `PAID` et `PENDING` non expirées (`payment_expires_at` nul ou futur) ; les commandes `FAILED`/`EXPIRED` libèrent l'utilisation. La création de commande verrouille le coupon avec `SELECT FOR UPDATE` pour sérialiser les quotas.
- Les réponses d'erreur de coupon invalide, expiré, inactif, hors ebook ou épuisé restent génériques (`Code promo invalide ou expiré.`) pour éviter d'exposer l'état des coupons.
- La validation publique `POST /api/v1/coupons/validate` est limitée par IP via Redis (10 tentatives par minute par défaut) et renvoie le prix initial, la remise et le total.
- Les commandes stockent `original_amount` et `discount_amount`, avec backfill de `original_amount = amount` pour l'existant ; les réponses publiques et admin exposent le détail de remise et le code coupon côté admin.
- Les audits admin `coupon_created`, `coupon_updated` et `coupon_deleted` sont enregistrés. Un coupon déjà référencé par une commande n'est jamais supprimé physiquement : il est désactivé pour conserver l'historique.

## Livraison des commandes et téléchargement unique

- `enqueue_job` ne doit jamais recevoir `_max_tries` : arq 0.28 ne le connaît pas comme paramètre réservé et le transmet à la coroutine, ce qui fait échouer `fulfill_order` instantanément (`TypeError`) sans retry ni email. Le nombre de tentatives reste géré par `FULFILLMENT_MAX_TRIES` et `job_try` côté tâche.
- La réconciliation ARQ ré-enfile `fulfill_order` pour les commandes `PAID` dont `fulfillment_status` reste `PENDING` depuis plus de 30 minutes (job perdu), sans toucher aux `FAILED` qui attendent une action admin.
- Un échec d'envoi SMTP est journalisé en `ERROR` (`delivery_email_failed`) puis relancé via `Retry` ARQ ; après épuisement, `mark_failed` passe `fulfillment_status` à `FAILED` avec audit `ORDER_FULFILLMENT_FAILED` et motif détaillé.
- `POST /api/v1/admin/orders/{id}/resend-delivery` renvoie la livraison : si `fulfillment_status` est `DONE`, il révoque les anciens jetons, en émet un nouveau et renvoie l'email ; sinon il relance `FulfillmentService.fulfill` (idempotent, réutilise le PDF watermarké). L'action est auditée `ORDER_DELIVERY_RESENT`.
- `POST /api/v1/downloads/resend` tente désormais le fulfillment en ligne quand la commande est payée mais pas encore livrée, au lieu d'ignorer silencieusement la demande.
- `fulfillment_status` est exposé dans `GET /orders/{id}/status` et dans les réponses admin pour piloter l'état « Préparation… » côté client.
- Téléchargement unique depuis l'écran de commande : `POST /orders` génère un claim token aléatoire de 32 octets, n'en stocke que le hash SHA-256 avec une expiration de 30 minutes, et ne le renvoie en clair que dans la réponse de création (jamais lors d'un rejeu d'idempotence ni pour un doublon gratuit existant).
- `POST /api/v1/orders/{id}/claim-download` exige la commande `PAID`, le fichier watermarké prêt, un token valide non utilisé et non expiré ; la consommation est atomique (`UPDATE … WHERE claim_token_used_at IS NULL`), un double clic n'obtient qu'une seule URL. Le endpoint émet un `DownloadToken` à usage unique de 30 minutes puis renvoie l'URL `/downloads/{token}` existante, ce qui réutilise quotas, événements et streaming/redirection.
- Tous les contrôles et la génération du fichier précèdent la consommation du claim : toute erreur avant le commit laisse le token utilisable (« retry tant que pas de 200 »). Une fois l'URL remise, la coupure réseau relève du `DownloadToken` à usage unique, comme pour le lien email.
- Le frontend utilisateur conserve le claim token en `sessionStorage` (jamais dans l'URL) et affiche « Télécharger mon guide », « Préparation… » tant que `fulfillment_status != done`, puis « Déjà téléchargé, utilise le lien reçu par email » après usage ou conflit.
- MoneyFusion ne documente pas de montant minimum dans `docs/MONEYFUSION.md` : aucun minimum n'est inventé pour ce provider (`min_amount` par défaut à 1 pour un total payant) ; iPay Money conserve sa limite existante de 50 XOF et un attribut `min_amount` est disponible pour un futur réglage. Le minimum éventuel MoneyFusion reste à confirmer avec le compte marchand.

## Interface utilisateur

- Le bouton d'en-tête des pages de vente et des pages standard est uniformément « Retrouver mon lien » et pointe vers `/downloads/resend`, y compris pour les ebooks payants ; les CTA d'achat (hero, pricing, message fort, barre sticky, dialogue de commande) restent inchangés.
- Les emojis et symboles décoratifs du frontend utilisateur sont remplacés par `lucide-react` (icônes SVG inline, `aria-hidden`) : cibles/icônes de bullets du hero, bonus, sceau dans le texte, coche de garantie, étoiles de notation (pleines/vides) et flèches de CTA. Les couleurs des étoiles restent portées par les classes CSS existantes.
- Les sections sous la ligne de flottaison de la page de vente (`PathSection`, `BonusSection`, `PricingSection`, `SocialProofSection`, `StrongMessageSection`, `FaqSection`, `LandingFooter`) sont chargées via `React.lazy` dans `EbookSalesView` pour réduire le bundle initial ; hero, header, barre sticky et dialogue de commande restent synchrones.
- Suggestion de correction d'email 100 % locale (`lib/emailSuggestion.ts`, distance de Damerau-Levenshtein avec transposition, seuil strict ≤ 1-2 selon la longueur) affichée au blur via `EmailInput` ; jamais de correction automatique ni de blocage, et la suggestion ne dépend que du domaine saisi, jamais d'une requête serveur.

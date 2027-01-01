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
| 10. Optimisation et tests | En cours |
| 11. Frontend utilisateur | Terminée |
| 12. Frontend admin | Terminée |

## État actuel

- Backend complet : authentification, réglages, catalogue, avis, vidéos, commandes, Money Fusion par défaut avec iPay conservé, réconciliation, tatouage, téléchargement, statistiques et administration.
- Deux frontends React/Vite opérationnels avec build Docker et proxy API.
- Docker Compose orchestre PostgreSQL, Redis, migrations, API, worker et frontends.
- `.env` local nettoyé pour Money Fusion : variables iPay supprimées, `PAYMENT_PROVIDER=moneyfusion`, `PAYMENT_FAKE_ENABLED=false`, secret de chemin webhook généré ; `MONEYFUSION_API_URL` reste à renseigner avec le lien fourni par Money Fusion.
- Backend déployé en production sur le VPS : `api.tenora-digital.store`, stack `docker-compose.prod.yml` saine (PostgreSQL, Redis, API, worker, Caddy), migrations à jour, TLS Let's Encrypt actif, `GET /api/v1/health` et `/api/v1/ready` en `200`, CORS autorisé pour `https://tenora-digital.store`, `https://www.tenora-digital.store`, `https://admin.tenora-digital.store` et les deux frontends Vercel.
- Reste à finaliser côté exploitation : installation de `cron` par l'utilisateur root sur le VPS, saisie de la phrase de passe pour la sauvegarde quotidienne dans le crontab de `deploy`, création du super administrateur et définition de `VITE_API_BASE_URL=https://api.tenora-digital.store` sur les deux projets Vercel.
- Une passe de réorganisation est en cours : audit, hygiène Git, documentation, smoke test et contrôles finaux.
- Durcissement production appliqué : configuration validée au démarrage, en-têtes de sécurité, limitation de taille, Sentry avec scrubbing, journaux JSON masqués, sondes liveness/readiness séparées, timeouts base/Redis, durcissement des URLs vidéo externes, rate limiting des téléchargements et réinitialisation de mot de passe admin auditée.
- Déploiement production documenté : `docker-compose.prod.yml`, Caddy HTTPS, PostgreSQL/Redis non exposés, sauvegardes chiffrées et pipeline CI.
- Page de vente du Frontend utilisateur et pages secondaires (catalogue multi-ebooks, suivi de commande, renvoi, téléchargement, mentions légales, CGV, maintenance) refondues sur le design `plusjamaisperdu.fr` et la maquette `docs/reference/landing-reference.html`.
- Ebooks gratuits et coupons de réduction implémentés de bout en bout : commande gratuite `provider=free` sans téléphone, anti-doublon par email avec `delivery_email`, CRUD admin des coupons avec audit, validation publique limitée par IP, remises en pourcentage ou montant fixe, `max_uses` verrouillé en transaction, affichage `Gratuit` et code promo dans les deux frontends.
- Backend coupons et commandes gratuites déployé sur le VPS : commit `8b71469`, migration `c7d4e8f1a2b3` appliquée, API et worker reconstruits et sains, `GET /api/v1/health`, `/api/v1/ready` et `POST /api/v1/coupons/validate` opérationnels.
- Correctif critique livraison : `fulfill_order` échouait instantanément en production (`TypeError: _max_tries`, paramètre arq invalide passé à `enqueue_job`) — aucun email de commande n'était jamais parti. Bug corrigé, échec SMTP loggé `ERROR`, retry ARQ conservé, `fulfillment_status=FAILED` audité, endpoint admin `resend-delivery` avec bouton « Renvoyer », resend public capable de relancer un fulfillment en attente, et ré-enfilement automatique des commandes payées dont la livraison est bloquée depuis plus de 30 min.
- Téléchargement unique depuis l'écran de commande : claim token hashé (SHA-256) expirant en 30 min, renvoyé une seule fois à la création, endpoint `claim-download` à consommation atomique émettant un `DownloadToken` à usage unique, bouton « Télécharger mon guide » / « Préparation… » dans le frontend utilisateur, statut `fulfillment_status` exposé dans les réponses de statut et admin.
- Correctif et fonctionnalité déployés en production : commit `11b2411`, migration `d8e9f0a1b2c3` appliquée, API/worker reconstruits et sains. La commande `90d59f79` a été livrée automatiquement par la réconciliation (email SMTP accepté, `order_fulfilled`, PDF watermarké et jeton émis). Reste à déployer les frontends sur Vercel pour activer le bouton de téléchargement unique.
- Expéditeur email renommé `Amoumoune LN <no-reply@tenora-digital.store>` (commit `3394bea`, redéployé) ; DNS `tenora-digital.store` authentifié pour Brevo (SPF `include:spf.brevo.com`, DKIM `brevo1`/`brevo2`, DMARC `p=none`) — les emails de commande arrivent désormais en boîte de réception.
- Frontend utilisateur : le bouton d'en-tête « Recevoir gratuitement » / « Trouver ma voie » est remplacé partout par « Retrouver mon lien » vers `/downloads/resend` (libellé identique sur la page de vente et les pages standard) ; emojis et symboles décoratifs remplacés par des icônes Lucide (`lucide-react@1.96.0`) ; sections sous la ligne de flottaison chargées en `React.lazy` (code-splitting Vite) sans perte visuelle.
- Suggestion de correction d'email dans les trois formulaires (checkout, « Retrouver mon lien », renvoi sur la page de commande) : fonction pure `suggestEmailCorrection` (distance de Damerau-Levenshtein, seuil strict, domaines courants FR/intl), composant `EmailInput` affichant « Tu voulais dire … ? » au blur, correction uniquement au clic, sans bloquer l'envoi ni révéler l'existence d'un compte.
- Étoile décorative de la carte prix (`PricingSection`) remplacée par le logo du site `public/favicon.svg` servi à la racine (`/favicon.svg`).

## Décisions récentes

- Architecture router vers service vers repository, strictement async et typée.
- Money Fusion par défaut pour les paiements hébergés, avec téléphone obligatoire non stocké, webhook à secret de chemin revérifié, TTL et réconciliation ; iPay Money conservé en option avec webhook signé et remboursements manuels.
- PDF tatoué et chiffré par acheteur, jetons de téléchargement hashés et révocables.
- Cache Redis versionné pour le catalogue et les réglages, sans N+1.
- Frontends séparés : public sur `5173`, admin sur `5174`.
- Le provider `fake` est réservé au développement et aux tests.
- Page de vente : tout le contenu marketing provisoire est centralisé dans `Frontend/Frontend-user/src/content/landing.ts` ; seuls le titre, le prix, la vidéo, la couverture, le compteur d'achats et les avis modérés viennent de l'API.
- La racine `/` affiche directement la page de vente lorsqu'un seul ebook est publié, sinon le catalogue existant reste affiché.
- Les CTA d'en-tête, de hero, de message fort et la barre collante mobile défilent vers `#prix` ; le bouton de la carte prix ouvre le formulaire nom/email puis redirige vers `payment_url` (ou vers le suivi de commande sans lien).
- Animations alignées sur `plusjamaisperdu.fr` : révélation progressive des sections, tracé animé de la courbe SVG au défilement, apparition séquentielle des 5 cartes, étoile finale et hauteur dynamique du carrousel (avec support vidéo/image).
- Étoile finale (`StarIllustration.tsx`) remplacée par une médaille obsidienne et or brossé à 10 facettes éclairées géométriquement (lunette dorée chanfreinée et graduations fines), en conservant exactement l'animation CSS existante (`.path-star` / `.route-wrap.in`, délai `4.6s`, `prefers-reduced-motion`).
- Développement local sans conflit : une autre application `SmartAgri` occupe les ports 5432/6379/8000, donc Prebook utilise PostgreSQL 55432, Redis 56379, le backend uvicorn 8001, le frontend utilisateur 5173 et le frontend admin 5174, les deux proxifiant `/api` et `/media` vers 8001.
- Déploiement Railway : le montage `/media` n'est plus créé qu'avec `STORAGE_BACKEND=local` ; en mode R2, l'application ne dépend plus de l'existence de `/app/storage/public`, ce qui corrige le crash au démarrage des workers et l'échec du healthcheck.
- Frontend admin prêt pour Vercel : `vercel.json` impose `npm ci`, `npm run build`, `dist` et le rewrite SPA, avec le logo `favicon.svg` identique au frontend utilisateur dans l'onglet, la barre latérale et la page de connexion.
- Coupons : `percent`/`fixed`, portée globale ou ebook, dates, activation et quota `max_uses` ; la suppression d'un coupon déjà utilisé le désactive pour préserver l'historique des commandes.
- Commandes gratuites : `amount=0` finalise immédiatement la commande en `PAID` sans appeler de provider ni bloquer sur `payments_enabled` ; un doublon gratuit pour le même email renvoie l'email de livraison sans exposer l'ancienne commande.

## Validation

- Backend : `pytest` (179 réussis, 1 ignoré), `ruff check`, `ruff format --check`, `mypy app`, `pip-audit` sans vulnérabilité connue.
- Migrations : `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head`, `alembic check` validés.
- Build Docker backend validé et `docker-compose.prod.yml` validé.
- Frontends : `npm run typecheck`, `npm run build`.
- Frontend admin : `npm run typecheck`, `npm run build` validés après l'ajout de `vercel.json` et du logo partagé.
- Frontend utilisateur : `npm run typecheck`, `npm run lint` (0 erreur, 0 avertissement), `npm run test` (4 fichiers, 11 tests réussis) et `npm run build` validés après la mise à jour de l’identité créateur, des témoignages et de l’offre gratuite.
- Identité créateur mise à jour : `Amoumoune LN` avec avatar optimisé (`public/placeholders/Amoumoune-ln-avatar.webp`, 256×256, 13,5 Ko, source originale `Amoumoune-ln.png` conservée), sans libellé d’abonnés ni badge de vérification.
- Carrousel de témoignages converti en cartes HTML natives (5 avis francophones réalistes sans mention « Aperçu provisoire ») ; les anciens SVG `testimonial-1.svg` à `testimonial-4.svg` ont été supprimés.
- Captures desktop (1280 px) et mobile (390 px) vérifiées avec Playwright et rangées dans `docs/screenshots/`.

## Page de vente : écarts restants

- La page est alignée sur `plusjamaisperdu.fr` (colonne 500 px sur desktop, titre 34 px, surlignages bleus `#0050c8`, parcours animé sur grille 30 px, cartes à ombre douce et étiquettes inclinées, carte prix sombre, compteur conditionnel, carrousel adaptatif, bloc message fort, FAQ et pied de page) et intègre la barre collante mobile de `docs/reference/landing-reference.html` entre le hero et `#prix`.
- Le contenu marketing reste provisoire dans `src/content/landing.ts` : valeurs FCFA, bonus, FAQ, textes et garantie ; l’identité créateur (`Amoumoune LN`) et son avatar sont renseignés.
- Le carrousel de témoignages affiche 5 cartes texte réalistes sans « Aperçu provisoire » et reste compatible avec des témoignages image/vidéo si fournis ultérieurement.
- Le prix affiché (`15 000 FCFA`) utilise une taille dédiée `.is-long` lorsque la chaîne dépasse 6 caractères afin d'éviter le débordement horizontal visible sur la maquette statique en 390 px.
- Un lien discret « Laisser un avis » sous le carrousel et la liste `.rv` n'apparaissent que si `show_reviews_count` ou des avis approuvés existent via l'API.
- `public/sitemap.xml` et `public/robots.txt` utilisent le domaine provisoire `https://example.com` à remplacer par le domaine de production.
- La vidéo HLS conserve la lecture native existante (sans hls.js) et les vidéos externes sont chargées via `iframe` avec `loading="lazy"`.

## Prochaine étape

Finaliser l'exploitation du VPS : installer `cron` en root, ajouter la ligne de sauvegarde quotidienne dans le crontab de `deploy` avec la phrase de passe de l'utilisateur, créer le compte super administrateur via la CLI, configurer `VITE_API_BASE_URL=https://api.tenora-digital.store` sur les projets Vercel `prebookuser` et admin puis redéployer les frontends. Tester ensuite Money Fusion avec le compte marchand réel (IP VPS autorisée, webhook public HTTPS, validation du montant minimum éventuel), puis terminer le smoke test de bout en bout et rejouer le scénario de charge commande avant de clore l'étape 10.

## Durcissement production

- Validation stricte de la configuration en production : secret fort, debug désactivé, CORS explicite, HTTPS, secrets iPay/SMTP/R2 requis, paiement fake interdit.
- Documentation OpenAPI désactivable via `DOCS_ENABLED` et automatiquement masquée en production.
- En-têtes de sécurité, limite de taille des requêtes, compression et CORS restreint.
- Sentry optionnel avec nettoyage des emails, jetons et références ; journaux JSON filtrés.
- `GET /api/v1/health` pour la liveness et `GET /api/v1/ready` pour la readiness.
- Timeouts et limites de pool pour PostgreSQL et Redis, `statement_timeout` asyncpg.
- URLs vidéo externes limitées à HTTPS public, sans identifiants ni adresses privées.
- Réinitialisation de mot de passe administrateur par super admin, via CLI de secours, avec audit.
- Rate limiting des demandes de téléchargement par IP en plus du renvoi d'email.
- Sauvegardes PostgreSQL chiffrées avec rotation et guide de restauration.
- Test de budget de requêtes sur le catalogue public et script de charge k6 (`Backend/loadtests/k6_public.js`).
- Charge locale validée sur catalogue et tracking : 776 requêtes, 0 erreur, p95 catalogue 191 ms et tracking 117 ms.
- Couverture backend mesurée à 78 % ; les tâches ARQ restent à couvrir par des tests dédiés.

## Références

- `CONTEXT.md` : contexte produit et architecture.
- `docs/DECISIONS.md` : décisions techniques détaillées.
- `docs/CHANGES-AGY.md` : audit des changements de l'agent.
- `docs/SMOKE-TEST.md` : résultats du smoke test.
- `docs/LOAD-TEST.md` : scénarios et résultats des tests de charge.

## Déploiement Vercel (Frontend-user)

- Ajout de `Frontend/Frontend-user/vercel.json` pour le fallback SPA sur `index.html` (React Router `BrowserRouter`).
- Variable d'environnement Vercel : `VITE_API_BASE_URL` (URL publique HTTPS du backend).

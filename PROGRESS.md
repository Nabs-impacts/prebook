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

- Backend complet : authentification, réglages, catalogue, avis, vidéos, commandes, iPay, réconciliation, tatouage, téléchargement, statistiques et administration.
- Deux frontends React/Vite opérationnels avec build Docker et proxy API.
- Docker Compose orchestre PostgreSQL, Redis, migrations, API, worker et frontends.
- Une passe de réorganisation est en cours : audit, hygiène Git, documentation, smoke test et contrôles finaux.
- Durcissement production appliqué : configuration validée au démarrage, en-têtes de sécurité, limitation de taille, Sentry avec scrubbing, journaux JSON masqués, sondes liveness/readiness séparées, timeouts base/Redis, durcissement des URLs vidéo externes, rate limiting des téléchargements et réinitialisation de mot de passe admin auditée.
- Déploiement production documenté : `docker-compose.prod.yml`, Caddy HTTPS, PostgreSQL/Redis non exposés, sauvegardes chiffrées et pipeline CI.
- Page de vente du Frontend utilisateur refondue : en-tête créateur collant, hero vidéo, parcours illustré, bonus, bloc prix, preuve sociale, message fort, FAQ et pages légales.

## Décisions récentes

- Architecture router vers service vers repository, strictement async et typée.
- iPay Money par lien hébergé avec webhook signé, transitions idempotentes et remboursements.
- PDF tatoué et chiffré par acheteur, jetons de téléchargement hashés et révocables.
- Cache Redis versionné pour le catalogue et les réglages, sans N+1.
- Frontends séparés : public sur `5173`, admin sur `5174`.
- Le provider `fake` est réservé au développement et aux tests.
- Page de vente : tout le contenu marketing provisoire est centralisé dans `Frontend/Frontend-user/src/content/landing.ts` ; seuls le titre, le prix, la vidéo, la couverture et le compteur d'achats viennent de l'API.
- La racine `/` affiche directement la page de vente lorsqu'un seul ebook est publié, sinon le catalogue existant reste affiché.
- Le bouton d'achat ouvre un formulaire nom/email puis redirige vers `payment_url` ; sans lien, retour au suivi de commande existant.
- Illustrations de la page de vente dessinées en SVG/CSS : étoile dorée, courbe de progression animée au défilement et badge de vérification.

## Validation

- Backend : `pytest` (151 réussis, 1 ignoré), `ruff check`, `ruff format --check`, `mypy app tests`, `pip-audit` sans vulnérabilité connue.
- Migrations : `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head`, `alembic check` validés.
- Build Docker backend validé et `docker-compose.prod.yml` validé.
- Frontends : `npm run typecheck`, `npm run build`.
- Frontend utilisateur : `npm run typecheck`, `npm run lint` (0 erreur, 1 avertissement préexistant sur les dépendances d'effet de `OrderStatusPage`), `npm run test` (9 tests) et `npm run build` validés.
- Captures desktop et mobile de la page de vente générées dans `docs/screenshots/`.
- Smoke test de bout en bout à exécuter avant la clôture de l'étape 10.

## Page de vente : écarts restants

- Les captures de référence n'étaient pas présentes dans le dépôt ni dans la conversation : la comparaison pixel à pixel n'a pas pu être faite. Le rendu a été construit à partir de la spécification écrite et contrôlé avec les captures locales desktop/mobile.
- Tout le contenu marketing reste provisoire dans `src/content/landing.ts` : nom et avatar du créateur, nombre d'abonnés, valeurs, bonus, FAQ, textes, garantie et chemins des témoignages.
- Les visuels de témoignages sont des SVG neutres marqués « Aperçu provisoire » ; ils doivent être remplacés par les captures fournies par l'admin.
- Le logo du bloc prix est un monogramme provisoire (`product.brandMark`), à remplacer par le logo final.
- `public/sitemap.xml` et `public/robots.txt` utilisent le domaine provisoire `https://example.com` à remplacer par le domaine de production.
- Les valeurs du parcours et des bonus sont libellées en euros provisoires alors que le prix affiché vient de l'API en XOF.
- La vidéo HLS conserve la lecture native existante, sans ajout de hls.js ; les vidéos externes sont chargées au clic.
- Les cartes du parcours sont décalées horizontalement et verticalement de façon approximative par rapport à la référence visuelle.

## Prochaine étape

Terminer le smoke test de bout en bout, rejouer le scénario de charge commande avec iPay joignable ou le provider fake, puis clore l'étape 10.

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

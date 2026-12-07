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
- Page de vente du Frontend utilisateur et pages secondaires (catalogue multi-ebooks, suivi de commande, renvoi, téléchargement, mentions légales, CGV, maintenance) refondues sur le design `plusjamaisperdu.fr` et la maquette `docs/reference/landing-reference.html`.

## Décisions récentes

- Architecture router vers service vers repository, strictement async et typée.
- iPay Money par lien hébergé avec webhook signé, transitions idempotentes et remboursements.
- PDF tatoué et chiffré par acheteur, jetons de téléchargement hashés et révocables.
- Cache Redis versionné pour le catalogue et les réglages, sans N+1.
- Frontends séparés : public sur `5173`, admin sur `5174`.
- Le provider `fake` est réservé au développement et aux tests.
- Page de vente : tout le contenu marketing provisoire est centralisé dans `Frontend/Frontend-user/src/content/landing.ts` ; seuls le titre, le prix, la vidéo, la couverture, le compteur d'achats et les avis modérés viennent de l'API.
- La racine `/` affiche directement la page de vente lorsqu'un seul ebook est publié, sinon le catalogue existant reste affiché.
- Les CTA d'en-tête, de hero, de message fort et la barre collante mobile défilent vers `#prix` ; le bouton de la carte prix ouvre le formulaire nom/email puis redirige vers `payment_url` (ou vers le suivi de commande sans lien).
- Animations alignées sur `plusjamaisperdu.fr` : révélation progressive des sections, tracé animé de la courbe SVG au défilement, apparition séquentielle des 5 cartes, étoile finale et hauteur dynamique du carrousel (avec support vidéo/image).
- Développement local sans conflit : une autre application `SmartAgri` occupe les ports 5432/6379/8000, donc Prebook utilise PostgreSQL 55432, Redis 56379, le backend uvicorn 8001 et le frontend utilisateur 5173 pointé sur 8001.

## Validation

- Backend : `pytest` (151 réussis, 1 ignoré), `ruff check`, `ruff format --check`, `mypy app tests`, `pip-audit` sans vulnérabilité connue.
- Migrations : `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head`, `alembic check` validés.
- Build Docker backend validé et `docker-compose.prod.yml` validé.
- Frontends : `npm run typecheck`, `npm run build`.
- Frontend utilisateur : `npm run typecheck`, `npm run lint` (0 erreur, 0 avertissement), `npm run test` (4 fichiers, 9 tests réussis) et `npm run build` validés après la refonte complète.
- Captures desktop (1280 px) et mobile (390 px) vérifiées avec Playwright et rangées dans `docs/screenshots/`.

## Page de vente : écarts restants

- La page est alignée sur `plusjamaisperdu.fr` (colonne 500 px sur desktop, titre 34 px, surlignages bleus `#0050c8`, parcours animé sur grille 30 px, cartes à ombre douce et étiquettes inclinées, carte prix sombre, compteur conditionnel, carrousel adaptatif, bloc message fort, FAQ et pied de page) et intègre la barre collante mobile de `docs/reference/landing-reference.html` entre le hero et `#prix`.
- Le contenu marketing reste provisoire dans `src/content/landing.ts` : nom et avatar du créateur, nombre d'abonnés, valeurs FCFA, bonus, FAQ, textes, garantie et chemins des témoignages.
- Les visuels de témoignages sont des SVG neutres marqués « Aperçu provisoire » ; ils doivent être remplacés par les captures ou vidéos fournies par l'admin.
- Le prix affiché (`15 000 FCFA`) utilise une taille dédiée `.is-long` lorsque la chaîne dépasse 6 caractères afin d'éviter le débordement horizontal visible sur la maquette statique en 390 px.
- Un lien discret « Laisser un avis » sous le carrousel et la liste `.rv` n'apparaissent que si `show_reviews_count` ou des avis approuvés existent via l'API.
- `public/sitemap.xml` et `public/robots.txt` utilisent le domaine provisoire `https://example.com` à remplacer par le domaine de production.
- La vidéo HLS conserve la lecture native existante (sans hls.js) et les vidéos externes sont chargées via `iframe` avec `loading="lazy"`.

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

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

## Décisions récentes

- Architecture router vers service vers repository, strictement async et typée.
- iPay Money par lien hébergé avec webhook signé, transitions idempotentes et remboursements.
- PDF tatoué et chiffré par acheteur, jetons de téléchargement hashés et révocables.
- Cache Redis versionné pour le catalogue et les réglages, sans N+1.
- Frontends séparés : public sur `5173`, admin sur `5174`.
- Le provider `fake` est réservé au développement et aux tests.

## Validation

- Backend : `pytest` (151 réussis, 1 ignoré), `ruff check`, `ruff format --check`, `mypy app tests`, `pip-audit` sans vulnérabilité connue.
- Migrations : `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head`, `alembic check` validés.
- Build Docker backend validé et `docker-compose.prod.yml` validé.
- Frontends : `npm run typecheck`, `npm run build`.
- Smoke test de bout en bout à exécuter avant la clôture de l'étape 10.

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

# Prebook

Plateforme de vente d'ebooks avec livraison de PDF tatoués, API FastAPI et deux frontends React.

## Architecture

```text
prebook/
  Backend/
    app/
      api/v1/endpoints/
      core/
      db/
      models/
      repositories/
      schemas/
      services/
      tasks/
    alembic/
    tests/
  Frontend/
    Frontend-user/
    Frontend-admin/
  docs/
  docker-compose.yml
```

- `Backend/` : API FastAPI, worker ARQ, migrations Alembic, tests.
- `Frontend/Frontend-user/` : site public React/Vite, port `5173`.
- `Frontend/Frontend-admin/` : back-office React/Vite, port `5174`.
- `docs/` : documentation Money Fusion et iPay, décisions techniques, audit et smoke test.

Le flux applicatif est router vers service vers repository. Les routers valident et sérialisent, les services portent la logique métier, les repositories accèdent à la base.

## Stack

- Python 3.12, FastAPI, Pydantic v2 et pydantic-settings
- SQLAlchemy 2.0 async, Alembic, PostgreSQL 16
- Redis, ARQ
- ReportLab, pypdf, pikepdf pour le tatouage et le chiffrement des PDF
- Money Fusion pour les paiements hébergés (iPay Money conservé en option)
- Cloudflare R2 / Stream pour le stockage et la vidéo
- React 19, TypeScript, Vite 6, React Router 7
- Docker Compose, uv, ruff, mypy, pytest, pre-commit

## Prérequis

- Python 3.12 et uv
- Node.js 20 et npm
- Docker et Docker Compose

## Installation

```bash
cp .env.example .env
cd Backend
uv sync --python 3.12
```

Renseigner au minimum `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `MONEYFUSION_API_URL` et `MONEYFUSION_WEBHOOK_PATH_SECRET` dans `.env`. Les identifiants Money Fusion et iPay réels ne doivent jamais être commités.

## Lancement complet avec Docker

```bash
docker compose up --build -d
```

Services démarrés :

- `postgres` et `redis`
- `migrate` : applique les migrations puis s'arrête
- `api` : `http://localhost:8000`
- `worker` : tâches ARQ
- `frontend-user` : `http://localhost:5173`
- `frontend-admin` : `http://localhost:5174`

Documentation OpenAPI : `http://localhost:8000/docs`.

## Lancement en local

Démarrer les dépendances :

```bash
docker compose up -d postgres redis
```

Appliquer les migrations :

```bash
cd Backend
uv run alembic upgrade head
```

Lancer l'API :

```bash
cd Backend
uv run uvicorn app.main:app --reload --port 8000
```

Lancer le worker :

```bash
cd Backend
uv run arq app.tasks.worker.WorkerSettings
```

Lancer les frontends :

```bash
cd Frontend/Frontend-user
npm ci
npm run dev
```

```bash
cd Frontend/Frontend-admin
npm ci
npm run dev
```

Vite proxifie `/api` et `/media` vers `http://localhost:8000`. `VITE_API_BASE_URL` permet de cibler une autre API.

## Premier super administrateur

```bash
cd Backend
SUPER_ADMIN_EMAIL=admin@example.com SUPER_ADMIN_PASSWORD='MotDePasseSolide123!' \
  uv run python -m app.cli create-super-admin
```

Les options `--email` et `--password` sont aussi acceptées. Aucun identifiant n'est stocké dans le code.

## Migrations

```bash
cd Backend
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
uv run alembic downgrade -1
```

## Tests et qualité

Backend :

```bash
cd Backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app tests
```

Frontends :

```bash
cd Frontend/Frontend-user
npm run typecheck
npm run build
```

```bash
cd Frontend/Frontend-admin
npm run typecheck
npm run build
```

Pre-commit :

```bash
pre-commit install
pre-commit run --all-files
```

## Production

Le déploiement VPS est documenté dans `docs/DEPLOY.md` :

```bash
cp .env.example .env.prod
docker compose -f docker-compose.prod.yml up --build -d
```

Caddy termine TLS, PostgreSQL et Redis ne publient aucun port hôte, et les migrations sont
exécutées via le service API. Les sauvegardes chiffrées utilisent `scripts/backup_postgres.sh`.
La CI GitHub Actions exécute lint, types, tests, audit de dépendances, migrations et build Docker.

## Santé et observabilité

- `GET /api/v1/health` : liveness.
- `GET /api/v1/ready` : readiness avec vérification de PostgreSQL et Redis, `503` si une dépendance est indisponible.
- Logs JSON avec request-id.
- Sentry activable par configuration.

## Paiements et livraison

- Les commandes sont créées sans compte via `POST /api/v1/orders` avec `Idempotency-Key`.
- Le lien de paiement hébergé Money Fusion est renvoyé dans `payment_url` ; iPay reste sélectionnable via `PAYMENT_PROVIDER`.
- Le webhook Money Fusion `POST /api/v1/webhooks/payments/moneyfusion/{secret}` répond `200` après vérification du secret de chemin et revérifie le statut en tâche de fond. Le webhook iPay `POST /api/v1/webhooks/payments/ipay_money` conserve `Secret-Hash` et répond `204`.
- Une commande payée déclenche le tatouage du PDF par acheteur, puis l'envoi d'un lien de téléchargement signé.
- Le fournisseur `fake` sert au développement et aux tests ; il est interdit en production.
- Les remboursements révoquent les jetons de téléchargement.

## Configuration

Toutes les variables sont documentées dans `.env.example`. Les principales familles :

- application, secrets, CORS et logs ;
- PostgreSQL, Redis et limites de taux ;
- authentification et super administrateur ;
- stockage local, R2 et Cloudflare Stream ;
- commandes, paiements Money Fusion/iPay et réconciliation ;
- téléchargements, tatouage et email SMTP ;
- statistiques et rétention ;
- frontends (`VITE_API_BASE_URL`).

## Documentation

- `CONTEXT.md` : contexte produit et règles.
- `PROGRESS.md` : état d'avancement.
- `docs/DECISIONS.md` : décisions techniques détaillées.
- `docs/DEPLOY.md` : déploiement, sauvegarde et restauration en production.
- `docs/LOAD-TEST.md` : scénarios et résultats des tests de charge.
- `docs/CHANGES-AGY.md` : audit des changements de l'agent.
- `docs/SMOKE-TEST.md` : smoke test complet.
- `docs/MONEYFUSION.md` : intégration Money Fusion.
- `docs/ipay-money-api.md` : référence iPay Money.

# Déploiement Prebook

## Prérequis VPS

- Ubuntu 24.04 ou Debian 12, 2 vCPU et 4 Go de RAM minimum.
- Docker Engine et le plugin Docker Compose.
- Un nom de domaine pointant vers l'IP du VPS (enregistrements A et AAAA).
- Ports 80 et 443 ouverts. PostgreSQL et Redis ne sont jamais publiés sur Internet.

## Variables d'environnement

Créer `.env.prod` à la racine du dépôt. Ne jamais committer ce fichier.

| Variable | Obligatoire | Description |
| --- | --- | --- |
| `DOMAIN` | oui | Domaine public, sans schéma |
| `POSTGRES_USER` | oui | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD` | oui | Mot de passe PostgreSQL fort |
| `POSTGRES_DB` | oui | Nom de la base |
| `SECRET_KEY` | oui | Clé aléatoire de 32 caractères minimum, non réutilisée |
| `CORS_ORIGINS` | oui | Origines HTTPS explicites séparées par des virgules |
| `FRONTEND_BASE_URL` | oui | URL HTTPS du frontend |
| `PAYMENT_PROVIDER` | oui | `moneyfusion` par défaut ou `ipay_money` |
| `MONEYFUSION_API_URL` | si Money Fusion | URL secrète HTTPS de création Money Fusion |
| `MONEYFUSION_WEBHOOK_PATH_SECRET` | si Money Fusion | Secret de chemin du webhook Money Fusion |
| `API_PUBLIC_BASE_URL` | si Money Fusion | URL HTTPS publique de l'API pour le webhook |
| `IPAY_SECRET_KEY` | si iPay | Clé iPay Money |
| `IPAY_WEBHOOK_SECRET` | si iPay | Secret statique `Secret-Hash` |
| `IPAY_ENVIRONMENT` | si iPay | `live` en production |
| `SMTP_HOST` | oui | Serveur SMTP |
| `SMTP_USERNAME` | oui | Identifiant SMTP |
| `SMTP_PASSWORD` | oui | Mot de passe SMTP |
| `SMTP_FROM` | oui | Expéditeur des emails |
| `STORAGE_BACKEND` | oui | `r2` en production |
| `R2_ACCOUNT_ID` | si R2 | Compte Cloudflare R2 |
| `R2_ACCESS_KEY_ID` | si R2 | Clé d'accès R2 |
| `R2_SECRET_ACCESS_KEY` | si R2 | Clé secrète R2 |
| `R2_BUCKET` | si R2 | Bucket privé |
| `R2_PUBLIC_BASE_URL` | si R2 | Base publique des couvertures |
| `CLOUDFLARE_ACCOUNT_ID` | si Stream | Compte Cloudflare |
| `CLOUDFLARE_STREAM_API_TOKEN` | si Stream | Jeton API Stream |
| `CLOUDFLARE_STREAM_WEBHOOK_SECRET` | si Stream | Secret du webhook |
| `SENTRY_DSN` | non | Active Sentry si renseigné |
| `LOG_LEVEL` | non | `INFO` par défaut |
| `WEB_CONCURRENCY` | non | Nombre de workers uvicorn, 4 par défaut |

L'application refuse de démarrer en production si `SECRET_KEY` est faible ou par défaut, si
`DEBUG` est actif, si `CORS_ORIGINS` contient `*`, si les paiements factices sont actifs, ou si
un secret Money Fusion, iPay, SMTP ou R2 requis manque. La documentation OpenAPI est désactivée en production.

## Premier déploiement

```bash
git clone <repo> /opt/prebook
cd /opt/prebook
cp .env.example .env.prod
$EDITOR .env.prod
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d postgres redis
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
docker compose -f docker-compose.prod.yml run --rm api \
  python -m app.cli create-super-admin --email admin@example.com --password 'MotDePasseSolide!'
docker compose -f docker-compose.prod.yml up -d
```

Caddy obtient et renouvelle automatiquement les certificats TLS. Vérifier :

```bash
curl -fsS https://$DOMAIN/api/v1/health
curl -fsS https://$DOMAIN/api/v1/ready
docker compose -f docker-compose.prod.yml ps
```

## Mise à jour

```bash
cd /opt/prebook
git fetch --all
git checkout <tag-ou-commit>
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
docker compose -f docker-compose.prod.yml up -d
docker image prune -f
```

## Rollback

```bash
cd /opt/prebook
git checkout <tag-ou-commit-précédent>
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml run --rm api alembic downgrade -1
docker compose -f docker-compose.prod.yml up -d
```

Conserver la sauvegarde prise avant déploiement. Si la migration est irréversible, restaurer la
base avec la procédure ci-dessous avant de redémarrer l'ancienne image.

## Sauvegarde PostgreSQL

Le script `scripts/backup_postgres.sh` chiffre un `pg_dump` au format custom avec GPG AES-256,
calcule une empreinte SHA-256 et applique une rotation par ancienneté.

```bash
sudo apt-get install -y gnupg
sudo install -m 700 scripts/backup_postgres.sh /usr/local/bin/prebook-backup
sudo crontab -e
```

Ajouter une tâche quotidienne à 02:30 :

```cron
30 2 * * * cd /opt/prebook && BACKUP_PASSPHRASE='...' BACKUP_DIR=/var/backups/prebook /usr/local/bin/prebook-backup >> /var/log/prebook-backup.log 2>&1
```

Conserver la phrase de passe hors du VPS. Tester régulièrement une restauration.

## Restauration PostgreSQL

```bash
cd /opt/prebook
docker compose -f docker-compose.prod.yml stop api worker
docker compose -f docker-compose.prod.yml exec -T postgres \
  dropdb -U prebook --if-exists prebook
docker compose -f docker-compose.prod.yml exec -T postgres \
  createdb -U prebook -O prebook prebook
gpg --batch --decrypt --passphrase-fd 3 /var/backups/prebook/prebook-<timestamp>.dump.gz.gpg 3<<<"$BACKUP_PASSPHRASE" \
  | gunzip \
  | docker compose -f docker-compose.prod.yml exec -T postgres \
      pg_restore -U prebook -d prebook --clean --if-exists --no-owner
docker compose -f docker-compose.prod.yml start api worker
```

Vérifier `alembic current`, `/api/v1/ready` puis un parcours de commande complet.

## Récupération des comptes

Un `super_admin` réinitialise le mot de passe d'un autre administrateur depuis
`POST /api/v1/admin/admins/{id}/reset-password`. La révocation des sessions est immédiate.

Si le `super_admin` perd son accès, exécuter la commande CLI depuis le VPS :

```bash
docker compose -f docker-compose.prod.yml run --rm api \
  python -m app.cli reset-password --email admin@example.com --password 'NouveauMotDePasse!'
```

Cette commande exige un accès shell au VPS, met à jour le hash Argon2, journalise l'action dans
`admin_audit_logs` et révoque les refresh tokens existants.

## Supervision

- `/api/v1/health` : liveness, ne dépend d'aucun service externe.
- `/api/v1/ready` : readiness, vérifie PostgreSQL et Redis, renvoie `503` si une dépendance échoue.
- Les logs sont en JSON avec `request_id`, `level` et les champs métier masqués.
- `SENTRY_DSN` active Sentry avec masquage des emails, jetons, secrets et références.

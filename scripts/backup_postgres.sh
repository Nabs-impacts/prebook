#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/var/backups/prebook}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
POSTGRES_USER="${POSTGRES_USER:-prebook}"
POSTGRES_DB="${POSTGRES_DB:-prebook}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"

if [[ -z "${BACKUP_PASSPHRASE:-}" ]]; then
  echo "BACKUP_PASSPHRASE est requis" >&2
  exit 1
fi

umask 077
mkdir -p "$BACKUP_DIR"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
archive="$BACKUP_DIR/prebook-$timestamp.dump.gz.gpg"
checksum="$archive.sha256"

docker compose -f "$COMPOSE_FILE" exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-privileges \
  | gzip -9 \
  | gpg --batch --yes --symmetric --cipher-algo AES256 \
      --passphrase-fd 3 --output "$archive" 3<<<"$BACKUP_PASSPHRASE"

sha256sum "$archive" > "$checksum"

find "$BACKUP_DIR" -type f -name 'prebook-*.dump.gz.gpg*' -mtime "+$RETENTION_DAYS" -delete

echo "Sauvegarde créée : $archive"

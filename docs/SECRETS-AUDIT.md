# Rapport de recherche de secrets

Date : 2026-12-03
Dépôt : `prebook`

## Méthode

- Scan de l'historique Git et de l'arbre de travail avec des motifs grep de clés, jetons, mots de passe et clés privées.
- Vérification des fichiers suivis, des derniers commits et des fichiers non suivis.
- Vérification de `.gitignore` et du statut de `.env`.
- `gitleaks`, `trufflehog` et `rg` ne sont pas installés dans l'environnement ; un scan grep équivalent a été utilisé.

## Résultat

Aucun secret réel n'a été trouvé dans l'historique Git ni dans les fichiers suivis.

Les occurrences détectées sont :

- des noms de champs de configuration ;
- des valeurs placeholder dans `.env.example` ;
- des valeurs factices dans les tests ;
- le mot de passe de développement `prebook` pour PostgreSQL dans `docker-compose.yml` ;
- des clés de test pour les webhooks et le provider fake.

## Fichier `.env`

- `.env` est ignoré par Git et n'est pas suivi.
- Il contient une clé iPay non placeholder, une clé SECRET_KEY ressemblant à un placeholder, un webhook iPay vide et un secret fake ressemblant à un placeholder.
- Aucune valeur n'est reproduite dans ce rapport.

## Recommandations

- Régénérer la clé iPay si ce fichier a été partagé ou copié.
- Renseigner un `SECRET_KEY` aléatoire d'au moins 32 caractères hors développement.
- Renseigner un `IPAY_WEBHOOK_SECRET` réel avant toute mise en production.
- Laisser `PAYMENT_FAKE_ENABLED=false` en production.
- Installer `gitleaks` ou `trufflehog` dans la CI.
- Ajouter un contrôle pre-commit de détection de secrets.
- Ne jamais commiter `.env`, les clés R2, Cloudflare, iPay ou SMTP.

## Verdict

Aucune fuite de secret réel détectée dans le dépôt suivi. Le risque restant concerne les secrets locaux présents dans `.env` et l'absence d'outil dédié dans la chaîne CI.

# Audit des changements de l'agent

Date : 2026-12-03
Référence : `9127837` (dernier commit avant les changements de l'agent)
Commits suivants :

- `42d0ba6 Frontend`
- `5f790ba Frontend`

## 1. Périmètre

### 1.1 Fichiers suivis modifiés

Backend :

- `.gitignore`
- `Backend/app/api/v1/endpoints/health.py`
- `Backend/app/core/config.py`
- `Backend/app/core/deps.py`
- `Backend/app/core/middleware.py`
- `Backend/app/core/observability.py` (nouveau)
- `Backend/app/db/session.py`
- `Backend/app/main.py`
- `Backend/app/schemas/admin.py`
- `Backend/app/schemas/health.py`
- `Backend/app/services/health.py`
- `Backend/app/services/video_provider.py`

Frontend :

- 47 fichiers ajoutés sous `Frontend/Frontend-user` et `Frontend/Frontend-admin`.

### 1.2 Modifications non commitées

- `.env.example`
- `Backend/app/core/config.py`
- `Backend/app/core/middleware.py`
- `Backend/app/core/observability.py`
- `Backend/pyproject.toml`
- `Backend/uv.lock`
- `PROGRESS.md`
- `docker-compose.yml`

### 1.3 Fichiers non suivis

- `Frontend/Frontend-user/{.dockerignore,Dockerfile,nginx.conf}`
- `Frontend/Frontend-admin/{.dockerignore,Dockerfile,nginx.conf}`

## 2. Changements backend

### 2.1 Santé et observabilité

- `GET /api/v1/health` devient une sonde de liveness.
- `GET /api/v1/ready` devient une sonde de readiness vérifiant les dépendances et répondant `503` en cas d'échec.
- Ajout de métriques/observabilité via `app/core/observability.py`.
- Middleware enrichi : identifiant de requête, limitation de taille, gestion d'erreurs et arrêt propre.
- `db/session.py` ajuste la configuration du moteur et des sessions.
- `main.py` branche les middlewares, l'observabilité et les nouvelles routes.
- Configuration ajoutée pour les connexions base de données, Redis, Sentry et la limitation de requêtes.

### 2.2 Vidéo

- `services/video_provider.py` évolue pour gérer l'upload direct et le fournisseur vidéo externe.
- Les schémas admin exposent les informations vidéo nécessaires.

### 2.3 Dépendances

- `httpx` passe des dépendances de développement aux dépendances d'exécution.
- Ajout de `sentry-sdk`.
- `uv.lock` est mis à jour en conséquence.

## 3. Changements frontend

Deux applications React/Vite indépendantes sont ajoutées.

### 3.1 Commun

- React 19, React DOM 19, React Router DOM 7.
- Vite 6, TypeScript 5.7, plugin React 4.
- Scripts `dev`, `build`, `preview`, `typecheck`.
- Client API typé, gestion des erreurs, URL d'assets.
- Docker multi-étapes `node:20-alpine` puis `nginx:1.27-alpine`.
- Nginx sert la SPA, proxifie `/api` et `/media`, accepte les uploads jusqu'à 60 Mo et active gzip.
- Variables d'environnement `VITE_API_BASE_URL`.

### 3.2 Frontend utilisateur

Port de développement : `5173`.

Routes :

- `/` : catalogue.
- `/ebooks/:slug` : fiche ebook, avis, achat.
- `/orders/:publicId` : statut de commande.
- `/downloads/resend` : renvoi du lien.
- `/downloads/:token` : téléchargement.

Fonctions : catalogue paginé, détail, avis, création de commande avec clé d'idempotence, suivi, renvoi, téléchargement, suivi de pages et gestion du mode maintenance.

### 3.3 Frontend admin

Port de développement : `5174`.

Routes :

- `/` : statistiques.
- `/ebooks` : gestion des ebooks, PDF, couvertures et vidéos.
- `/orders` : commandes, remboursements, revérification, jetons de téléchargement, traçage de filigrane.
- `/reviews` : modération.
- `/settings` : paramètres du site.
- `/admins` : gestion des administrateurs.

Authentification : access token et refresh token dans `localStorage`, rafraîchissement automatique sur `401`, déconnexion sur échec.
Fonctions : statistiques et export CSV, CRUD ebooks, upload PDF/couverture, gestion vidéo, modération, remboursement, régénération/révocation de liens, traçage de filigrane, paramètres, CRUD administrateurs.

## 4. Docker et environnement

- `docker-compose.yml` ajoute les services `migrate`, `worker`, `frontend-user` et `frontend-admin`.
- L'API attend la fin des migrations avant de démarrer.
- L'API expose un healthcheck.
- Les deux frontends sont exposés respectivement sur `5173` et `5174`.
- `CORS_ORIGINS` inclut désormais `http://localhost:5174`.
- `.env.example` est mis à jour en conséquence.
- `backend` est corrigé en `Backend` dans le contexte de build.

## 5. Conformité aux règles

### 5.1 Commentaires

- Aucun commentaire trouvé dans les fichiers TypeScript, TSX et CSS ajoutés, hors faux positif `accept="video/*"`.
- Aucun commentaire `#` trouvé dans `Backend/app` ni `Backend/tests`.
- Aucun commentaire trouvé dans les fichiers Docker, YAML ou nginx examinés.
- Les docstrings n'ont pas fait l'objet d'un scan exhaustif.

### 5.2 Logique métier dans les routeurs

- Le routeur `health.py` délègue au service `health.py`.
- Aucune violation détectée dans les routeurs modifiés.
- Les autres routeurs n'ont pas été modifiés par l'agent.

### 5.3 Secrets

- Aucun secret réel trouvé dans l'historique Git ni dans les fichiers suivis.
- Les valeurs présentes sont des noms de champs, des placeholders ou des valeurs de test.
- `.env` est ignoré et non suivi ; il contient une clé non placeholder pour iPay et une clé SECRET_KEY ressemblant à un placeholder.
- `docker-compose.yml` contient le mot de passe de développement `prebook`, attendu en local.
- Les tests contiennent des identifiants factices.
- `gitleaks`, `trufflehog` et `rg` ne sont pas installés ; un scan grep équivalent a été utilisé.

### 5.4 Hygiène Git

- `prompt-08-tatouage-telechargement(1).md` est suivi alors qu'il ne devrait pas l'être.
- Les fichiers Docker des frontends ne sont pas encore suivis.
- Les modifications backend et `docker-compose.yml` ne sont pas encore commitées.

## 6. Points d'attention

- `Backend/app/core/deps.py` fixe `provider_code="ipay_money"`.
- `Backend/app/tasks/orders.py` fixe également `ipay_money`.
- Le fournisseur `fake` n'est branché que dans les tests.
- `FakePaymentProvider` garde son état en mémoire et ne dispose d'aucun endpoint de simulation en exécution.
- Le flux de paiement fake de bout en bout risque donc d'être bloqué pendant le smoke test.
- `FakeEmailSender` ne permet pas de récupérer le lien de téléchargement depuis un autre processus ; la vérification de l'email devra être adaptée ou documentée.
- `README.md` et `CONTEXT.md` sont obsolètes et utilisent encore `backend/`.
- `PROGRESS.md` contient des détails qui devraient être déplacés vers `docs/DECISIONS.md`.

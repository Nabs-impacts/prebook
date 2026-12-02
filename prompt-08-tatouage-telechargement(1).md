Lis AGENTS.md, CONTEXT.md et PROGRESS.md, puis respecte les règles (aucun commentaire dans le code).

Implémente le DRM social (tatouage numérique dynamique), le téléchargement sécurisé et la tâche fulfill_order.

## 1. Tatouage PDF (service WatermarkService)

- Bibliothèques : pikepdf, pypdf, reportlab (éviter PyMuPDF à cause de sa licence AGPL).
- Chaque achat produit une copie unique du PDF avec un watermark_id aléatoire de 128 bits (déjà prévu dans WatermarkedFile).
- Couches de tatouage :
  a. Visible : pied de page discret sur chaque page ("Licence personnelle : {nom} - {email masqué partiellement} - commande {référence courte}") et filigrane diagonal très léger.
  b. Invisible : le watermark_id est écrit dans les métadonnées (Info et XMP) ET dans une couche de texte invisible (rendu de texte invisible) répétée sur chaque page, pour survivre à une suppression des métadonnées.
- Restrictions du PDF (via pikepdf, mot de passe propriétaire aléatoire non stocké) : interdire la modification et l'extraction ; l'ouverture reste libre pour l'acheteur. Documenter dans CONTEXT.md que c'est une dissuasion, pas une protection absolue.
- Le travail CPU s'exécute hors de la boucle d'événements (thread ou process pool). Limiter la mémoire : traitement page par page, taille max du PDF source configurable.

## 2. fulfill_order (tâche ARQ, idempotente)

- Ne s'exécute que pour une commande au statut paid. Elle ne doit jamais s'exécuter pour une commande en revue manuelle (montant insuffisant) ni refunded.
- Si la commande n'a pas déjà un WatermarkedFile : télécharge le PDF source depuis le StorageBackend, génère la copie tatouée, la stocke en privé (clé dédiée), crée le WatermarkedFile.
- Crée un DownloadToken : token aléatoire de 32 octets URL-safe, seul le hash est stocké, expiration configurable (7 jours par défaut), max_downloads configurable (5 par défaut).
- Envoie l'email de livraison avec le lien de téléchargement.
- Retries avec backoff exponentiel. Ajoute le champ Order.fulfillment_status (pending / done / failed) ; en cas d'échec définitif, passe-le à failed et enregistre l'échec dans admin_audit_logs. Migration Alembic.
- Rejouer la tâche ne doit jamais créer de doublon ni envoyer deux emails.

## 3. Email

- Interface EmailSender avec SMTPEmailSender (aiosmtplib, configuration par variables d'environnement) et FakeEmailSender pour les tests.
- Templates texte + HTML simples en français, avec le lien de téléchargement et le nom de l'ebook.
- Aucun secret ni lien complet dans les logs.

## 4. Téléchargement

- GET /api/v1/downloads/{token} : vérifie le hash, l'expiration, la révocation et le quota de façon atomique (UPDATE conditionnel pour éviter les courses entre requêtes simultanées). Redirige (302) vers une URL présignée courte durée pour R2, ou streame le fichier pour le backend local. Headers : Content-Disposition attachment, Cache-Control no-store.
- Table DownloadEvent (token_id, order_id, ip_hash, user_agent, created_at) alimentée à chaque téléchargement. Migration Alembic.
- POST /api/v1/downloads/resend : (order public_id + email), rate-limité par IP et par commande ; si l'email correspond, révoque les anciens tokens et en émet un nouveau par email ; la réponse est toujours générique (ne révèle pas si la commande ou l'email existe).
- Un remboursement (refunded) révoque tous les tokens de la commande. Cette révocation a peut-être déjà été implémentée à l'étape 7b : vérifie dans le code et réutilise ce qui existe au lieu de la dupliquer.

## 5. Admin (require_admin)

- GET /api/v1/admin/orders/{id}/downloads : historique des téléchargements et tokens.
- POST /api/v1/admin/orders/{id}/regenerate : régénère le fichier tatoué et un nouveau token.
- POST /api/v1/admin/orders/{id}/revoke : révoque les tokens.
- POST /api/v1/admin/watermarks/trace : upload d'un PDF suspect (taille limitée), extraction du watermark_id (métadonnées, puis couche invisible) et retour de la commande correspondante (acheteur, date). Audité dans admin_audit_logs.

## 6. Tests pytest

PDF de test généré avec reportlab, EmailSender fake, storage mocké :
- tatouage visible et invisible extractibles ;
- deux achats donnent deux fichiers différents ;
- trace d'un PDF dont les métadonnées ont été supprimées ;
- fulfill_order idempotent, et jamais exécuté pour une commande en revue manuelle ou refunded ;
- token expiré, token au quota max ;
- requêtes simultanées sur le dernier téléchargement ;
- révocation après remboursement ;
- resend avec réponse générique ;
- droits admin ;
- fichier source jamais exposé.

## Fin de tâche

Lance tous les tests, ruff, mypy, mets à jour PROGRESS.md (étape 8 terminée + décisions prises), puis commit.

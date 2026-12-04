# Contexte du projet Prebook

## Produit

Plateforme e-commerce d'ebooks pour un créateur de contenu. L'API FastAPI est consommée par deux applications React : un site public et un back-office. Le site doit être rapide, optimisé pour le référencement et la conversion.

## Stack

- Python 3.12
- FastAPI
- SQLAlchemy 2.0 en mode async
- Alembic
- PostgreSQL
- Redis
- ARQ
- Pydantic v2 et pydantic-settings
- ReportLab, pypdf, pikepdf
- iPay Money, Cloudflare R2 et Cloudflare Stream
- React 19, TypeScript, Vite 6, React Router 7
- Docker et Docker Compose
- pytest, pytest-asyncio, ruff, mypy, pre-commit

## Règles absolues

- Aucun commentaire dans le code, aucune docstring.
- Tout le code est async et typé strictement.
- Aucune logique métier dans les routers : routers vers services, services vers repositories.
- Optimisation des requêtes : pas de N+1, index adaptés, pagination systématique, cache Redis pour les données lues souvent.

## Architecture

```text
prebook/
  Backend/
    app/
      main.py
      api/v1/
        router.py
        endpoints/
      core/
        config.py
        security.py
        deps.py
        logging.py
        errors.py
        middleware.py
        observability.py
      db/
        session.py
        base.py
      models/
      schemas/
      repositories/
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

Le flux applicatif est router vers service vers repository. Les repositories possèdent les accès base de données, les services portent la logique métier et les routers se limitent à la validation et à la sérialisation HTTP.

## Frontends

- `Frontend/Frontend-user` : catalogue, fiche ebook, avis, commande, suivi de paiement, renvoi et téléchargement du lien.
- `Frontend/Frontend-admin` : statistiques, ebooks et vidéos, commandes et DRM, modération des avis, réglages et gestion des administrateurs.

## Paiements

Les commandes sont créées sans compte. Le prix est lu en base et le paiement se fait par lien hébergé iPay Money. Le webhook vérifie un secret partagé, répond immédiatement puis traite la notification en arrière-plan. Les transitions de statut sont idempotentes et une commande payée peut être remboursée ; un remboursement révoque les téléchargements.

Le fournisseur `fake` permet le développement local et les tests. Il est activé par `PAYMENT_FAKE_ENABLED` et interdit en production.

## DRM social

Chaque commande payée produit un PDF unique tatoué au nom de l'acheteur. Le tatouage combine une couche visible (pied de page et filigrane diagonal) et une couche invisible (identifiant de 128 bits dans les métadonnées Info et XMP, et dans un texte non rendu répété sur chaque page). Le PDF est chiffré avec un mot de passe propriétaire aléatoire non stocké, et les permissions interdisent la modification et l'extraction.

Ce dispositif est une dissuasion, pas une protection absolue. Un PDF peut toujours être photographié, réimprimé ou modifié avec des outils spécialisés. Le tatouage permet surtout de tracer une fuite vers la commande et l'acheteur d'origine.

## Fonctionnalités

- Catalogue public paginé avec cache Redis et compteurs d'avis et d'achats activables.
- Avis modérés avec rate limiting et protection XSS.
- Upload de PDF, de couvertures et de vidéos via stockage local, R2 ou Cloudflare Stream.
- Commandes sans compte avec idempotence, rate limiting et réconciliation ARQ.
- Paiements iPay Money par lien hébergé et webhooks signés.
- Tatouage PDF, chiffrement, jetons de téléchargement hashés, quotas, expiration, renvoi et révocation.
- Traçage de filigrane depuis le back-office.
- Remboursements et revérification manuelle des commandes.
- Statistiques de ventes et de visites, export CSV et rétention des pages vues.
- Panel admin avec super administrateur et journal d'audit.
- Mode maintenance configurable.
- Deux frontends React avec build Docker et proxy API.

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
| 10. Optimisation et tests | À faire |
| 11. Frontend utilisateur | Terminée |
| 12. Frontend admin | Terminée |

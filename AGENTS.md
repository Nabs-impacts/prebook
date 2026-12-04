# AGENTS

Au début de chaque session, lire `CONTEXT.md`, `PROGRESS.md` et `docs/DECISIONS.md`.

## Règles absolues

- Aucun commentaire dans le code, aucune docstring.
- Code async et typé strictement.
- Les routers délèguent aux services, les services aux repositories.
- Requêtes optimisées : pas de N+1, index adaptés, pagination, cache Redis pour les lectures fréquentes.

## Documentation

- `CONTEXT.md` décrit le produit et l'architecture attendue.
- `PROGRESS.md` reste synthétique et suit l'état des étapes.
- `docs/DECISIONS.md` archive les décisions techniques détaillées.

## Fin de tâche

Mettre à jour `PROGRESS.md` (statut des étapes, décisions prises, prochaine étape) avant de rendre le travail.

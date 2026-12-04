# Tests de charge

## Script

`Backend/loadtests/k6_public.js` couvre :

- liste paginée du catalogue ;
- détail d'un ebook ;
- avis paginés ;
- tracking de page ;
- création de commande, optionnelle via `ORDERS_ENABLED`.

Le scénario de commande crée des commandes réelles et nécessite un provider de paiement
disponible (iPay ou provider fake en environnement de test). Le désactiver avec
`ORDERS_ENABLED=0` pour mesurer uniquement la lecture publique et le tracking.

## Profil complet

```bash
docker run --rm --network host \
  -e BASE_URL=https://prebook.example \
  -e EBOOK_SLUG=smoke-test-ebook \
  -e CATALOGUE_VUS=30 \
  -e TRACKING_VUS=20 \
  -e ORDER_RATE=5 \
  -e DURATION=2m \
  -e ORDER_DURATION=1m \
  -v "$PWD/Backend/loadtests/k6_public.js:/scripts/k6_public.js:ro" \
  grafana/k6 run /scripts/k6_public.js
```

Seuils du script :

- erreurs HTTP < 1 % ;
- catalogue p95 < 300 ms ;
- tracking p95 < 150 ms ;
- commandes p95 < 800 ms.

## Résultat local

Environnement : API de développement, PostgreSQL et Redis locaux, réseau Docker hôte,
15 secondes, 4 VUs catalogue, 4 VUs tracking, scénario commande désactivé.

```text
checks_total.......: 776     50.36/s
checks_succeeded...: 100.00% 776 / 776
http_req_failed....: 0.00%   0 / 776
catalogue p(95)....: 190.98 ms
tracking p(95).....: 116.55 ms
requêtes totales...: 776     50.36/s
```

Le scénario commande a été testé séparément : le provider iPay local a répondu `503`, donc il
doit être rejoué contre un environnement avec paiement fake activé ou iPay joignable. Un défaut
du script a été corrigé à cette occasion : l'identifiant d'idempotence utilise `uuidv4()` du
module k6-utils.

## Interprétation

Les seuils de lecture sont respectés sur ce profil réduit. Pour valider la production, exécuter
le profil complet depuis une machine proche du VPS et comparer avec les métriques Caddy, Sentry
et PostgreSQL. Surveiller en particulier les connexions actives, le cache Redis et les temps de
réponse p95 du catalogue.

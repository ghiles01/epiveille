#!/usr/bin/env bash
# Charge l'historique Sentinelles et Odissé dans la base du codespace (flow « backfill »).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Attente du worker…"
until docker compose exec -T worker prefect deployment ls >/dev/null 2>&1; do
  sleep 5
done

echo "Lancement du chargement des données (backfill)…"
docker compose exec -T worker prefect deployment run "backfill/backfill"

echo ""
echo "C'est parti. Suivez l'avancement dans Prefect : onglet Ports, port 4200, menu Runs."
echo "Le chargement prend quelques minutes."

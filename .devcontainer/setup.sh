#!/usr/bin/env bash
# Prépare le fichier .env dans le codespace, avec des mots de passe aléatoires.
# Ne touche pas à un .env qui existe déjà.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .env ]; then
  echo ".env existe déjà : rien à faire."
  exit 0
fi

cp .env.example .env

random() { openssl rand -hex "$1"; }

set_value() {
  # Remplace la valeur d'une variable du .env.
  local name="$1" value="$2"
  sed -i "s|^${name}=.*|${name}=${value}|" .env
}

set_value POSTGRES_PASSWORD "$(random 16)"
set_value DB_READONLY_PASSWORD "$(random 16)"
set_value JWT_SECRET "$(random 32)"
set_value INTERNAL_API_TOKEN "$(random 32)"
set_value FRONTEND_PORT 3000

# Secrets du codespace, s'ils existent (github.com > Settings > Codespaces > Secrets).
set_value DEV_USERS_PASSWORD "${DEV_USERS_PASSWORD:-$(random 8)}"
if [ -n "${GROQ_API_KEY:-}" ]; then
  set_value GROQ_API_KEY "$GROQ_API_KEY"
fi
grep -q '^AGENT_SERVICE_URL=' .env || echo 'AGENT_SERVICE_URL=http://agent-service:8100' >> .env

echo ""
echo "=================================================================="
echo " .env créé avec des mots de passe aléatoires."
echo " Mot de passe des comptes de test (user@, expert@, admin@epiveille.local) :"
grep '^DEV_USERS_PASSWORD=' .env | cut -d= -f2
echo " (pour le revoir : grep DEV_USERS_PASSWORD .env)"
echo "=================================================================="

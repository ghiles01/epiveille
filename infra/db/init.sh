#!/bin/bash
# Exécuté une seule fois, à la création de la base (volume vide).

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<EOSQL
-- Bases séparées pour les outils
CREATE DATABASE mlflow;
CREATE DATABASE prefect;

-- Schémas de l'application
CREATE SCHEMA app;  -- géré par Flyway (backend Spring Boot)
CREATE SCHEMA ml;   -- géré par Alembic (ml-service)

-- Compte en lecture seule : requêtes SQL des utilisateurs et du LLM
CREATE ROLE ${DB_READONLY_USER} LOGIN PASSWORD '${DB_READONLY_PASSWORD}';
GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO ${DB_READONLY_USER};
GRANT USAGE ON SCHEMA ml TO ${DB_READONLY_USER};
ALTER DEFAULT PRIVILEGES IN SCHEMA ml GRANT SELECT ON TABLES TO ${DB_READONLY_USER};
EOSQL

-- Première migration du schéma app, gérée par Flyway.
-- Les tables arriveront avec les fonctionnalités (V2 pour les comptes, etc.).
-- Règle : ne jamais modifier une migration déjà poussée, en créer une nouvelle.
COMMENT ON SCHEMA app IS 'Schéma métier du backend, géré par Flyway';

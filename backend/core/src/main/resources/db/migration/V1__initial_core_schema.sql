-- ResearchMate Core Database Foundation Migration
-- Scope: Initialize core_schema ownership metadata without creating application tables.
-- Tables will be introduced in subsequent phase migrations (V2+).

COMMENT ON SCHEMA core_schema IS 'ResearchMate Core Backend schema managed by Flyway (Java Spring Boot)';

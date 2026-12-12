-- Account activation state used by authentication. Apply after 001_initial_schema.sql.
BEGIN;
ALTER TABLE users ADD COLUMN is_active boolean NOT NULL DEFAULT true;
COMMIT;

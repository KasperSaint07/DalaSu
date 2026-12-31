-- First day of the soil water balance, which may be later than planting.
-- Existing seasons start their balance on the planting day. Apply after 003_seed_crops.sql.
BEGIN;
ALTER TABLE plantings ADD COLUMN balance_start_date date;
UPDATE plantings SET balance_start_date = planted_on;
ALTER TABLE plantings ALTER COLUMN balance_start_date SET NOT NULL;
ALTER TABLE plantings ADD CHECK (balance_start_date >= planted_on);
COMMIT;

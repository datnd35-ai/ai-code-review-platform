-- Local dev bootstrap script for PostgreSQL.
-- This file runs once when a new postgres volume is created.

-- Keep explicit timezone for predictable timestamps in logs and tests.
DO $$
BEGIN
	EXECUTE format('ALTER DATABASE %I SET timezone TO ''UTC''', current_database());
END
$$;

-- Lightweight smoke marker.
SELECT 'postgres_initialized' AS status;

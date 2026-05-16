-- Pagila dumps reference OWNER postgres; create role on first cluster init.
DO $$
BEGIN
    CREATE ROLE postgres WITH SUPERUSER LOGIN;
EXCEPTION
    WHEN duplicate_object THEN NULL;
END
$$;

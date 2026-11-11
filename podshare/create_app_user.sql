DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'podcast_app') THEN
    CREATE ROLE podcast_app LOGIN;
  END IF;
END
$$;

GRANT CONNECT ON DATABASE podcasts TO podcast_app;
GRANT USAGE ON SCHEMA public TO podcast_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO podcast_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO podcast_app;
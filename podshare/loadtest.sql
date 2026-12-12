-- STAGE 3 helper: generates a LARGE dataset so index benefits are measurable.
-- With only 25 rows Postgres ignores indexes (a full scan is faster), so the
-- index discussion needs realistic volume.

TRUNCATE entry_tags, library_entries, episodes, shows, tags, users, genres
  RESTART IDENTITY CASCADE;

INSERT INTO genres (name) SELECT 'Genre ' || g FROM generate_series(1, 30) g;
INSERT INTO users (username, email)
  SELECT 'user' || g, 'user' || g || '@example.com' FROM generate_series(1, 500) g;
INSERT INTO tags (name) SELECT 'tag' || g FROM generate_series(1, 10) g;

INSERT INTO shows (title, host, genre_id, description)
  SELECT 'Show ' || g, 'Host ' || g, 1 + (g % 30), 'Generated show'
  FROM generate_series(1, 400) g;

INSERT INTO episodes (show_id, title, duration_min, release_date)
  SELECT s.show_id, 'Episode ' || n, 15 + floor(random() * 105)::int,
         DATE '2025-01-01' + floor(random() * 700)::int
  FROM shows s CROSS JOIN generate_series(1, 20) n;          -- 8,000 episodes

-- about 5% of (user, episode) pairs => roughly 200,000 entries
INSERT INTO library_entries (user_id, episode_id, status, rating, date_added, date_finished)
SELECT user_id, episode_id, status,
       CASE WHEN status = 'finished' THEN 1 + floor(random() * 5)::int END,
       d,
       CASE WHEN status = 'finished' THEN d + floor(random() * 30)::int END
FROM (
  SELECT u.user_id, e.episode_id,
         (ARRAY['queued','listening','finished','dropped'])[1 + floor(random() * 4)::int] AS status,
         DATE '2025-01-01' + floor(random() * 700)::int AS d
  FROM users u JOIN episodes e ON random() < 0.05
) x;

INSERT INTO entry_tags (entry_id, tag_id)
  SELECT le.entry_id, t.tag_id FROM library_entries le JOIN tags t ON random() < 0.10;

ANALYZE;
SELECT (SELECT COUNT(*) FROM library_entries) AS entries,
       (SELECT COUNT(*) FROM episodes) AS episodes,
       (SELECT COUNT(*) FROM users) AS users;

-- STAGE 3: prove what each index does. Run after loadtest.sql, as the admin.

-- ===== QUERY A: report filtered by user + status + date range =====
-- (the report page's detail query when the User, Status and date filters are used)
-- Pick a user id and range that exist:
\echo '--- A: WITHOUT the report index ---'
DROP INDEX IF EXISTS idx_entries_user_status_finished;
-- The UNIQUE(user_id, episode_id) index also starts with user_id, so drop it for a fair test:
BEGIN;
ALTER TABLE library_entries DROP CONSTRAINT library_entries_user_id_episode_id_key;
EXPLAIN (ANALYZE, BUFFERS)
SELECT le.entry_id, le.status, le.rating, le.date_finished
FROM library_entries le
WHERE le.user_id = 42 AND le.status = 'finished'
  AND le.date_finished BETWEEN DATE '2025-06-01' AND DATE '2026-06-01';
ROLLBACK;   -- puts the UNIQUE constraint back

\echo '--- A: WITH the report index ---'
CREATE INDEX idx_entries_user_status_finished
  ON library_entries (user_id, status, date_finished);
EXPLAIN (ANALYZE, BUFFERS)
SELECT le.entry_id, le.status, le.rating, le.date_finished
FROM library_entries le
WHERE le.user_id = 42 AND le.status = 'finished'
  AND le.date_finished BETWEEN DATE '2025-06-01' AND DATE '2026-06-01';

-- ===== QUERY B: report filtered by genre (+ status) =====
-- Join path: genres -> shows -> episodes -> library_entries
-- (episodes.show_id is left unindexed on purpose: the planner hash-joins the small
--  episodes table, so an index there is not used by any query in this app.)
\echo '--- B: WITHOUT the join-path indexes ---'
DROP INDEX IF EXISTS idx_entries_episode, idx_shows_genre,
                     idx_entries_user_status_finished;
EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*), ROUND(AVG(le.rating), 2)
FROM library_entries le
JOIN episodes e ON e.episode_id = le.episode_id
JOIN shows s    ON s.show_id = e.show_id
WHERE s.genre_id = 7 AND le.status = 'finished';

\echo '--- B: WITH the join-path indexes ---'
CREATE INDEX idx_entries_episode ON library_entries (episode_id);
CREATE INDEX idx_shows_genre ON shows (genre_id);
CREATE INDEX idx_entries_user_status_finished
  ON library_entries (user_id, status, date_finished);
ANALYZE;
EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*), ROUND(AVG(le.rating), 2)
FROM library_entries le
JOIN episodes e ON e.episode_id = le.episode_id
JOIN shows s    ON s.show_id = e.show_id
WHERE s.genre_id = 7 AND le.status = 'finished';
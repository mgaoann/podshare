-- Database schema (PostgreSQL)

DROP TABLE IF EXISTS entry_tags, library_entries, tags, episodes,
                     shows, genres, users CASCADE;

CREATE TABLE users (
  user_id  SERIAL PRIMARY KEY,
  username VARCHAR(50)  NOT NULL UNIQUE,
  email    VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE genres (
  genre_id SERIAL PRIMARY KEY,
  name     VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE shows (
  show_id     SERIAL PRIMARY KEY,
  title       VARCHAR(150) NOT NULL,
  host        VARCHAR(100),
  genre_id    INT NOT NULL REFERENCES genres(genre_id),
  description TEXT
);

CREATE TABLE episodes (
  episode_id   SERIAL PRIMARY KEY,
  show_id      INT NOT NULL REFERENCES shows(show_id) ON DELETE CASCADE,
  title        VARCHAR(200) NOT NULL,
  duration_min INT NOT NULL CHECK (duration_min > 0),
  release_date DATE
);

-- MAIN TABLE for Requirement 1 (add / edit / delete)
CREATE TABLE library_entries (
  entry_id      SERIAL PRIMARY KEY,
  user_id       INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  episode_id    INT NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
  status        VARCHAR(10) NOT NULL
                CHECK (status IN ('queued','listening','finished','dropped')),
  rating        SMALLINT CHECK (rating BETWEEN 1 AND 5),
  date_added    DATE NOT NULL DEFAULT CURRENT_DATE,
  date_finished DATE,
  notes         TEXT,
  UNIQUE (user_id, episode_id),
  CHECK (status = 'finished' OR date_finished IS NULL)
);

CREATE TABLE tags (
  tag_id SERIAL PRIMARY KEY,
  name   VARCHAR(40) NOT NULL UNIQUE
);

-- Junction table (many-to-many between entries and tags)
CREATE TABLE entry_tags (
  entry_id INT NOT NULL REFERENCES library_entries(entry_id) ON DELETE CASCADE,
  tag_id   INT NOT NULL REFERENCES tags(tag_id) ON DELETE CASCADE,
  PRIMARY KEY (entry_id, tag_id)
);

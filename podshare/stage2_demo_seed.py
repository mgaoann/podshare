"""Fill the database with a small demo dataset

    python stage2_demo_seed.py

Clears the existing rows, then reloads the same data every time.
Run after schema.sql and create_app_user.sql

Dataset: 4 genres, 3 users, 5 tags, 8 shows, 24 episodes, 25 library entries.
"""
from datetime import date
from db import get_conn

GENRES = ["Technology", "Comedy", "History", "Science"]

USERS = [("alex", "alex@example.com"),
         ("sam", "sam@example.com"),
         ("jordan", "jordan@example.com")]

TAGS = ["favorite", "commute", "educational", "funny", "re-listen"]

# show title: (host, genre, description)
SHOWS = {
    "Byte Size":           ("Priya Nair",       "Technology", "Short takes on software topics."),
    "The Cloud Hour":      ("Dana Whitfield",   "Technology", "Cloud infrastructure explained."),
    "Laugh Track":         ("Gus Alvarez",      "Comedy",     "Stories and interviews with comedians."),
    "Dad Jokes Anonymous": ("Walt Pierce",      "Comedy",     "Weekly groan-worthy humor."),
    "Rewind":              ("Helen Ostrowski",  "History",    "One historical event per episode."),
    "Empires & Ashes":     ("Callum Reed",      "History",    "The rise and fall of empires."),
    "Curious Atoms":       ("Dr. Mei Tanaka",   "Science",    "Physics for curious people."),
    "Deep Time":           ("Dr. Omar Haddad",  "Science",    "Geology and planetary science."),
}

# show title: [(episode title, minutes, release date), ...]
EPISODES = {
    "Byte Size": [("What Is an API?", 22, date(2026, 1, 10)),
                  ("Databases in 20 Minutes", 25, date(2026, 2, 14)),
                  ("Why Indexes Matter", 18, date(2026, 3, 21))],
    "The Cloud Hour": [("Containers Explained", 45, date(2026, 1, 25)),
                       ("Serverless Myths", 38, date(2026, 3, 2)),
                       ("Cloud Costs Gone Wrong", 52, date(2026, 4, 18))],
    "Laugh Track": [("Worst Job Interviews", 35, date(2026, 1, 5)),
                    ("Airport Stories", 42, date(2026, 2, 20)),
                    ("Live From the Basement", 60, date(2026, 4, 9))],
    "Dad Jokes Anonymous": [("Pun Intended", 20, date(2026, 1, 15)),
                            ("Groan Zone", 25, date(2026, 2, 8)),
                            ("The Dad Joke Draft", 30, date(2026, 3, 30))],
    "Rewind": [("The Fall of Rome", 55, date(2026, 2, 1)),
               ("The Printing Press", 40, date(2026, 3, 12)),
               ("Apollo 13", 48, date(2026, 4, 5))],
    "Empires & Ashes": [("The Silk Road", 62, date(2026, 5, 20)),
                        ("The Ottoman Rise", 70, date(2026, 6, 18)),
                        ("Byzantine Intrigue", 58, date(2026, 7, 9))],
    "Curious Atoms": [("What Is Entropy?", 33, date(2026, 3, 15)),
                      ("Quantum Basics", 41, date(2026, 4, 22)),
                      ("Black Holes 101", 47, date(2026, 7, 14))],
    "Deep Time": [("How Mountains Form", 36, date(2026, 5, 3)),
                  ("The Ice Ages", 44, date(2026, 6, 25)),
                  ("Life's First Billion Years", 50, date(2026, 8, 19))],
}

# (user, show, episode, status, rating, date_added, date_finished, [tags])
ENTRIES = [
    # ---- alex ----
    ("alex", "Byte Size", "What Is an API?", "finished", 5, date(2026, 1, 12), date(2026, 1, 14), ["favorite", "educational"]),
    ("alex", "Byte Size", "Databases in 20 Minutes", "finished", 4, date(2026, 2, 15), date(2026, 2, 16), ["educational"]),
    ("alex", "Byte Size", "Why Indexes Matter", "queued", None, date(2026, 10, 1), None, []),
    ("alex", "The Cloud Hour", "Containers Explained", "finished", 4, date(2026, 2, 1), date(2026, 2, 10), ["commute"]),
    ("alex", "The Cloud Hour", "Serverless Myths", "listening", None, date(2026, 10, 5), None, ["commute"]),
    ("alex", "Laugh Track", "Worst Job Interviews", "finished", 5, date(2026, 1, 8), date(2026, 1, 9), ["funny", "favorite"]),
    ("alex", "Rewind", "The Fall of Rome", "dropped", 2, date(2026, 3, 10), None, []),
    ("alex", "Curious Atoms", "What Is Entropy?", "finished", 3, date(2026, 4, 1), date(2026, 4, 5), ["educational"]),
    # ---- sam ----
    ("sam", "Byte Size", "What Is an API?", "finished", 4, date(2026, 1, 20), date(2026, 1, 22), []),
    ("sam", "The Cloud Hour", "Serverless Myths", "finished", 3, date(2026, 3, 5), date(2026, 3, 12), ["commute"]),
    ("sam", "The Cloud Hour", "Cloud Costs Gone Wrong", "finished", 5, date(2026, 4, 20), date(2026, 4, 25), ["favorite", "re-listen"]),
    ("sam", "Dad Jokes Anonymous", "Pun Intended", "finished", 2, date(2026, 2, 2), date(2026, 2, 3), ["funny"]),
    ("sam", "Dad Jokes Anonymous", "Groan Zone", "dropped", 1, date(2026, 2, 10), None, []),
    ("sam", "Rewind", "The Printing Press", "finished", 4, date(2026, 5, 1), date(2026, 5, 8), ["educational"]),
    ("sam", "Empires & Ashes", "The Silk Road", "finished", 5, date(2026, 6, 1), date(2026, 6, 15), ["favorite", "educational"]),
    ("sam", "Deep Time", "How Mountains Form", "queued", None, date(2026, 10, 2), None, []),
    # ---- jordan ----
    ("jordan", "Byte Size", "Why Indexes Matter", "finished", 5, date(2026, 3, 22), date(2026, 3, 23), ["favorite"]),
    ("jordan", "The Cloud Hour", "Containers Explained", "finished", 4, date(2026, 2, 5), date(2026, 2, 12), []),
    ("jordan", "Laugh Track", "Airport Stories", "finished", 4, date(2026, 2, 22), date(2026, 2, 25), ["funny", "commute"]),
    ("jordan", "Laugh Track", "Live From the Basement", "listening", None, date(2026, 10, 8), None, []),
    ("jordan", "Rewind", "Apollo 13", "finished", 5, date(2026, 4, 12), date(2026, 4, 14), ["favorite"]),
    ("jordan", "Empires & Ashes", "The Ottoman Rise", "finished", 3, date(2026, 7, 1), date(2026, 7, 20), ["educational"]),
    ("jordan", "Curious Atoms", "Quantum Basics", "finished", 4, date(2026, 5, 10), date(2026, 5, 17), ["educational"]),
    ("jordan", "Curious Atoms", "Black Holes 101", "finished", 5, date(2026, 8, 3), date(2026, 8, 6), ["favorite", "re-listen"]),
    ("jordan", "Deep Time", "The Ice Ages", "dropped", None, date(2026, 9, 1), None, []),
]

def main():
    with get_conn() as conn, conn.cursor() as cur:
        # clear old rows (children first so foreign keys are happy)
        for table in ["entry_tags", "library_entries", "episodes", "shows",
                      "tags", "users", "genres"]:
            cur.execute(f"DELETE FROM {table}")   # table names are fixed above

        genre_ids = {}
        for g in GENRES:
            cur.execute("INSERT INTO genres (name) VALUES (%s) RETURNING genre_id", (g,))
            genre_ids[g] = cur.fetchone()["genre_id"]

        user_ids = {}
        for name, email in USERS:
            cur.execute("INSERT INTO users (username, email) VALUES (%s,%s) RETURNING user_id",
                        (name, email))
            user_ids[name] = cur.fetchone()["user_id"]

        tag_ids = {}
        for t in TAGS:
            cur.execute("INSERT INTO tags (name) VALUES (%s) RETURNING tag_id", (t,))
            tag_ids[t] = cur.fetchone()["tag_id"]

        show_ids = {}
        for title, (host, genre, desc) in SHOWS.items():
            cur.execute("""INSERT INTO shows (title, host, genre_id, description)
                           VALUES (%s,%s,%s,%s) RETURNING show_id""",
                        (title, host, genre_ids[genre], desc))
            show_ids[title] = cur.fetchone()["show_id"]

        episode_ids = {}   # (show title, episode title) -> episode_id
        for show, eps in EPISODES.items():
            for ep_title, minutes, released in eps:
                cur.execute("""INSERT INTO episodes (show_id, title, duration_min, release_date)
                               VALUES (%s,%s,%s,%s) RETURNING episode_id""",
                            (show_ids[show], ep_title, minutes, released))
                episode_ids[(show, ep_title)] = cur.fetchone()["episode_id"]

        for user, show, ep, status, rating, added, finished, tags in ENTRIES:
            cur.execute("""INSERT INTO library_entries
                             (user_id, episode_id, status, rating, date_added, date_finished)
                           VALUES (%s,%s,%s,%s,%s,%s) RETURNING entry_id""",
                        (user_ids[user], episode_ids[(show, ep)], status, rating, added, finished))
            entry_id = cur.fetchone()["entry_id"]
            for t in tags:
                cur.execute("INSERT INTO entry_tags (entry_id, tag_id) VALUES (%s,%s)",
                            (entry_id, tag_ids[t]))

    print(f"Seeded {len(GENRES)} genres, {len(USERS)} users, {len(TAGS)} tags, "
          f"{len(SHOWS)} shows, {len(episode_ids)} episodes, {len(ENTRIES)} entries.")

if __name__ == "__main__":
    main()
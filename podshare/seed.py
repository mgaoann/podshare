"""Fill the database with sample data. Run AFTER loading schema.sql.

    python seed.py
"""
import random
from datetime import date, timedelta
from db import get_conn

random.seed(348)  # same data every run

GENRES = ["Technology", "True Crime", "Comedy", "Science", "History",
          "Business", "Health", "Storytelling"]

TAGS = ["favorite", "commute", "re-listen", "recommended", "long-form",
        "educational", "funny", "inspiring", "background", "deep-dive"]

USERS = [("alex", "alex@example.com"),
         ("sam", "sam@example.com"),
         ("jordan", "jordan@example.com")]

# (title, host, genre, description) -- fictional shows
SHOWS = [
    ("Byte Size", "Priya Nair", "Technology", "Short takes on software news."),
    ("Stack Overflow Stories", "Marcus Lee", "Technology", "Developers share career stories."),
    ("The Cloud Hour", "Dana Whitfield", "Technology", "Cloud infrastructure explained."),
    ("Cold Trail", "Rita Moreno-Hale", "True Crime", "Unsolved cases, revisited."),
    ("Midnight Files", "Tom Brandt", "True Crime", "Case files and interviews."),
    ("Laugh Track", "Gus Alvarez", "Comedy", "Improv and interviews with comedians."),
    ("Dad Jokes Anonymous", "Walt Pierce", "Comedy", "Weekly groan-worthy humor."),
    ("Curious Atoms", "Dr. Mei Tanaka", "Science", "Physics for curious people."),
    ("Deep Time", "Dr. Omar Haddad", "Science", "Geology and planetary science."),
    ("Rewind", "Helen Ostrowski", "History", "One historical event per episode."),
    ("Empires & Ashes", "Callum Reed", "History", "The rise and fall of empires."),
    ("Founders Fireside", "Nina Kapoor", "Business", "Interviews with startup founders."),
    ("Market Minute", "Ben Carver", "Business", "Daily business headlines."),
    ("Well Enough", "Dr. Lila Brooks", "Health", "Evidence-based wellness."),
    ("Move More", "Coach Diego Ruiz", "Health", "Fitness and habit building."),
    ("Porch Light", "June Calloway", "Storytelling", "True personal stories."),
    ("The Long Way Home", "Ahmed Saleh", "Storytelling", "Travel and migration stories."),
    ("Data Diaries", "Sofia Marin", "Technology", "Data science in the real world."),
    ("Brain Bites", "Dr. Kwame Boateng", "Science", "Neuroscience in small servings."),
    ("Boardroom Banter", "Elise Fontaine", "Business", "Leadership and management."),
]

TOPICS = ["origins", "myths", "a surprising discovery", "the early days",
          "lessons learned", "a listener question", "behind the scenes",
          "what went wrong", "the future", "a deep dive", "an interview",
          "common mistakes", "a case study", "ten years later"]

EPISODES_PER_SHOW = 8

def main():
    with get_conn() as conn, conn.cursor() as cur:
        genre_ids = {}
        for g in GENRES:
            cur.execute("INSERT INTO genres (name) VALUES (%s) RETURNING genre_id", (g,))
            genre_ids[g] = cur.fetchone()["genre_id"]

        for name, email in USERS:
            cur.execute("INSERT INTO users (username, email) VALUES (%s,%s)", (name, email))

        tag_ids = []
        for t in TAGS:
            cur.execute("INSERT INTO tags (name) VALUES (%s) RETURNING tag_id", (t,))
            tag_ids.append(cur.fetchone()["tag_id"])

        episode_ids = []
        for title, host, genre, desc in SHOWS:
            cur.execute("""INSERT INTO shows (title, host, genre_id, description)
                           VALUES (%s,%s,%s,%s) RETURNING show_id""",
                        (title, host, genre_ids[genre], desc))
            show_id = cur.fetchone()["show_id"]
            topics = random.sample(TOPICS, EPISODES_PER_SHOW)
            for n, topic in enumerate(topics, start=1):
                release = date(2025, 1, 1) + timedelta(days=random.randint(0, 600))
                cur.execute("""INSERT INTO episodes (show_id, title, duration_min, release_date)
                               VALUES (%s,%s,%s,%s) RETURNING episode_id""",
                            (show_id, f"Ep. {n}: {topic.capitalize()}",
                             random.randint(15, 120), release))
                episode_ids.append(cur.fetchone()["episode_id"])

        cur.execute("SELECT user_id FROM users")
        user_ids = [r["user_id"] for r in cur.fetchall()]

        entry_count = 0
        for uid in user_ids:
            for eid in random.sample(episode_ids, 45):
                status = random.choices(
                    ["queued", "listening", "finished", "dropped"],
                    weights=[20, 10, 55, 15])[0]
                added = date(2026, 1, 1) + timedelta(days=random.randint(0, 250))
                finished = None
                rating = None
                if status == "finished":
                    finished = added + timedelta(days=random.randint(0, 40))
                    rating = random.choices([1, 2, 3, 4, 5], weights=[3, 7, 20, 40, 30])[0]
                elif status == "dropped" and random.random() < 0.5:
                    rating = random.randint(1, 2)
                cur.execute("""INSERT INTO library_entries
                                 (user_id, episode_id, status, rating, date_added,
                                  date_finished, notes)
                               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING entry_id""",
                            (uid, eid, status, rating, added, finished, None))
                entry_id = cur.fetchone()["entry_id"]
                entry_count += 1
                for tid in random.sample(tag_ids, random.randint(0, 3)):
                    cur.execute("INSERT INTO entry_tags (entry_id, tag_id) VALUES (%s,%s)",
                                (entry_id, tid))

    print(f"Seeded {len(GENRES)} genres, {len(USERS)} users, {len(TAGS)} tags, "
          f"{len(SHOWS)} shows, {len(episode_ids)} episodes, {entry_count} entries.")


if __name__ == "__main__":
    main()

import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()  # reads variables from the .env file


def get_conn():
    """Open a new connection. Rows come back as dicts.

    Used as `with get_conn() as conn:` -> commits on success,
    rolls back if an exception is raised, then closes.

    The connection string comes from the DATABASE_URL environment variable
    so no password is ever written in the source code.
    """
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url, row_factory=dict_row)

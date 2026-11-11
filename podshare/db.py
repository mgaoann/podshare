import os
import psycopg
from psycopg.rows import dict_row

DEFAULT_URL = "postgresql://postgres:pw@localhost:5432/podcasts"

def get_conn():
    """
    Opens a new connection.
    """

    url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    return psycopg.connect(url, row_factory=dict_row)
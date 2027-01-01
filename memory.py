import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DB = Path(__file__).parent / "memory.db"


@contextmanager
def connect():
    """Cloud database if DATABASE_URL is set, otherwise the local memory.db."""
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        con = psycopg.connect(url)
    else:
        con = sqlite3.connect(DB)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def run(con, sql, values=()):
    if os.getenv("DATABASE_URL"):
        sql = sql.replace("?", "%s")
    return con.execute(sql, values)


def load_profile(student_id):
    with connect() as con:
        run(con, "CREATE TABLE IF NOT EXISTS students (id TEXT PRIMARY KEY, profile TEXT)")
        row = run(con, "SELECT profile FROM students WHERE id=?", (student_id,)).fetchone()
    return json.loads(row[0]) if row else {}


def save_profile(student_id, new_data):
    profile = load_profile(student_id)
    profile.update(new_data)
    with connect() as con:
        run(
            con,
            "INSERT INTO students VALUES (?, ?) "
            "ON CONFLICT (id) DO UPDATE SET profile = excluded.profile",
            (student_id, json.dumps(profile)),
        )
    return profile
import json
import sqlite3
from pathlib import Path


DB = Path(__file__).parent / "memory.db"


def _connect():

    con = sqlite3.connect(DB)

    con.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id TEXT PRIMARY KEY,
            profile TEXT
        )
    """)

    return con


def load_profile(student_id):

    con = _connect()

    row = con.execute(
        "SELECT profile FROM students WHERE id=?",
        (student_id,)
    ).fetchone()

    con.close()

    return json.loads(row[0]) if row else {}


def save_profile(student_id, new_data):

    profile = load_profile(student_id)

    profile.update(new_data)

    con = _connect()

    con.execute(
        "INSERT OR REPLACE INTO students VALUES (?, ?)",
        (student_id, json.dumps(profile))
    )

    con.commit()
    con.close()

    return profile
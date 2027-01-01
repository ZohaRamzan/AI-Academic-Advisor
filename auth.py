import hashlib
import hmac
import os
import time

import streamlit as st

from memory import connect, run

MAX_TRIES = 5
LOCK_SECONDS = 300


def _hash(password, salt):
    # Passwords are never stored, only this scrambled form
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()


def _table(con):
    run(con, "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, salt TEXT, "
             "hash TEXT, fails INTEGER, locked_until DOUBLE PRECISION)")


def register(roll, password):
    salt = os.urandom(16).hex()
    with connect() as con:
        _table(con)
        cur = run(con, "INSERT INTO users VALUES (?, ?, ?, 0, 0) ON CONFLICT (id) DO NOTHING",
                  (roll, salt, _hash(password, salt)))
        return cur.rowcount == 1  # False if the roll number is already taken


def check(roll, password):
    """Returns None on success, otherwise an error message."""
    with connect() as con:
        _table(con)
        row = run(con, "SELECT salt, hash, fails, locked_until FROM users WHERE id=?", (roll,)).fetchone()
        if not row:
            return "Wrong roll number or password."
        salt, saved, fails, locked_until = row
        if time.time() < locked_until:
            return "Too many wrong tries. Wait 5 minutes."
        if hmac.compare_digest(saved, _hash(password, salt)):
            run(con, "UPDATE users SET fails=0 WHERE id=?", (roll,))
            return None
        fails += 1
        locked = time.time() + LOCK_SECONDS if fails >= MAX_TRIES else 0
        run(con, "UPDATE users SET fails=?, locked_until=? WHERE id=?",
            (fails % MAX_TRIES, locked, roll))
    return "Wrong roll number or password."


def require_login():
    """Shows the login screen until the student signs in, then returns the roll number."""
    if "student_id" in st.session_state:
        st.sidebar.write(f"Signed in as **{st.session_state.student_id}**")
        if st.sidebar.button("Log out"):
            st.session_state.clear()
            st.rerun()
        return st.session_state.student_id

    login_tab, signup_tab = st.tabs(["Log in", "Create account"])

    with login_tab, st.form("login"):
        roll = st.text_input("Roll number").strip().upper()
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            error = check(roll, password)
            if error:
                st.error(error)
            else:
                st.session_state.student_id = roll
                st.session_state.history = []
                st.rerun()

    with signup_tab, st.form("signup"):
        roll = st.text_input("Roll number").strip().upper()
        password = st.text_input("Password (at least 8 characters)", type="password")
        again = st.text_input("Repeat password", type="password")
        needed = os.getenv("SIGNUP_CODE")
        code = st.text_input("Class signup code", type="password") if needed else None
        if st.form_submit_button("Create account"):
            if not roll or len(password) < 8:
                st.error("Enter a roll number and a password of 8 or more characters.")
            elif password != again:
                st.error("Passwords do not match.")
            elif needed and code != needed:
                st.error("Wrong class signup code.")
            elif register(roll, password):
                st.success("Account created. Now open the Log in tab.")
            else:
                st.error("This roll number already has an account.")

    st.stop()
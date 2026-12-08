import streamlit as st
import sqlite3
import re
import os
from datetime import datetime

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="centered"
)

DB_NAME = "flownote.db"

# ---------------- DATABASE ----------------

conn = sqlite3.connect(DB_NAME, check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS signups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    source TEXT DEFAULT 'direct',
    created_at TEXT
)
""")

conn.commit()

# ---------------- TRACK SOURCE ----------------

source = st.query_params.get("utm_source", "direct").lower()

if source not in ["whatsapp", "instagram", "linkedin"]:
    source = "direct"

# ---------------- LANDING PAGE ----------------

st.title("📝 FlowNote")

st.subheader("Your AI-Powered Meeting Assistant")

st.write("""
Make your meetings more productive and organized.

FlowNote helps you organize meeting information,
summaries, key discussion points, and action items.
""")

st.markdown("---")

# ---------------- SIGNUP FORM ----------------

st.header("🚀 Get Early Access")

st.write("Register below to express your interest in FlowNote.")

with st.form("signup_form"):

    name = st.text_input("Full Name")

    email = st.text_input("Email Address")

    submitted = st.form_submit_button("Register Now")

    if submitted:

        if not name.strip() or not email.strip():
            st.error("Please enter your name and email.")

        elif not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email.strip()
        ):
            st.error("Please enter a valid email address.")

        else:
            try:
                cursor.execute("""
                    INSERT INTO signups
                    (name, email, source, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    name.strip(),
                    email.strip().lower(),
                    source,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))

                conn.commit()

                st.success("Registration successful! Thank you for joining FlowNote.")

            except sqlite3.IntegrityError:
                st.warning("This email is already registered.")

# ---------------- PRIVATE ADMIN SECTION ----------------

st.markdown("---")

with st.expander("Admin Login"):

    password = st.text_input(
        "Admin Password",
        type="password"
    )

    if st.button("Login"):

        admin_password = st.secrets.get("ADMIN_PASSWORD", "")

        if admin_password and password == admin_password:
            st.session_state["admin_logged_in"] = True
            st.success("Admin login successful!")

        else:
            st.error("Incorrect admin password.")

    if st.session_state.get("admin_logged_in", False):

        st.subheader("Registration Management")

        cursor.execute("""
            SELECT name, email, source, created_at
            FROM signups
            ORDER BY id DESC
        """)

        records = cursor.fetchall()

        st.write("Total registrations:", len(records))

        if records:
            st.dataframe(
                records,
                column_config={
                    "name": "Name",
                    "email": "Email",
                    "source": "Source",
                    "created_at": "Registration Date"
                },
                use_container_width=True
            )

        # Create a consistent SQLite backup
        backup_conn = sqlite3.connect(":memory:")
        conn.backup(backup_conn)
        database_bytes = backup_conn.serialize()
        backup_conn.close()

        st.download_button(
            label="Download SQLite Database",
            data=database_bytes,
            file_name="flownote.db",
            mime="application/octet-stream"
        )

        if st.button("Logout"):
            st.session_state["admin_logged_in"] = False
            st.rerun()

conn.close()

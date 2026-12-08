import streamlit as st
import sqlite3
import re
from datetime import datetime

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="centered"
)

# ---------------- DATABASE CONNECTION ----------------

DB_NAME = "flownote.db"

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

# Support existing databases
columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(signups)"
    ).fetchall()
]

if "source" not in columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN source TEXT DEFAULT 'direct'"
    )

if "created_at" not in columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN created_at TEXT"
    )

conn.commit()

# ---------------- TRACK TRAFFIC SOURCE ----------------

params = st.query_params

source = params.get("utm_source", "direct").lower()

allowed_sources = ["whatsapp", "instagram", "linkedin"]

if source not in allowed_sources:
    source = "direct"

# ---------------- WEBSITE ----------------

st.title("📝 FlowNote")

st.subheader("Your AI-Powered Meeting Assistant")

st.write("""
Make your meetings more productive and organized.

FlowNote helps users organize meeting information,
key discussion points, summaries and action items.
""")

st.markdown("---")

# ---------------- REGISTRATION ----------------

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

                st.success(
                    "Successfully registered! "
                    "Thank you for joining FlowNote."
                )

            except sqlite3.IntegrityError:

                st.warning(
                    "This email is already registered."
                )

# ---------------- REGISTRATION ANALYTICS ----------------

st.markdown("---")

st.header("📊 Registration Analytics")

cursor.execute("""
    SELECT source, COUNT(*)
    FROM signups
    GROUP BY source
""")

results = dict(cursor.fetchall())

whatsapp = results.get("whatsapp", 0)
instagram = results.get("instagram", 0)
linkedin = results.get("linkedin", 0)
direct = results.get("direct", 0)

total = sum(results.values())

col1, col2 = st.columns(2)

with col1:
    st.metric("WhatsApp", whatsapp)
    st.metric("LinkedIn", linkedin)

with col2:
    st.metric("Instagram", instagram)
    st.metric("Direct", direct)

st.metric("Total Registrations", total)

# ---------------- REGISTRATION DETAILS ----------------

st.subheader("Registration Details")

cursor.execute("""
    SELECT name, email, source, created_at
    FROM signups
    ORDER BY id DESC
""")

registrations = cursor.fetchall()

if registrations:

    st.dataframe(
        registrations,
        column_config={
            "name": "Name",
            "email": "Email",
            "source": "Registration Source",
            "created_at": "Registration Date"
        },
        use_container_width=True
    )

else:

    st.info("No registrations yet.")

# ---------------- DATABASE BACKUP ----------------

st.markdown("---")

st.subheader("Download Registration Database")

conn.commit()

with open(DB_NAME, "rb") as database_file:

    st.download_button(
        label="Download SQLite Database",
        data=database_file,
        file_name="flownote_backup.db",
        mime="application/octet-stream"
    )

conn.close()

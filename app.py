import streamlit as st
import sqlite3
from datetime import datetime

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="centered"
)

# ---------------- DATABASE ----------------

conn = sqlite3.connect("flownote.db", check_same_thread=False)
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

# Add source column if an older signups table exists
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

# ---------------- WEBSITE DESIGN ----------------

st.title("📝 FlowNote")

st.subheader("Your AI-Powered Meeting Assistant")

st.write(
    "Make meetings more productive. "
    "Organize meeting information, key points, "
    "summaries and action items in one place."
)

st.markdown("---")

st.header("Get Early Access 🚀")

st.write(
    "Register now to express your interest in FlowNote "
    "and get updates about early access."
)

# ---------------- REGISTRATION FORM ----------------

with st.form("registration_form"):

    name = st.text_input("Your Name")

    email = st.text_input("Your Email Address")

    submitted = st.form_submit_button("Register Now")

    if submitted:

        if not name.strip() or not email.strip():

            st.error("Please enter both your name and email.")

        elif "@" not in email or "." not in email:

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

                st.success("Successfully registered! Thank you for joining FlowNote.")

            except sqlite3.IntegrityError:

                st.warning("This email address is already registered.")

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

total = whatsapp + instagram + linkedin + direct

col1, col2 = st.columns(2)

with col1:
    st.metric("WhatsApp Registrations", whatsapp)
    st.metric("LinkedIn Registrations", linkedin)

with col2:
    st.metric("Instagram Registrations", instagram)
    st.metric("Direct Registrations", direct)

st.metric("Total Registrations", total)

conn.close()

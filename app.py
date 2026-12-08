import streamlit as st
import sqlite3
import pandas as pd
import uuid
from datetime import datetime

# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="wide"
)

DB_NAME = "flownote.db"

CHANNELS = ["whatsapp", "instagram", "linkedin"]

try:
    ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
except Exception:
    ADMIN_PASSWORD = "FlowNote@12345"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS signups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            source TEXT,
            created_at TEXT,
            session_id TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visitor_sessions (
            session_id TEXT PRIMARY KEY,
            source TEXT,
            visited_at TEXT
        )
    """)

    # Support an older signups table without session_id.
    cursor.execute("PRAGMA table_info(signups)")
    columns = [row[1] for row in cursor.fetchall()]

    if "session_id" not in columns:
        cursor.execute(
            "ALTER TABLE signups ADD COLUMN session_id TEXT"
        )

    conn.commit()
    conn.close()


initialize_database()


# ==========================================
# VISITOR TRACKING
# ==========================================

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

source = str(
    st.query_params.get("utm_source", "direct")
).lower().strip()

if source not in CHANNELS:
    source = "direct"

conn = get_connection()
cursor = conn.cursor()

cursor.execute("""
    INSERT OR IGNORE INTO visitor_sessions
    (session_id, source, visited_at)
    VALUES (?, ?, ?)
""", (
    st.session_state.session_id,
    source,
    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
))

conn.commit()
conn.close()


# ==========================================
# LANDING PAGE
# ==========================================

st.title("📝 FlowNote")

st.subheader("AI-Powered Meeting Assistant")

st.write("""
Turn your meetings into clear summaries, key points,
and actionable tasks.

Focus on your conversations while FlowNote helps
organize your meeting notes and action items.
""")

st.success("Join our early access program for free!")


# ==========================================
# REGISTRATION FORM
# ==========================================

st.header("🚀 Register for Early Access")

with st.form("registration_form"):

    name = st.text_input("Your Name")

    email = st.text_input("Your Email")

    submitted = st.form_submit_button("Register Now")

    if submitted:

        if not name.strip() or not email.strip():

            st.error("Please enter your name and email.")

        elif "@" not in email or "." not in email:

            st.error("Please enter a valid email address.")

        else:

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id FROM signups
                WHERE LOWER(email) = LOWER(?)
            """, (email.strip(),))

            existing = cursor.fetchone()

            if existing:

                st.warning("This email is already registered.")

            else:

                cursor.execute("""
                    INSERT INTO signups
                    (name, email, source, created_at, session_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    name.strip(),
                    email.strip().lower(),
                    source,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    st.session_state.session_id
                ))

                conn.commit()

                st.success(
                    "Registration successful! Welcome to FlowNote."
                )

            conn.close()


# ==========================================
# ADMIN DASHBOARD
# ==========================================

st.divider()

st.header("🔐 Admin Dashboard")

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False


# ==========================================
# ADMIN LOGIN
# ==========================================

if not st.session_state.admin_logged_in:

    password = st.text_input(
        "Admin Password",
        type="password"
    )

    if st.button("Admin Login"):

        if password == ADMIN_PASSWORD:

            st.session_state.admin_logged_in = True
            st.rerun()

        else:

            st.error("Incorrect password.")


# ==========================================
# ADMIN DASHBOARD CONTENT
# ==========================================

else:

    st.success("Admin login successful!")

    if st.button("Logout"):

        st.session_state.admin_logged_in = False
        st.rerun()

    # ======================================
    # FETCH DATABASE RECORDS
    # ======================================

    conn = get_connection()

    signups_df = pd.read_sql_query(
        "SELECT * FROM signups",
        conn
    )

    visitors_df = pd.read_sql_query(
        "SELECT * FROM visitor_sessions",
        conn
    )

    conn.close()

    # ======================================
    # PER CHANNEL CALCULATIONS
    # ======================================

    st.subheader("📊 Automatic Campaign Performance")

    results = []

    for channel in CHANNELS:

        channel_visitors = visitors_df[
            visitors_df["source"] == channel
        ]

        channel_signups = signups_df[
            signups_df["source"] == channel
        ]

        visitors = len(channel_visitors)

        signups = len(channel_signups)

        conversion = (
            signups / visitors * 100
            if visitors > 0 else 0
        )

        dropoff = (
            (visitors - signups) / visitors * 100
            if visitors > 0 else 0
        )

        results.append({

            "Channel": channel.title(),

            "Website Visitors": visitors,

            "Signups": signups,

            "Signup Conversion (%)": round(
                conversion, 2
            ),

            "Funnel Drop-off (%)": round(
                dropoff, 2
            ),

            "Reach": "Not tracked",

            "Responses": "Not tracked",

            "Response Rate": "Not tracked",

            "Clicks / CTR": "Not tracked",

            "Effort per Signup": "Not tracked"
        })

    results_df = pd.DataFrame(results)

    st.dataframe(
        results_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Website visitors and signups are tracked automatically. "
        "Social media reach, replies, clicks and outreach time "
        "require platform data and are not automatically available."
    )

    # ======================================
    # OVERALL CAMPAIGN RESULTS
    # ======================================

    st.subheader("🌍 Overall Campaign Results")

    total_visitors = len(visitors_df)

    total_signups = len(signups_df)

    overall_conversion = (
        total_signups / total_visitors * 100
        if total_visitors > 0 else 0
    )

    overall_dropoff = (
        (total_visitors - total_signups) / total_visitors * 100
        if total_visitors > 0 else 0
    )

    # First row

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Website Visitors",
        total_visitors,
        "Planning target: 25"
    )

    col2.metric(
        "Total Signups",
        total_signups,
        "Target: 5–8"
    )

    col3.metric(
        "Signup Conversion",
        f"{overall_conversion:.2f}%",
        "Target: 20–32%"
    )

    # Second row

    col4, col5 = st.columns(2)

    col4.metric(
        "Funnel Drop-off",
        f"{overall_dropoff:.2f}%",
        "Target: 68–80%"
    )

    col5.metric(
        "Reach / Responses / CTR",
        "Not tracked automatically"
    )

    # ======================================
    # TARGET COMPARISON
    # ======================================

    st.subheader("🎯 Campaign Targets")

    targets_df = pd.DataFrame({

        "Metric": [
            "Reach",
            "Response Rate",
            "CTR",
            "Signup Conversion",
            "Funnel Drop-off",
            "Signups"
        ],

        "Target": [
            "150",
            "10%",
            "20%",
            "20–32%",
            "68–80%",
            "5–8"
        ],

        "Tracking Status": [
            "External campaign data required",
            "External campaign data required",
            "External campaign data required",
            "Automatically tracked",
            "Automatically tracked",
            "Automatically tracked"
        ]

    })

    st.dataframe(
        targets_df,
        use_container_width=True,
        hide_index=True
    )

    # ======================================
    # REGISTERED USERS
    # ======================================

    st.subheader("👥 Registered Users")

    if not signups_df.empty:

        display_df = signups_df.drop(
            columns=["session_id"],
            errors="ignore"
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        csv_data = signups_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "📥 Download Signup Records",
            csv_data,
            "flownote_signups.csv",
            "text/csv"
        )

    else:

        st.info("No registrations yet.")

    # ======================================
    # DATABASE BACKUP
    # ======================================

    st.subheader("💾 Database Backup")

    with open(DB_NAME, "rb") as file:

        database_data = file.read()

    st.download_button(
        "Download SQLite Database",
        database_data,
        "flownote.db",
        "application/octet-stream"
    )

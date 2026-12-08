import streamlit as st
import sqlite3
import pandas as pd
import uuid
from datetime import datetime

# =====================================
# CONFIGURATION
# =====================================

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


# =====================================
# DATABASE
# =====================================

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS signups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campaign_metrics (
            source TEXT PRIMARY KEY,
            reach INTEGER DEFAULT 0,
            responses INTEGER DEFAULT 0,
            clicks INTEGER DEFAULT 0,
            outreach_minutes INTEGER DEFAULT 0
        )
    """)

    # Ensure old databases have the required session_id column.
    cursor.execute("PRAGMA table_info(signups)")
    columns = [row[1] for row in cursor.fetchall()]

    if "session_id" not in columns:
        cursor.execute(
            "ALTER TABLE signups ADD COLUMN session_id TEXT"
        )

    # Create campaign rows if they do not exist.
    for channel in CHANNELS:
        cursor.execute("""
            INSERT OR IGNORE INTO campaign_metrics
            (source, reach, responses, clicks, outreach_minutes)
            VALUES (?, 0, 0, 0, 0)
        """, (channel,))

    conn.commit()
    conn.close()


initialize_database()


# =====================================
# VISITOR TRACKING
# =====================================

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


# =====================================
# LANDING PAGE
# =====================================

st.title("📝 FlowNote")
st.subheader("AI-Powered Meeting Assistant")

st.write("""
Turn your meetings into clear summaries, key points,
and actionable tasks.

Focus on your conversations while FlowNote
organizes your meeting notes and action items.
""")

st.success("Join our early access program for free!")


# =====================================
# REGISTRATION
# =====================================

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


# =====================================
# ADMIN LOGIN
# =====================================

st.divider()
st.header("🔐 Admin Dashboard")

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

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


# =====================================
# ADMIN DASHBOARD
# =====================================

else:

    st.success("Admin login successful!")

    if st.button("Logout"):
        st.session_state.admin_logged_in = False
        st.rerun()

    # Fetch database records
    conn = get_connection()

    signups_df = pd.read_sql_query(
        "SELECT * FROM signups", conn
    )

    visitors_df = pd.read_sql_query(
        "SELECT * FROM visitor_sessions", conn
    )

    metrics_df = pd.read_sql_query(
        "SELECT * FROM campaign_metrics", conn
    )

    conn.close()

    # =================================
    # CAMPAIGN PERFORMANCE
    # =================================

    st.subheader("📊 Campaign Performance")

    results = []

    for channel in CHANNELS:

        metric_row = metrics_df[
            metrics_df["source"] == channel
        ]

        if not metric_row.empty:

            metric = metric_row.iloc[0]

            reach = int(metric["reach"])
            responses = int(metric["responses"])
            clicks = int(metric["clicks"])
            minutes = int(metric["outreach_minutes"])

        else:
            reach = 0
            responses = 0
            clicks = 0
            minutes = 0

        visitors = len(
            visitors_df[visitors_df["source"] == channel]
        )

        signups = len(
            signups_df[signups_df["source"] == channel]
        )

        response_rate = (
            responses / reach * 100 if reach > 0 else 0
        )

        ctr = (
            clicks / reach * 100 if reach > 0 else 0
        )

        conversion = (
            signups / visitors * 100 if visitors > 0 else 0
        )

        dropoff = (
            (visitors - signups) / visitors * 100
            if visitors > 0 else 0
        )

        effort = (
            minutes / signups if signups > 0 else 0
        )

        results.append({
            "Channel": channel.title(),
            "Reach": reach,
            "Responses": responses,
            "Response Rate (%)": round(response_rate, 2),
            "Clicks": clicks,
            "CTR (%)": round(ctr, 2),
            "Website Visitors": visitors,
            "Signups": signups,
            "Signup Conversion (%)": round(conversion, 2),
            "Funnel Drop-off (%)": round(dropoff, 2),
            "Outreach Minutes": minutes,
            "Effort per Signup (min)": round(effort, 2)
        })

    results_df = pd.DataFrame(results)

    st.dataframe(
        results_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Website visitors and signups update automatically. "
        "Reach, responses, clicks and outreach minutes display "
        "the campaign values saved in the database. "
        "Zero means no value has been recorded."
    )

    # =================================
    # OVERALL RESULTS
    # =================================

    st.subheader("🌍 Overall Campaign Results")

    total_reach = int(results_df["Reach"].sum())
    total_responses = int(results_df["Responses"].sum())
    total_clicks = int(results_df["Clicks"].sum())
    total_visitors = int(results_df["Website Visitors"].sum())
    total_signups = int(results_df["Signups"].sum())
    total_minutes = int(results_df["Outreach Minutes"].sum())

    response_rate = (
        total_responses / total_reach * 100
        if total_reach > 0 else 0
    )

    ctr = (
        total_clicks / total_reach * 100
        if total_reach > 0 else 0
    )

    conversion = (
        total_signups / total_visitors * 100
        if total_visitors > 0 else 0
    )

    dropoff = (
        (total_visitors - total_signups) / total_visitors * 100
        if total_visitors > 0 else 0
    )

    effort = (
        total_minutes / total_signups
        if total_signups > 0 else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Reach", total_reach, "Target: 150")
    c2.metric("Responses", total_responses)
    c3.metric("Response Rate", f"{response_rate:.2f}%", "Target: 10%")

    c4, c5, c6 = st.columns(3)

    c4.metric("Clicks", total_clicks, "Target: 30")
    c5.metric("CTR", f"{ctr:.2f}%", "Target: 20%")
    c6.metric("Website Visitors", total_visitors, "Target: 25")

    c7, c8, c9 = st.columns(3)

    c7.metric("Signups", total_signups, "Target: 5–8")
    c8.metric("Signup Conversion", f"{conversion:.2f}%", "Target: 20–32%")
    c9.metric("Funnel Drop-off", f"{dropoff:.2f}%", "Target: 68–80%")

    st.metric(
        "Effort per Signup",
        f"{effort:.2f} minutes",
        "Track actual"
    )

    # =================================
    # TARGET COMPARISON
    # =================================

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
        ]
    })

    st.dataframe(
        targets_df,
        use_container_width=True,
        hide_index=True
    )

    # =================================
    # REGISTERED USERS
    # =================================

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

    # =================================
    # DATABASE BACKUP
    # =================================

    st.subheader("💾 Database Backup")

    with open(DB_NAME, "rb") as file:
        database_data = file.read()

    st.download_button(
        "Download SQLite Database",
        database_data,
        "flownote.db",
        "application/octet-stream"
    )

import streamlit as st
import sqlite3
import pandas as pd
import uuid
from datetime import datetime

# ---------------- CONFIGURATION ----------------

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


# ---------------- DATABASE ----------------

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

    for channel in CHANNELS:
        cursor.execute("""
            INSERT OR IGNORE INTO campaign_metrics
            (source, reach, responses, clicks, outreach_minutes)
            VALUES (?, 0, 0, 0, 0)
        """, (channel,))

    conn.commit()
    conn.close()


initialize_database()


# ---------------- VISITOR TRACKING ----------------

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

source = str(st.query_params.get("utm_source", "direct")).lower()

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


# ---------------- LANDING PAGE ----------------

st.title("📝 FlowNote")
st.subheader("AI-Powered Meeting Assistant")

st.write("""
Turn your meetings into clear summaries, key points,
and actionable tasks.

Stop worrying about taking notes.
Focus on your conversations while FlowNote helps organize your meetings.
""")

st.success("Join our early access program for free!")


# ---------------- REGISTRATION FORM ----------------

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

            try:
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
                st.success("Registration successful! Welcome to FlowNote.")

            except sqlite3.IntegrityError:
                st.warning("This email is already registered.")

            finally:
                conn.close()


# ---------------- ADMIN DASHBOARD ----------------

st.divider()
st.header("🔐 Admin Dashboard")

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

if not st.session_state.admin_logged_in:

    password = st.text_input("Admin Password", type="password")

    if st.button("Admin Login"):
        if password == ADMIN_PASSWORD:
            st.session_state.admin_logged_in = True
            st.rerun()
        else:
            st.error("Incorrect password.")

else:

    st.success("Admin login successful.")

    if st.button("Logout"):
        st.session_state.admin_logged_in = False
        st.rerun()

    # ---------------- CAMPAIGN INPUTS ----------------

    st.subheader("📊 Campaign Metrics")

    st.write("Enter your actual campaign numbers for each channel.")

    conn = get_connection()

    metrics_df = pd.read_sql_query(
        "SELECT * FROM campaign_metrics",
        conn
    )

    conn.close()

    with st.form("campaign_metrics_form"):

        updated_metrics = {}

        for channel in CHANNELS:

            row = metrics_df[metrics_df["source"] == channel]

            if not row.empty:
                values = row.iloc[0]
                default_reach = int(values["reach"])
                default_responses = int(values["responses"])
                default_clicks = int(values["clicks"])
                default_minutes = int(values["outreach_minutes"])
            else:
                default_reach = 0
                default_responses = 0
                default_clicks = 0
                default_minutes = 0

            st.markdown(f"### {channel.title()}")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                reach = st.number_input(
                    "Reach",
                    min_value=0,
                    value=default_reach,
                    key=f"{channel}_reach"
                )

            with col2:
                responses = st.number_input(
                    "Responses",
                    min_value=0,
                    value=default_responses,
                    key=f"{channel}_responses"
                )

            with col3:
                clicks = st.number_input(
                    "Clicks",
                    min_value=0,
                    value=default_clicks,
                    key=f"{channel}_clicks"
                )

            with col4:
                minutes = st.number_input(
                    "Outreach Minutes",
                    min_value=0,
                    value=default_minutes,
                    key=f"{channel}_minutes"
                )

            updated_metrics[channel] = (
                int(reach),
                int(responses),
                int(clicks),
                int(minutes)
            )

        save = st.form_submit_button("Save Campaign Metrics")

        if save:

            conn = get_connection()
            cursor = conn.cursor()

            for channel, values in updated_metrics.items():

                cursor.execute("""
                    UPDATE campaign_metrics
                    SET reach = ?,
                        responses = ?,
                        clicks = ?,
                        outreach_minutes = ?
                    WHERE source = ?
                """, (*values, channel))

            conn.commit()
            conn.close()

            st.success("Campaign metrics saved successfully!")
            st.rerun()

    # ---------------- FETCH DATABASE RECORDS ----------------

    conn = get_connection()

    signups_df = pd.read_sql_query(
        "SELECT * FROM signups",
        conn
    )

    visitors_df = pd.read_sql_query(
        "SELECT * FROM visitor_sessions",
        conn
    )

    metrics_df = pd.read_sql_query(
        "SELECT * FROM campaign_metrics",
        conn
    )

    conn.close()

    # ---------------- CALCULATE METRICS ----------------

    results = []

    for channel in CHANNELS:

        metric = metrics_df[metrics_df["source"] == channel].iloc[0]

        reach = int(metric["reach"])
        responses = int(metric["responses"])
        clicks = int(metric["clicks"])
        minutes = int(metric["outreach_minutes"])

        visitors = len(
            visitors_df[visitors_df["source"] == channel]
        )

        signups = len(
            signups_df[signups_df["source"] == channel]
        )

        response_rate = (
            responses / reach * 100 if reach else 0
        )

        ctr = (
            clicks / reach * 100 if reach else 0
        )

        signup_conversion = (
            signups / visitors * 100 if visitors else 0
        )

        funnel_dropoff = (
            (visitors - signups) / visitors * 100
            if visitors else 0
        )

        effort_per_signup = (
            minutes / signups if signups else 0
        )

        results.append({
            "Channel": channel.title(),
            "Reach": reach,
            "Responses": responses,
            "Response Rate (%)": round(response_rate, 2),
            "Clicks": clicks,
            "CTR (%)": round(ctr, 2),
            "Visitors": visitors,
            "Signups": signups,
            "Signup Conversion (%)": round(signup_conversion, 2),
            "Funnel Drop-off (%)": round(funnel_dropoff, 2),
            "Outreach Minutes": minutes,
            "Effort per Signup (min)": round(effort_per_signup, 2)
        })

    results_df = pd.DataFrame(results)

    # ---------------- PER CHANNEL RESULTS ----------------

    st.subheader("📈 Per-Channel Results")
    st.dataframe(results_df, use_container_width=True)

    # ---------------- OVERALL RESULTS ----------------

    st.subheader("🌍 Overall Campaign Results")

    total_reach = results_df["Reach"].sum()
    total_responses = results_df["Responses"].sum()
    total_clicks = results_df["Clicks"].sum()
    total_visitors = results_df["Visitors"].sum()
    total_signups = results_df["Signups"].sum()
    total_minutes = results_df["Outreach Minutes"].sum()

    overall_response = (
        total_responses / total_reach * 100
        if total_reach else 0
    )

    overall_ctr = (
        total_clicks / total_reach * 100
        if total_reach else 0
    )

    overall_conversion = (
        total_signups / total_visitors * 100
        if total_visitors else 0
    )

    overall_dropoff = (
        (total_visitors - total_signups) / total_visitors * 100
        if total_visitors else 0
    )

    overall_effort = (
        total_minutes / total_signups
        if total_signups else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Reach", int(total_reach), "Target: 150")
    col2.metric("Responses", int(total_responses))
    col3.metric(
        "Response Rate",
        f"{overall_response:.2f}%",
        "Target: 10%"
    )

    col4, col5, col6 = st.columns(3)

    col4.metric("Clicks", int(total_clicks), "Target: 30")
    col5.metric("CTR", f"{overall_ctr:.2f}%", "Target: 20%")
    col6.metric("Visitors", int(total_visitors), "Planning target: 25")

    col7, col8, col9 = st.columns(3)

    col7.metric("Signups", int(total_signups), "Target: 5–8")
    col8.metric(
        "Signup Conversion",
        f"{overall_conversion:.2f}%",
        "Target: 20–32%"
    )
    col9.metric(
        "Funnel Drop-off",
        f"{overall_dropoff:.2f}%",
        "Target: 68–80%"
    )

    st.metric(
        "Effort per Signup",
        f"{overall_effort:.2f} minutes",
        "Track actual"
    )

    # ---------------- SIGNUP RECORDS ----------------

    st.subheader("👥 Registered Users")

    if not signups_df.empty:

        st.dataframe(
            signups_df.drop(columns=["session_id"]),
            use_container_width=True
        )

        csv_data = signups_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Signup Records",
            csv_data,
            "flownote_signups.csv",
            "text/csv"
        )

    else:
        st.info("No registrations yet.")

    # ---------------- DATABASE BACKUP ----------------

    st.subheader("💾 Database Backup")

    with open(DB_NAME, "rb") as file:
        database_data = file.read()

    st.download_button(
        "Download SQLite Database",
        database_data,
        "flownote.db",
        "application/octet-stream"
    )

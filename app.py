import streamlit as st
import sqlite3
import re
import uuid
import pandas as pd
from datetime import datetime

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="centered"
)

DB_NAME = "flownote.db"
CHANNELS = ["whatsapp", "instagram", "linkedin"]


# ==================================================
# DATABASE CONNECTION
# ==================================================

conn = sqlite3.connect(DB_NAME, check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS signups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    source TEXT DEFAULT 'direct',
    created_at TEXT,
    session_id TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS visitor_sessions (
    session_id TEXT NOT NULL,
    source TEXT NOT NULL,
    visited_at TEXT,
    PRIMARY KEY (session_id, source)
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

# Migrate older signups databases

signup_columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(signups)"
    ).fetchall()
]

if "session_id" not in signup_columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN session_id TEXT"
    )

if "source" not in signup_columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN source TEXT DEFAULT 'direct'"
    )

if "created_at" not in signup_columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN created_at TEXT"
    )

# Migrate older campaign metrics databases

metric_columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(campaign_metrics)"
    ).fetchall()
]

if "clicks" not in metric_columns:
    cursor.execute(
        "ALTER TABLE campaign_metrics ADD COLUMN clicks INTEGER DEFAULT 0"
    )

for channel in CHANNELS:
    cursor.execute("""
        INSERT OR IGNORE INTO campaign_metrics
        (source, reach, responses, clicks, outreach_minutes)
        VALUES (?, 0, 0, 0, 0)
    """, (channel,))

conn.commit()


# ==================================================
# SOURCE TRACKING
# ==================================================

source = str(
    st.query_params.get("utm_source", "direct")
).lower()

if source not in CHANNELS:
    source = "direct"


# ==================================================
# VISITOR TRACKING
# ==================================================

if "visitor_id" not in st.session_state:
    st.session_state.visitor_id = str(uuid.uuid4())

visitor_id = st.session_state.visitor_id

if source in CHANNELS:

    cursor.execute("""
        INSERT OR IGNORE INTO visitor_sessions
        (session_id, source, visited_at)
        VALUES (?, ?, ?)
    """, (
        visitor_id,
        source,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()


# ==================================================
# PUBLIC LANDING PAGE
# ==================================================

st.title("📝 FlowNote")

st.subheader("Your AI-Powered Meeting Assistant")

st.write("""
Make your meetings more productive and organized.

FlowNote helps you turn meeting information into
summaries, important discussion points and action items.
""")

st.markdown("---")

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

            # Prevent multiple registrations from one session

            cursor.execute("""
                SELECT id FROM signups
                WHERE session_id = ?
                AND source = ?
            """, (visitor_id, source))

            existing_session_signup = cursor.fetchone()

            if existing_session_signup:

                st.warning(
                    "You have already registered from this browser session."
                )

            else:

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
                        visitor_id
                    ))

                    conn.commit()

                    st.success(
                        "Registration successful! "
                        "Thank you for joining FlowNote."
                    )

                except sqlite3.IntegrityError:

                    st.warning(
                        "This email is already registered."
                    )


# ==================================================
# PRIVATE ADMIN DASHBOARD
# ==================================================

st.markdown("---")

with st.expander("Admin Login"):

    if not st.session_state.get("admin_logged_in", False):

        password = st.text_input(
            "Admin Password",
            type="password"
        )

        if st.button("Login"):

            admin_password = st.secrets.get(
                "ADMIN_PASSWORD", ""
            )

            if admin_password and password == admin_password:

                st.session_state.admin_logged_in = True
                st.rerun()

            else:

                st.error("Incorrect admin password.")

    else:

        st.header("📊 Growth Sprint Metrics")

        st.write(
            "Enter your actual campaign statistics for each channel."
        )


        # ==================================================
        # CAMPAIGN INPUTS
        # ==================================================

        cursor.execute("""
            SELECT source, reach, responses, clicks, outreach_minutes
            FROM campaign_metrics
        """)

        saved_metrics = {
            row[0]: row[1:]
            for row in cursor.fetchall()
        }

        with st.form("campaign_form"):

            inputs = {}

            for channel in CHANNELS:

                reach, responses, clicks, minutes = (
                    saved_metrics[channel]
                )

                st.subheader(channel.capitalize())

                col1, col2 = st.columns(2)

                with col1:

                    r = st.number_input(
                        "Reach",
                        min_value=0,
                        value=int(reach),
                        key=f"reach_{channel}"
                    )

                    resp = st.number_input(
                        "Responses",
                        min_value=0,
                        value=int(responses),
                        key=f"responses_{channel}"
                    )

                with col2:

                    click_count = st.number_input(
                        "Clicks",
                        min_value=0,
                        value=int(clicks),
                        key=f"clicks_{channel}"
                    )

                    mins = st.number_input(
                        "Outreach minutes",
                        min_value=0,
                        value=int(minutes),
                        key=f"minutes_{channel}"
                    )

                inputs[channel] = (
                    r, resp, click_count, mins
                )

            save = st.form_submit_button(
                "Save Campaign Metrics"
            )

            if save:

                invalid = any(
                    resp > reach or click_count > reach
                    for reach, resp, click_count, mins
                    in inputs.values()
                )

                if invalid:

                    st.error(
                        "Responses and clicks cannot exceed reach."
                    )

                else:

                    for channel, values in inputs.items():

                        cursor.execute("""
                            UPDATE campaign_metrics
                            SET reach=?,
                                responses=?,
                                clicks=?,
                                outreach_minutes=?
                            WHERE source=?
                        """, (*values, channel))

                    conn.commit()

                    st.success(
                        "Campaign metrics saved successfully!"
                    )

                    st.rerun()


        # ==================================================
        # FETCH METRICS
        # ==================================================

        report = []

        total_reach = 0
        total_responses = 0
        total_clicks = 0
        total_visitors = 0
        total_signups = 0
        total_minutes = 0

        for channel in CHANNELS:

            reach, responses, clicks, minutes = (
                saved_metrics[channel]
            )

            # Unique visitors

            cursor.execute("""
                SELECT COUNT(*)
                FROM visitor_sessions
                WHERE source=?
            """, (channel,))

            visitors = cursor.fetchone()[0]

            # Individual registrations

            cursor.execute("""
                SELECT COUNT(*)
                FROM signups
                WHERE LOWER(source)=?
            """, (channel,))

            signups = cursor.fetchone()[0]

            # Unique visitors who registered

            cursor.execute("""
                SELECT COUNT(DISTINCT session_id)
                FROM signups
                WHERE LOWER(source)=?
                AND session_id IS NOT NULL
                AND session_id != ''
            """, (channel,))

            converted_visitors = cursor.fetchone()[0]

            # Calculations

            response_rate = (
                responses / reach * 100
                if reach else 0
            )

            ctr = (
                clicks / reach * 100
                if reach else 0
            )

            conversion = (
                converted_visitors / visitors * 100
                if visitors else 0
            )

            dropoff = (
                (visitors - converted_visitors)
                / visitors * 100
                if visitors else 0
            )

            effort = (
                minutes / signups
                if signups else 0
            )

            report.append({
                "Channel": channel.capitalize(),
                "Reach": reach,
                "Responses": responses,
                "Clicks": clicks,
                "Visitors": visitors,
                "Signups": signups,
                "Response Rate (%)": round(response_rate, 2),
                "CTR (%)": round(ctr, 2),
                "Signup Conversion (%)": round(conversion, 2),
                "Funnel Drop-off (%)": round(dropoff, 2),
                "Effort / Signup (min)": round(effort, 2)
            })

            total_reach += reach
            total_responses += responses
            total_clicks += clicks
            total_visitors += visitors
            total_signups += signups
            total_minutes += minutes


        # ==================================================
        # PER CHANNEL RESULTS
        # ==================================================

        st.subheader("Per-Channel Results")

        st.dataframe(
            pd.DataFrame(report),
            use_container_width=True,
            hide_index=True
        )


        # ==================================================
        # OVERALL CALCULATIONS
        # ==================================================

        # Count unique converted visitors across all channels

        cursor.execute("""
            SELECT COUNT(DISTINCT session_id)
            FROM signups
            WHERE session_id IS NOT NULL
            AND session_id != ''
            AND LOWER(source) IN ('whatsapp', 'instagram', 'linkedin')
        """)

        total_converted = cursor.fetchone()[0]

        response_rate = (
            total_responses / total_reach * 100
            if total_reach else 0
        )

        ctr = (
            total_clicks / total_reach * 100
            if total_reach else 0
        )

        conversion = (
            total_converted / total_visitors * 100
            if total_visitors else 0
        )

        dropoff = (
            (total_visitors - total_converted)
            / total_visitors * 100
            if total_visitors else 0
        )

        effort = (
            total_minutes / total_signups
            if total_signups else 0
        )


        # ==================================================
        # DISPLAY ALL SIX METRICS
        # ==================================================

        st.subheader("Overall Growth Sprint Results")

        c1, c2, c3 = st.columns(3)

        c1.metric("Reach", total_reach)
        c2.metric("Responses", total_responses)
        c3.metric("Clicks", total_clicks)

        c1, c2, c3 = st.columns(3)

        c1.metric("Visitors", total_visitors)
        c2.metric("Signups", total_signups)
        c3.metric("Response Rate", f"{response_rate:.2f}%")

        c1, c2, c3 = st.columns(3)

        c1.metric("CTR", f"{ctr:.2f}%")
        c2.metric("Signup Conversion", f"{conversion:.2f}%")
        c3.metric("Funnel Drop-off", f"{dropoff:.2f}%")

        st.metric(
            "Effort per Signup",
            f"{effort:.2f} minutes"
        )


        # ==================================================
        # PRIVATE REGISTRATION RECORDS
        # ==================================================

        st.subheader("Private Registration Records")

        cursor.execute("""
            SELECT name, email, source, created_at
            FROM signups
            ORDER BY id DESC
        """)

        records = cursor.fetchall()

        st.metric(
            "Total Individual Registrations",
            len(records)
        )

        if records:

            st.dataframe(
                pd.DataFrame(
                    records,
                    columns=[
                        "Name",
                        "Email",
                        "Source",
                        "Date"
                    ]
                ),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No registrations yet.")


        # ==================================================
        # DATABASE BACKUP
        # ==================================================

        st.subheader("Download SQLite Database")

        backup_conn = sqlite3.connect(":memory:")

        conn.backup(backup_conn)

        database_bytes = backup_conn.serialize()

        backup_conn.close()

        st.download_button(
            label="Download flownote.db",
            data=database_bytes,
            file_name="flownote.db",
            mime="application/octet-stream"
        )


        # ==================================================
        # LOGOUT
        # ==================================================

        if st.button("Logout"):

            st.session_state.admin_logged_in = False
            st.rerun()


conn.close()

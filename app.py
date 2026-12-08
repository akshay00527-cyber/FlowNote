import streamlit as st
import sqlite3
import re
import uuid
from datetime import datetime
import pandas as pd

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="centered"
)

DB_NAME = "flownote.db"
CHANNELS = ["whatsapp", "instagram", "linkedin"]

# ---------------- DATABASE CONNECTION ----------------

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
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    source TEXT NOT NULL,
    visited_at TEXT,
    UNIQUE(session_id, source)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS campaign_metrics (
    source TEXT PRIMARY KEY,
    reach INTEGER DEFAULT 0,
    responses INTEGER DEFAULT 0,
    outreach_minutes INTEGER DEFAULT 0
)
""")

# Support an existing signups database
columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(signups)"
    ).fetchall()
]

if "session_id" not in columns:
    cursor.execute(
        "ALTER TABLE signups ADD COLUMN session_id TEXT"
    )

for channel in CHANNELS:
    cursor.execute("""
        INSERT OR IGNORE INTO campaign_metrics
        (source, reach, responses, outreach_minutes)
        VALUES (?, 0, 0, 0)
    """, (channel,))

conn.commit()

# ---------------- SOURCE TRACKING ----------------

if "traffic_source" not in st.session_state:

    incoming_source = str(
        st.query_params.get("utm_source", "direct")
    ).lower()

    if incoming_source not in CHANNELS:
        incoming_source = "direct"

    st.session_state.traffic_source = incoming_source

source = st.session_state.traffic_source

# ---------------- VISITOR TRACKING ----------------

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

# ---------------- PUBLIC LANDING PAGE ----------------

st.title("📝 FlowNote")

st.subheader("Your AI-Powered Meeting Assistant")

st.write("""
Make your meetings more productive and organized.

FlowNote helps you turn meeting information into
summaries, important discussion points and action items.
""")

st.markdown("---")

# ---------------- REGISTRATION FORM ----------------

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

                st.warning("This email is already registered.")

# ---------------- ADMIN DASHBOARD ----------------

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

        st.success("Admin Dashboard")

        st.header("📊 Growth Sprint Metrics")

        st.write(
            "Enter your actual campaign results for each channel."
        )

        # ---------------- CAMPAIGN INPUTS ----------------

        cursor.execute("""
            SELECT source, reach, responses, outreach_minutes
            FROM campaign_metrics
        """)

        saved_metrics = {
            row[0]: row[1:]
            for row in cursor.fetchall()
        }

        with st.form("campaign_form"):

            inputs = {}

            for channel in CHANNELS:

                reach, responses, minutes = saved_metrics[channel]

                st.subheader(channel.capitalize())

                col1, col2, col3 = st.columns(3)

                with col1:

                    r = st.number_input(
                        "Reach",
                        min_value=0,
                        value=int(reach),
                        key=f"reach_{channel}"
                    )

                with col2:

                    resp = st.number_input(
                        "Responses",
                        min_value=0,
                        value=int(responses),
                        key=f"responses_{channel}"
                    )

                with col3:

                    mins = st.number_input(
                        "Outreach minutes",
                        min_value=0,
                        value=int(minutes),
                        key=f"minutes_{channel}"
                    )

                inputs[channel] = (r, resp, mins)

            save = st.form_submit_button("Save Campaign Metrics")

            if save:

                if any(
                    resp > reach
                    for reach, resp, mins in inputs.values()
                ):

                    st.error("Responses cannot exceed reach.")

                else:

                    for channel, values in inputs.items():

                        cursor.execute("""
                            UPDATE campaign_metrics
                            SET reach=?, responses=?, outreach_minutes=?
                            WHERE source=?
                        """, (*values, channel))

                    conn.commit()

                    st.success("Campaign metrics saved!")
                    st.rerun()

        # ---------------- FETCH VISITOR DATA ----------------

        cursor.execute("""
            SELECT source, COUNT(*)
            FROM visitor_sessions
            GROUP BY source
        """)

        visitor_counts = dict(cursor.fetchall())

        # Count unique visitors who registered
        cursor.execute("""
            SELECT v.source, COUNT(DISTINCT v.session_id)
            FROM visitor_sessions v
            INNER JOIN signups s
                ON s.session_id = v.session_id
                AND s.source = v.source
            GROUP BY v.source
        """)

        converted_counts = dict(cursor.fetchall())

        # ---------------- PER-CHANNEL RESULTS ----------------

        st.subheader("Per-Channel Results")

        report = []

        totals = {
            "reach": 0,
            "responses": 0,
            "visitors": 0,
            "signups": 0,
            "minutes": 0
        }

        for channel in CHANNELS:

            reach, responses, minutes = saved_metrics[channel]

            visitors = visitor_counts.get(channel, 0)
            signups = converted_counts.get(channel, 0)

            response_rate = (
                responses / reach * 100 if reach else 0
            )

            # Visitors are used as a landing-page click proxy
            ctr = (
                visitors / reach * 100 if reach else 0
            )

            conversion = (
                signups / visitors * 100 if visitors else 0
            )

            dropoff = (
                (visitors - signups) / visitors * 100
                if visitors else 0
            )

            effort = (
                minutes / signups if signups else 0
            )

            report.append({
                "Channel": channel.capitalize(),
                "Reach": reach,
                "Responses": responses,
                "Visitors": visitors,
                "Signups": signups,
                "Response Rate (%)": round(response_rate, 2),
                "CTR (%)": round(ctr, 2),
                "Signup Conversion (%)": round(conversion, 2),
                "Funnel Drop-off (%)": round(dropoff, 2),
                "Effort / Signup (min)": round(effort, 2)
            })

            totals["reach"] += reach
            totals["responses"] += responses
            totals["visitors"] += visitors
            totals["signups"] += signups
            totals["minutes"] += minutes

        st.dataframe(
            pd.DataFrame(report),
            use_container_width=True,
            hide_index=True
        )

        # ---------------- OVERALL RESULTS ----------------

        st.subheader("Overall Growth Sprint Results")

        reach = totals["reach"]
        responses = totals["responses"]
        visitors = totals["visitors"]
        signups = totals["signups"]
        minutes = totals["minutes"]

        response_rate = (
            responses / reach * 100 if reach else 0
        )

        ctr = (
            visitors / reach * 100 if reach else 0
        )

        conversion = (
            signups / visitors * 100 if visitors else 0
        )

        dropoff = (
            (visitors - signups) / visitors * 100
            if visitors else 0
        )

        effort = (
            minutes / signups if signups else 0
        )

        c1, c2, c3 = st.columns(3)

        c1.metric("Reach", reach)
        c2.metric("Responses", responses)
        c3.metric("Visitors", visitors)

        c1, c2, c3 = st.columns(3)

        c1.metric("Signups", signups)
        c2.metric("Response Rate", f"{response_rate:.2f}%")
        c3.metric("CTR", f"{ctr:.2f}%")

        c1, c2, c3 = st.columns(3)

        c1.metric("Signup Conversion", f"{conversion:.2f}%")
        c2.metric("Funnel Drop-off", f"{dropoff:.2f}%")
        c3.metric("Effort / Signup", f"{effort:.2f} min")

        st.caption(
            "Conversion counts unique browser sessions that registered. "
            "Multiple registrations in one browser session count as "
            "one converted visitor. CTR uses landing-page visits as "
            "a proxy for clicks, not actual link clicks."
        )

        # ---------------- PRIVATE REGISTRATION RECORDS ----------------

        st.subheader("Private Registration Records")

        cursor.execute("""
            SELECT name, email, source, created_at
            FROM signups
            ORDER BY id DESC
        """)

        records = cursor.fetchall()

        st.metric("Total Individual Registrations", len(records))

        if records:

            st.dataframe(
                pd.DataFrame(
                    records,
                    columns=["Name", "Email", "Source", "Date"]
                ),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No registrations yet.")

        # ---------------- DATABASE BACKUP ----------------

        st.subheader("Download SQLite Database")

        backup_conn = sqlite3.connect(":memory:")
        conn.backup(backup_conn)

        database_bytes = backup_conn.serialize()
        backup_conn.close()

        st.download_button(
            "Download flownote.db",
            data=database_bytes,
            file_name="flownote.db",
            mime="application/octet-stream"
        )

        # ---------------- LOGOUT ----------------

        if st.button("Logout"):

            st.session_state.admin_logged_in = False
            st.rerun()

conn.close()

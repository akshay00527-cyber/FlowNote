import streamlit as st
import sqlite3
import re

# Page configuration
st.set_page_config(
    page_title="FlowNote - AI Meeting Assistant",
    page_icon="📝",
    layout="wide"
)

# Database connection
conn = sqlite3.connect("flownote.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    source TEXT
)
""")

conn.commit()

# Get marketing source from UTM link
params = st.query_params
source = params.get("utm_source", "direct")

# Website design
st.markdown("""
<style>
.main {
    background-color: #f8faff;
}
.hero {
    text-align: center;
    padding: 45px 10px;
}
.hero h1 {
    font-size: 48px;
    color: #2446a8;
}
.hero p {
    font-size: 20px;
    color: #555;
}
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="hero">
    <h1>FlowNote 📝</h1>
    <h2>Your AI-Powered Meeting Assistant</h2>
    <p>Turn long meeting discussions into clear summaries,
    important decisions and actionable tasks.</p>
</div>
""", unsafe_allow_html=True)

st.divider()

# Features
st.subheader("✨ What FlowNote Offers")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📝 Meeting Summaries")
    st.write("Convert long meeting discussions into short summaries.")

with col2:
    st.markdown("### ✅ Action Items")
    st.write("Identify important tasks and follow-up activities.")

with col3:
    st.markdown("### 💡 Key Decisions")
    st.write("Keep track of important decisions made during meetings.")

st.divider()

# How it works
st.subheader("How It Works")

st.write("""
1. Enter or upload your meeting transcript.
2. Let FlowNote generate a summary.
3. Review important points and action items.
""")

st.divider()

# Signup form
st.header("🚀 Get Early Access to FlowNote")

st.write("Register for free early access to our product.")

with st.form("signup_form"):

    name = st.text_input("Full Name")

    email = st.text_input("Email Address")

    submitted = st.form_submit_button("Sign Up for Free")

    if submitted:

        if not name.strip() or not email.strip():
            st.error("Please enter your name and email.")

        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            st.error("Please enter a valid email address.")

        else:
            try:
                cursor.execute(
                    "INSERT INTO users (name, email, source) VALUES (?, ?, ?)",
                    (name.strip(), email.strip().lower(), source)
                )

                conn.commit()

                st.success("Congratulations! Your registration is successful.")

            except sqlite3.IntegrityError:
                st.warning("This email is already registered.")

# Footer
st.divider()

st.markdown("""
<center>
    <h3>FlowNote</h3>
    <p>Make Every Meeting More Productive.</p>
    <p>© 2026 FlowNote. All rights reserved.</p>
</center>
""", unsafe_allow_html=True)

conn.close()
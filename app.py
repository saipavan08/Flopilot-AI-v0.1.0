"""
Flopilot AI - Interactive Zoom & Gmail Meeting Scheduler
=========================================================
A user-friendly Streamlit UI for scheduling Zoom meetings and sending invites.

Run:
    streamlit run app.py
"""

import streamlit as st
import json
import os
import sys
from datetime import datetime, timedelta
from agent import ZoomMailBot, check_required_env_vars

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Flopilot AI - Meeting Scheduler",
    page_icon="📹",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
    }
    .info-box {
        background-color: #e3f2fd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #2196f3;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #e8f5e9;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #4caf50;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3e0;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ff9800;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #ffebee;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #f44336;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE & INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════════
if "bot" not in st.session_state:
    try:
        check_required_env_vars()
        st.session_state.bot = ZoomMailBot()
        st.session_state.initialized = True
    except RuntimeError as e:
        st.session_state.initialized = False
        st.session_state.error = str(e)

if "meeting_created" not in st.session_state:
    st.session_state.meeting_created = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ══════════════════════════════════════════════════════════════════════════════
#  HEADER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div style='text-align: center; padding: 2rem;'>
    <h1>📹 Flopilot AI Meeting Scheduler</h1>
    <p style='color: #666; font-size: 1.1rem;'>Schedule Zoom meetings and send invites automatically</p>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  CHECK INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.initialized:
    st.markdown("""
    <div class='error-box'>
        <h3>⚠️ Configuration Error</h3>
        <p>Missing required environment variables. Please ensure all of the following are set:</p>
        <ul>
            <li>OPENAI_API_KEY</li>
            <li>ZOOM_ACCOUNT_ID, ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_USER_EMAIL</li>
            <li>GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN, GMAIL_SENDER_EMAIL</li>
        </ul>
        <details>
            <summary>Full error message</summary>
            <p><code>{}</code></p>
        </details>
    </div>
    """.format(st.session_state.error), unsafe_allow_html=True)
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN TABS
# ══════════════════════════════════════════════════════════════════════════════
tab1, tab2, tab3 = st.tabs(["🤖 AI Assistant", "📅 Form Builder", "📜 Chat History"])

# ════════════════════════════════════════════════════════════════════════════════
#  TAB 1: AI ASSISTANT (NATURAL LANGUAGE)
# ════════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### 💬 Tell the AI what you need")
    st.markdown("""
    <div class='info-box'>
        <p><strong>Examples:</strong></p>
        <ul>
            <li>"Schedule a team meeting tomorrow at 2pm for 1 hour with alice@example.com and bob@example.com"</li>
            <li>"Create a Python training session next Monday at 10am for 2 hours, send invite to team@company.com"</li>
            <li>"Book a 30-minute sync with john@example.com in 1 hour"</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # Chat input
    user_input = st.text_area(
        label="Your request:",
        placeholder="Describe the meeting you want to schedule...",
        height=100,
        key="ai_input"
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        submit_ai = st.button("🚀 Schedule Meeting", use_container_width=True)
    with col2:
        clear_history = st.button("🗑️ Clear History", use_container_width=True)

    if clear_history:
        st.session_state.chat_history = []
        st.session_state.bot.reset()
        st.success("✅ Conversation cleared!")
        st.rerun()

    if submit_ai and user_input:
        # Add to chat history
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input,
            "timestamp": datetime.now()
        })

        with st.spinner("⏳ Processing your request..."):
            try:
                response = st.session_state.bot.chat(user_input)
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": response,
                    "timestamp": datetime.now()
                })
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

    # Display chat history
    if st.session_state.chat_history:
        st.markdown("### Conversation Log")
        for i, msg in enumerate(st.session_state.chat_history):
            with st.container():
                if msg["role"] == "user":
                    st.markdown(f"""
                    <div style='background: #e3f2fd; padding: 1rem; border-radius: 0.5rem; margin: 0.5rem 0;'>
                        <p><strong>👤 You ({msg['timestamp'].strftime('%H:%M')})</strong></p>
                        <p>{msg['content']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style='background: #f5f5f5; padding: 1rem; border-radius: 0.5rem; margin: 0.5rem 0;'>
                        <p><strong>🤖 Bot ({msg['timestamp'].strftime('%H:%M')})</strong></p>
                        <p>{msg['content']}</p>
                    </div>
                    """, unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
#  TAB 2: FORM BUILDER (STRUCTURED INPUT)
# ════════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### 📋 Schedule a Meeting (Structured Form)")
    st.markdown("""
    <div class='info-box'>
        <p>Fill out the form below to schedule a meeting with all details.</p>
    </div>
    """, unsafe_allow_html=True)

    # Meeting details
    col1, col2 = st.columns([1, 1])
    with col1:
        meeting_topic = st.text_input(
            "Meeting Title",
            placeholder="e.g., Team Standup",
            key="form_topic"
        )
    with col2:
        meeting_duration = st.number_input(
            "Duration (minutes)",
            min_value=15,
            max_value=1440,
            value=60,
            step=15,
            key="form_duration"
        )

    # Date and time selection
    col1, col2 = st.columns([1, 1])
    with col1:
        meeting_date = st.date_input(
            "Meeting Date",
            value=datetime.now().date(),
            key="form_date"
        )
    with col2:
        meeting_time = st.time_input(
            "Meeting Time (UTC)",
            value=datetime.now().time(),
            key="form_time"
        )

    # Attendees
    attendees_input = st.text_area(
        "Attendees (one email per line or comma-separated)",
        placeholder="alice@example.com\nbob@example.com\ncarol@example.com",
        height=80,
        key="form_attendees"
    )

    # Meeting agenda
    meeting_agenda = st.text_area(
        "Agenda (optional)",
        placeholder="What will be discussed in this meeting?",
        height=80,
        key="form_agenda"
    )

    # Timezone selection
    timezone = st.selectbox(
        "Timezone",
        [
            "UTC", "EST", "CST", "MST", "PST", "GMT",
            "CET", "IST", "JST", "AEST"
        ],
        key="form_timezone"
    )

    # Submit button
    if st.button("✅ Schedule & Send Invites", use_container_width=True):
        # Validate inputs
        errors = []
        if not meeting_topic:
            errors.append("Meeting title is required")
        if not attendees_input:
            errors.append("At least one attendee email is required")

        if errors:
            for error in errors:
                st.error(f"❌ {error}")
        else:
            # Parse attendees
            attendees = [e.strip() for e in attendees_input.replace("\n", ",").split(",")]
            attendees = [e for e in attendees if e]

            # Create natural language request
            dt_str = f"{meeting_date} at {meeting_time.strftime('%I:%M %p')}"
            attendees_str = ", ".join(attendees)
            
            nl_request = (
                f"Schedule a meeting titled '{meeting_topic}' "
                f"on {meeting_date.strftime('%A, %B %d, %Y')} at {meeting_time.strftime('%I:%M %p')} "
                f"for {meeting_duration} minutes in {timezone} timezone. "
                f"Send invites to: {attendees_str}."
            )
            if meeting_agenda:
                nl_request += f" Agenda: {meeting_agenda}"

            st.session_state.chat_history.append({
                "role": "user",
                "content": nl_request,
                "timestamp": datetime.now()
            })

            with st.spinner("⏳ Scheduling meeting..."):
                try:
                    response = st.session_state.bot.chat(nl_request)
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": response,
                        "timestamp": datetime.now()
                    })
                    st.success("✅ Meeting scheduled successfully!")
                    st.info(f"Response:\n{response}")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

# ════════════════════════════════════════════════════════════════════════════════
#  TAB 3: CONVERSATION HISTORY
# ════════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 📜 Full Conversation History")

    if not st.session_state.chat_history:
        st.info("No messages yet. Start a conversation in the AI Assistant tab!")
    else:
        for msg in st.session_state.chat_history:
            with st.expander(f"{msg['role'].upper()} - {msg['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}"):
                st.write(msg['content'])

        # Export history
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("📋 Copy as JSON"):
                json_export = json.dumps(st.session_state.chat_history, default=str, indent=2)
                st.code(json_export, language="json")

        with col2:
            if st.button("🗑️ Delete All History"):
                st.session_state.chat_history = []
                st.success("History cleared!")
                st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
#  FOOTER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #999; font-size: 0.9rem; padding: 1rem;'>
    <p>🚀 <strong>Flopilot AI Meeting Scheduler</strong> v1.0</p>
    <p>Schedule Zoom meetings and send Gmail invites with AI assistance</p>
    <p>Built with Streamlit, OpenAI, Zoom API, and Gmail API</p>
</div>
""", unsafe_allow_html=True)

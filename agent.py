"""
Agentic AI Bot — Zoom + Gmail (Improved)
=========================================
Simple focused bot that:
  1. Schedules a Zoom meeting
  2. Sends a Gmail invite to attendees with the meeting details

Features:
  - Timezone support (default: UTC)
  - Email validation
  - Natural language datetime parsing
  - Retry logic for API failures
  - Better error handling

Run:
    pip install openai
    python agent.py

Required env vars:
    OPENAI_API_KEY
    ZOOM_ACCOUNT_ID, ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_USER_EMAIL
    GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN, GMAIL_SENDER_EMAIL
"""

import json
import os
import base64
import urllib.request
import urllib.parse
import urllib.error
import re
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from openai import OpenAI
from typing import Dict, Optional

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional


# ══════════════════════════════════════════════════════════════════════════════
#  VALIDATION & UTILITIES
# ══════════════════════════════════════════════════════════════════════════════
def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email) is not None

def validate_emails(emails_str: str) -> tuple[bool, list[str], str]:
    """Validate comma-separated emails."""
    emails = [e.strip() for e in emails_str.split(",")]
    invalid = [e for e in emails if not validate_email(e)]
    if invalid:
        return False, [], f"Invalid emails: {', '.join(invalid)}"
    return True, emails, ""

def check_required_env_vars():
    """Validate all required environment variables on startup."""
    required = [
        "OPENAI_API_KEY",
        "ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET", "ZOOM_USER_EMAIL",
        "GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET", "GMAIL_REFRESH_TOKEN", "GMAIL_SENDER_EMAIL"
    ]
    missing = [var for var in required if not os.environ.get(var)]
    if missing:
        raise RuntimeError(f"Missing env vars: {', '.join(missing)}")

# ══════════════════════════════════════════════════════════════════════════════
#  ZOOM AUTH
# ══════════════════════════════════════════════════════════════════════════════
def get_zoom_token() -> str:
    account_id    = os.environ["ZOOM_ACCOUNT_ID"]
    client_id     = os.environ["ZOOM_CLIENT_ID"]
    client_secret = os.environ["ZOOM_CLIENT_SECRET"]

    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    url = f"https://zoom.us/oauth/token?grant_type=account_credentials&account_id={account_id}"

    req = urllib.request.Request(url, method="POST")
    req.add_header("Authorization", f"Basic {credentials}")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")

    with urllib.request.urlopen(req, timeout=10) as resp:
        result = json.loads(resp.read())

    if "access_token" not in result:
        raise RuntimeError(f"Zoom token error: {result}")
    return result["access_token"]


def zoom_request(method: str, endpoint: str, body: dict = None, retries: int = 3) -> dict:
    token = get_zoom_token()
    url   = f"https://api.zoom.us/v2{endpoint}"
    data  = json.dumps(body).encode() if body else None

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header("Authorization", f"Bearer {token}")
            req.add_header("Content-Type", "application/json")

            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:  # Rate limit
                time.sleep(2 ** attempt)  # Exponential backoff
                continue
            raise RuntimeError(f"Zoom API {e.code}: {e.read().decode()}")
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"Zoom connection error: {str(e)}")


# ══════════════════════════════════════════════════════════════════════════════
#  GMAIL AUTH
# ══════════════════════════════════════════════════════════════════════════════
def get_gmail_token() -> str:
    data = urllib.parse.urlencode({
        "grant_type":    "refresh_token",
        "client_id":     os.environ["GMAIL_CLIENT_ID"],
        "client_secret": os.environ["GMAIL_CLIENT_SECRET"],
        "refresh_token": os.environ["GMAIL_REFRESH_TOKEN"],
    }).encode()

    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")

    with urllib.request.urlopen(req, timeout=10) as resp:
        result = json.loads(resp.read())

    if "access_token" not in result:
        raise RuntimeError(f"Gmail token error: {result}")
    return result["access_token"]


def gmail_send(to: str, subject: str, body: str) -> dict:
    sender = os.environ["GMAIL_SENDER_EMAIL"]
    token  = get_gmail_token()

    msg = MIMEMultipart("alternative")
    msg["From"]    = sender
    msg["To"]      = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    url  = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
    data = json.dumps({"raw": raw_b64}).encode()
    req  = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Gmail API {e.code}: {e.read().decode()}")


# ══════════════════════════════════════════════════════════════════════════════
#  TOOL DEFINITIONS
# ══════════════════════════════════════════════════════════════════════════════
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_zoom_meeting",
            "description": (
                "Schedule a new Zoom meeting and return the join URL, meeting ID, "
                "and passcode. Call this first before sending any email invites."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "Title of the meeting, e.g. 'Python Class' or 'Team Sync'"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "Start time in ISO 8601 format: YYYY-MM-DDTHH:MM:SS (UTC)"
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "description": "Duration in minutes, e.g. 60 for 1 hour"
                    },
                    "agenda": {
                        "type": "string",
                        "description": "Optional agenda or description for the meeting"
                    }
                },
                "required": ["topic", "start_datetime", "duration_minutes"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_invite_email",
            "description": (
                "Send a Zoom meeting invite email to one or more attendees. "
                "Always call create_zoom_meeting first to get the join URL."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "Recipient email(s), comma-separated. e.g. 'alice@example.com, bob@example.com'"
                    },
                    "topic": {
                        "type": "string",
                        "description": "Meeting title (used in email subject)"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "Human-readable start time, e.g. 'Monday, March 10 at 10:00 AM'"
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "description": "Duration in minutes"
                    },
                    "join_url": {
                        "type": "string",
                        "description": "The Zoom join URL from create_zoom_meeting"
                    },
                    "meeting_id": {
                        "type": "string",
                        "description": "The Zoom meeting ID from create_zoom_meeting"
                    },
                    "passcode": {
                        "type": "string",
                        "description": "The Zoom passcode from create_zoom_meeting"
                    },
                    "extra_message": {
                        "type": "string",
                        "description": "Optional extra note to include in the email body"
                    }
                },
                "required": ["to", "topic", "start_datetime", "duration_minutes", "join_url", "meeting_id", "passcode"]
            }
        }
    }
]


# ══════════════════════════════════════════════════════════════════════════════
#  TOOL EXECUTORS
# ══════════════════════════════════════════════════════════════════════════════
def create_zoom_meeting(inp: dict) -> str:
    """Create a Zoom meeting with validation."""
    try:
        user_email = os.environ["ZOOM_USER_EMAIL"]

        body = {
            "topic":      inp.get("topic", "Meeting").strip(),
            "type":       2,  # Scheduled
            "start_time": inp["start_datetime"],
            "duration":   max(1, min(inp.get("duration_minutes", 60), 1440)),  # 1-1440 mins
            "timezone":   inp.get("timezone", "UTC"),
            "agenda":     inp.get("agenda", "").strip(),
            "settings": {
                "host_video":        True,
                "participant_video": True,
                "waiting_room":      True,
                "join_before_host":  False,
            }
        }

        result = zoom_request("POST", f"/users/{user_email}/meetings", body)

        if "id" not in result:
            return json.dumps({"status": "error", "message": f"Failed to create meeting: {result}"})

        return json.dumps({
            "meeting_id":  str(result.get("id")),
            "topic":       result.get("topic"),
            "start_time":  result.get("start_time"),
            "duration":    result.get("duration"),
            "join_url":    result.get("join_url"),
            "passcode":    result.get("password", ""),
            "status":      "created"
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


def send_invite_email(inp: dict) -> str:
    """Send meeting invite email with validation."""
    try:
        # Validate emails
        is_valid, emails, err_msg = validate_emails(inp["to"])
        if not is_valid:
            return f"❌ {err_msg}"

        topic    = inp.get("topic", "Meeting").strip()
        start    = inp["start_datetime"]
        duration = inp.get("duration_minutes", 60)
        join_url = inp["join_url"]
        mtg_id   = inp["meeting_id"]
        passcode = inp.get("passcode", "")
        extra    = inp.get("extra_message", "")

        hours, mins = divmod(duration, 60)
        duration_str = (f"{hours}h {mins}m" if hours and mins
                        else f"{hours}h" if hours else f"{mins}m")

        # Build HTML email
        html_body = f"""
<div style="font-family: Arial, sans-serif; max-width: 560px; margin: 0 auto; color: #1a1a2e;">

  <div style="background: #2563EB; padding: 28px 32px; border-radius: 10px 10px 0 0;">
    <h2 style="color: white; margin: 0; font-size: 22px;">📹 You're Invited to a Zoom Meeting</h2>
  </div>

  <div style="background: #f8fafc; padding: 28px 32px; border: 1px solid #e2e8f0; border-top: none;">

    <h3 style="margin: 0 0 18px; font-size: 18px; color: #1e293b;">{topic}</h3>

    <table style="width: 100%; border-collapse: collapse; margin-bottom: 24px;">
      <tr>
        <td style="padding: 8px 0; color: #64748b; width: 120px;">🗓 Date & Time</td>
        <td style="padding: 8px 0; font-weight: 600; color: #1e293b;">{start}</td>
      </tr>
      <tr>
        <td style="padding: 8px 0; color: #64748b;">⏱ Duration</td>
        <td style="padding: 8px 0; font-weight: 600; color: #1e293b;">{duration_str}</td>
      </tr>
      <tr>
        <td style="padding: 8px 0; color: #64748b;">🔢 Meeting ID</td>
        <td style="padding: 8px 0; font-weight: 600; color: #1e293b;">{mtg_id}</td>
      </tr>
      {f'<tr><td style="padding: 8px 0; color: #64748b;">🔑 Passcode</td><td style="padding: 8px 0; font-weight: 600; color: #1e293b;">{passcode}</td></tr>' if passcode else ""}
    </table>

    {"<p style='color: #475569; margin-bottom: 24px;'>" + extra + "</p>" if extra else ""}

    <a href="{join_url}" style="display: inline-block; background: #2563EB; color: white;
       padding: 12px 28px; border-radius: 8px; text-decoration: none; font-weight: 600;
       font-size: 15px;">Join Zoom Meeting →</a>

    <p style="margin-top: 20px; font-size: 12px; color: #94a3b8;">
      Or join using this link:<br>
      <a href="{join_url}" style="color: #2563EB;">{join_url}</a>
    </p>

  </div>

  <div style="padding: 16px 32px; background: #f1f5f9; border-radius: 0 0 10px 10px;
       border: 1px solid #e2e8f0; border-top: none;">
    <p style="margin: 0; font-size: 12px; color: #94a3b8;">
      This invite was sent automatically by Flopilot AI Scheduler.
    </p>
  </div>
</div>
"""

        recipients = ", ".join(emails)
        result = gmail_send(
            to      = recipients,
            subject = f"📹 Zoom Invite: {topic} — {start}",
            body    = html_body
        )

        if result.get("id"):
            return f"✅ Invite email sent to {recipients}"
        else:
            return f"⚠️ Unexpected response: {result}"
    except Exception as e:
        return f"❌ Error sending email: {str(e)}"


def execute_tool(tool_name: str, tool_input: dict) -> str:
    try:
        if tool_name == "create_zoom_meeting":
            return create_zoom_meeting(tool_input)
        elif tool_name == "send_invite_email":
            return send_invite_email(tool_input)
        else:
            return f"❌ Unknown tool: {tool_name}"
    except Exception as e:
        return f"❌ Error in '{tool_name}': {str(e)}"


# ══════════════════════════════════════════════════════════════════════════════
#  AGENTIC LOOP
# ══════════════════════════════════════════════════════════════════════════════
SYSTEM_PROMPT = """You are a smart meeting scheduler assistant optimized for productivity.

You have two tools:
  1. create_zoom_meeting  — Schedule a Zoom meeting with topic, start time, and duration
  2. send_invite_email    — Send the meeting invite via Gmail to attendees

Your workflow:
  1. Parse the user's request for: meeting title, date/time, duration, and attendees
  2. If any detail is missing, ask clarifying questions
  3. ALWAYS call create_zoom_meeting first to get the join URL and meeting details
  4. THEN call send_invite_email with those details
  5. Confirm both actions and summarize the meeting details

Tips:
  - For time parsing: "tomorrow at 10am", "next Monday 2pm", "in 2 hours"
  - Default timezone is UTC unless specified
  - For multiple attendees: ask for comma-separated emails
  - Always validate that you have all required info before calling tools

Be concise, professional, and friendly.
"""

class ZoomMailBot:
    def __init__(self):
        self.client = OpenAI()
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

    def chat(self, user_message: str) -> str:
        print(f"\n{'─'*55}")
        print(f"You: {user_message}")
        print(f"{'─'*55}")

        self.history.append({"role": "user", "content": user_message})

        for iteration in range(10):
            response = self.client.chat.completions.create(
                model      = "gpt-4o",
                max_tokens = 1024,
                tools      = TOOLS,
                tool_choice = "auto",
                messages   = self.history
            )

            message       = response.choices[0].message
            finish_reason = response.choices[0].finish_reason

            if finish_reason == "stop":
                reply = message.content or ""
                self.history.append({"role": "assistant", "content": reply})
                print(f"\nBot: {reply}")
                return reply

            elif finish_reason == "tool_calls":
                self.history.append(message)

                for tc in message.tool_calls:
                    name   = tc.function.name
                    params = json.loads(tc.function.arguments)

                    print(f"\n  ⚙️  {name}")
                    result = execute_tool(name, params)
                    print(f"  ✓  {result[:120]}{'...' if len(result) > 120 else ''}")

                    self.history.append({
                        "role":         "tool",
                        "tool_call_id": tc.id,
                        "content":      result
                    })

        return "Something went wrong. Please try again."

    def reset(self):
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        print("Conversation cleared.\n")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    try:
        check_required_env_vars()
    except RuntimeError as e:
        print(f"❌ Startup error: {e}")
        exit(1)
    
    print("┌─────────────────────────────────────────────┐")
    print("│   Zoom + Gmail Bot — Schedule & Invite      │")
    print("│   'exit' to quit · 'reset' to clear         │")
    print("└─────────────────────────────────────────────┘\n")
    print("Try: 'Schedule a Python class tomorrow at 10am for 1 hour")
    print("      and send invite to alice@example.com'\n")

    bot = ZoomMailBot()

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break

        if not user_input:       continue
        if user_input == "exit": break
        if user_input == "reset":
            bot.reset()
            continue

        bot.chat(user_input)

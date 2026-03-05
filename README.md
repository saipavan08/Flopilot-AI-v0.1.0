# 📹 Flopilot AI - Agentic Meeting Scheduler

An intelligent AI-powered meeting scheduler that **schedules Zoom meetings** and **sends Gmail invites** with natural language processing. Choose between a user-friendly web UI or a CLI interface.

## ✨ Features

- 🤖 **Natural Language Processing** - "Schedule a meeting tomorrow at 10am for 1 hour"
- 📹 **Zoom Integration** - Automatically creates meetings with join URLs and passcodes
- 📧 **Gmail Integration** - Sends beautifully formatted meeting invites
- 🎨 **Web UI (Streamlit)** - Intuitive interface with AI Assistant and Form Builder
- 💬 **CLI Interface** - Conversational mode for power users
- ✅ **Email Validation** - Prevents sending to invalid addresses
- 🔄 **Retry Logic** - Automatic retries with exponential backoff
- 🌍 **Timezone Support** - Handle meetings across timezones

## 📋 Prerequisites

- Python 3.8+
- OpenAI API key
- Zoom OAuth credentials
- Gmail OAuth credentials

## 🚀 Quick Start

### 1️⃣ Installation

```bash
# Clone or navigate to the project
cd "C:\Users\gopisetty\OneDrive\Desktop\Flopilot AI"

# Install dependencies
pip install -r requirements.txt
```

### 2️⃣ Setup Gmail OAuth

Gmail requires a one-time setup to generate a refresh token:

```bash
# Set your Gmail client credentials
export GMAIL_CLIENT_ID="your-client-id"
export GMAIL_CLIENT_SECRET="your-client-secret"

# Run the setup script
python setup_gmail.py
```

This will:
1. Open your browser
2. Ask you to log in with Google
3. Display your `GMAIL_REFRESH_TOKEN` to save

### 3️⃣ Configure Environment Variables

Create a `.env` file (or set as environment variables):

```bash
# Copy the example
copy .env.example .env

# Edit .env and add your credentials:
OPENAI_API_KEY=sk-...
ZOOM_ACCOUNT_ID=...
ZOOM_CLIENT_ID=...
ZOOM_CLIENT_SECRET=...
ZOOM_USER_EMAIL=...
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
GMAIL_REFRESH_TOKEN=...
GMAIL_SENDER_EMAIL=...
```

Or set as environment variables in PowerShell:
```powershell
$env:OPENAI_API_KEY = "sk-..."
$env:ZOOM_ACCOUNT_ID = "..."
# ... etc
```

### 4️⃣ Run the UI

```bash
streamlit run app.py
```

Visit `http://localhost:8501` in your browser. You'll see:
- **🤖 AI Assistant** - Natural language scheduling
- **📅 Form Builder** - Structured form input
- **📜 Chat History** - View all messages

Or run the CLI:

```bash
python agent.py
```

## 📖 Usage Examples

### Via Streamlit UI

**AI Assistant Tab:**
```
"Schedule a team sync tomorrow at 2pm for 1 hour with alice@example.com, bob@example.com"
```

**Form Builder Tab:**
- Title: "Team Standup"
- Date: March 15, 2024
- Time: 10:00 AM
- Duration: 30 minutes
- Attendees: alice@example.com, bob@example.com
- Click: ✅ Schedule & Send Invites

### Via CLI

```bash
python agent.py

You: Schedule a Python class tomorrow at 10am for 1 hour and send invite to alice@example.com

Bot: I'll schedule the Zoom meeting and send an invite.
  ⚙️  create_zoom_meeting
  ✓  ✅ Meeting created (ID: 123456789)
  ⚙️  send_invite_email  
  ✓  ✅ Invite email sent to alice@example.com
```

## 🔧 Configuration Details

### Zoom Setup
1. Create an app at [Zoom Marketplace](https://marketplace.zoom.us/apps)
2. Use Account-Level OAuth (Credential Type: Account)
3. Copy: Account ID, Client ID, Client Secret
4. Add your Zoom email

### Gmail Setup
1. Create OAuth 2.0 credentials at [Google Cloud Console](https://console.cloud.google.com)
2. OAuth consent screen → Add test user
3. Create OAuth 2.0 Client ID (Desktop app)
4. Run `python setup_gmail.py` to get refresh token

### OpenAI Setup
1. Get API key from [OpenAI Platform](https://platform.openai.com/api-keys)
2. Ensure you have GPT-4 access (or change to `gpt-3.5-turbo` in code)

## 📊 Architecture

```
┌─────────────────────────────────────────────────────┐
│              Streamlit Web UI (app.py)              │
│  [AI Assistant] [Form Builder] [Chat History]       │
└──────────────────┬──────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────┐
│         AI Agent & Tool Executor (agent.py)         │
│  ├─ Zoom API Integration                            │
│  ├─ Gmail API Integration                           │
│  ├─ Email Validation                                │
│  └─ Retry Logic & Error Handling                    │
└──────────────────┬──────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
    ┌───▼────┐          ┌────▼──┐
    │  Zoom  │          │ Gmail │
    │  API   │          │  API  │
    └────────┘          └───────┘
```

## 🎨 UI Features

### AI Assistant
- Natural language understanding
- Real-time conversation
- Example prompts provided
- Clear error messages

### Form Builder
- Intuitive field inputs
- Date/time pickers
- Multiple attendee support
- Timezone selection
- Agenda notes

### Chat History
- Full conversation transcript
- Export as JSON
- Delete history option

## 🛡️ Error Handling

The system handles:
- ❌ Invalid email addresses
- ❌ Missing environment variables
- ❌ API rate limiting (auto-retry)
- ❌ Network timeouts
- ❌ Invalid timestamps
- ❌ Meeting creation failures

## 🚀 Improvements Made

From the original code:

✅ **Email Validation** - Regex pattern validation before sending
✅ **Timezone Support** - User-selectable timezone in API calls
✅ **Retry Logic** - Exponential backoff for rate limits
✅ **DateTime Parsing** - Better handling of edge cases
✅ **Error Messages** - Descriptive feedback to users
✅ **Configuration** - Environment variable validation on startup
✅ **User Interface** - Interactive Streamlit UI

## 📝 Files

```
├── agent.py              # Core bot logic & API integrations
├── app.py                # Streamlit web UI
├── setup_gmail.py        # Gmail OAuth setup utility
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variable template
└── README.md             # This file
```

## 🐛 Troubleshooting

### "Missing env vars" error
- Ensure all variables in `.env.example` are set
- Check with `echo $env:OPENAI_API_KEY` in PowerShell

### "Gmail token expired"
- Run `python setup_gmail.py` again to get a new refresh token

### "Zoom meeting creation failed"
- Verify your Zoom account supports API access
- Check Client ID and Secret are correct

### Streamlit won't start
- Run `pip install --upgrade streamlit`
- Check Python 3.8+ is installed: `python --version`

## 📚 API References

- [OpenAI API Docs](https://platform.openai.com/docs)
- [Zoom API Docs](https://developers.zoom.us/)
- [Gmail API Docs](https://developers.google.com/gmail/api)
- [Streamlit Docs](https://docs.streamlit.io)

## 📧 Support

For issues or suggestions:
1. Check the troubleshooting section
2. Verify environment variables are set correctly
3. Check API rate limits and quotas

## 📄 License

Your project - modify as needed!

---

**Built with ❤️ using Streamlit, OpenAI, Zoom API & Gmail API**

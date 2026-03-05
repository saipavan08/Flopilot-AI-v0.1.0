"""
Gmail Refresh Token Setup — Run this ONCE
==========================================
This script opens your browser, you log in with Google,
and it prints your GMAIL_REFRESH_TOKEN to save as an env var.

Usage:
    export GMAIL_CLIENT_ID="your-client-id"
    export GMAIL_CLIENT_SECRET="your-client-secret"
    python setup_gmail.py
"""

import os
import json
import webbrowser
import urllib.request
import urllib.parse

client_id     = os.environ["GMAIL_CLIENT_ID"]
client_secret = os.environ["GMAIL_CLIENT_SECRET"]
redirect_uri  = "urn:ietf:wg:oauth:2.0:oob"
scope         = "https://www.googleapis.com/auth/gmail.send"

auth_url = (
    f"https://accounts.google.com/o/oauth2/auth"
    f"?client_id={client_id}"
    f"&redirect_uri={urllib.parse.quote(redirect_uri)}"
    f"&scope={urllib.parse.quote(scope)}"
    f"&response_type=code"
    f"&access_type=offline"
    f"&prompt=consent"
)

print("\n🌐 Opening browser for Google login...")
print("If it doesn't open, visit this URL manually:\n")
print(auth_url)
webbrowser.open(auth_url)

auth_code = input("\n📋 Paste the code from the browser here: ").strip()

data = urllib.parse.urlencode({
    "code":          auth_code,
    "client_id":     client_id,
    "client_secret": client_secret,
    "redirect_uri":  redirect_uri,
    "grant_type":    "authorization_code"
}).encode()

req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data, method="POST")
req.add_header("Content-Type", "application/x-www-form-urlencoded")

with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read())

if "refresh_token" in result:
    print("\n✅ Success! Add this to your environment:\n")
    print(f'export GMAIL_REFRESH_TOKEN="{result["refresh_token"]}"')
else:
    print(f"\n❌ Error: {result}")

import os
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = "http://localhost:8000/auth/callback"

# Define the scopes required
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'openid',
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile'
]

# In-memory state store for local development.
_pending_oauth = {}

def get_client_config():
    return {
        "web": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI],
        }
    }

@router.get("/login")
def login():
    flow = Flow.from_client_config(
        get_client_config(),
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    _pending_oauth[state] = {
        "code_verifier": flow.code_verifier,
        "created_at": time.time(),
    }
    return {"auth_url": authorization_url}

@router.get("/callback")
def callback(state: str, code: str):
    saved = _pending_oauth.pop(state, None)
    if not saved:
        raise HTTPException(status_code=400, detail="OAuth session expired or invalid. Please sign in again.")

    flow = Flow.from_client_config(
        get_client_config(),
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
        state=state
    )
    flow.code_verifier = saved.get("code_verifier")
    try:
        flow.fetch_token(code=code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"OAuth token exchange failed: {exc}") from exc
    credentials = flow.credentials
    
    # In a real app, you would save these credentials securely (e.g., encrypted in DB)
    # For this agent, we will just return them to be sent back via headers or save to a file
    # We will save to a local temp dict for simplicity in this demo, but typically frontend gets a token.
    
    # We redirect back to frontend with the token
    # Alternatively, set a cookie. Let's redirect with token in hash
    frontend_url = f"http://localhost:5173/auth/success#access_token={credentials.token}&refresh_token={credentials.refresh_token or ''}"
    return RedirectResponse(url=frontend_url)

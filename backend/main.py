import os
import io
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from rag_engine import router as chat_router, build_index
from auth import router as auth_router
from drive_service import router as drive_router

app = FastAPI(title="Google Drive AI Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://project-ivory-eta-31.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(drive_router, prefix="/drive", tags=["drive"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])

@app.on_event("startup")
def startup_event():
    print("Starting indexing of local folder 'temp_docs'...")
    os.makedirs("temp_docs", exist_ok=True)
    
    try:
        build_index("temp_docs")
        print("Index successfully built!")
    except Exception as e:
        print(f"Failed to index: {e}")


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Backend is running!"}

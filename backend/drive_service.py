import io
import os
import re
import shutil
from fastapi import APIRouter, HTTPException, Depends, Header
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pydantic import BaseModel

router = APIRouter()

def get_credentials(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.split(" ")[1]
    return Credentials(token=token)

@router.get("/folders")
def list_folders(creds: Credentials = Depends(get_credentials)):
    try:
        service = build('drive', 'v3', credentials=creds)
        results = service.files().list(
            q="mimeType='application/vnd.google-apps.folder' and trashed=false",
            pageSize=50,
            fields="nextPageToken, files(id, name)",
            includeItemsFromAllDrives=True,
            supportsAllDrives=True
        ).execute()
        folders = results.get('files', [])
        return {"folders": folders}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class IndexRequest(BaseModel):
    folder_id: str


def sanitize_filename(name: str) -> str:
    # Keep filenames filesystem-safe across platforms.
    safe = re.sub(r'[<>:"/\\|?*]+', "_", name).strip()
    return safe or "untitled"

@router.post("/index")
def index_folder(req: IndexRequest, creds: Credentials = Depends(get_credentials)):
    """
    Downloads documents from the specified folder and triggers indexing.
    """
    try:
        service = build('drive', 'v3', credentials=creds)
        
        # Get files in folder
        results = service.files().list(
            q=f"'{req.folder_id}' in parents and trashed=false",
            pageSize=100,
            fields="files(id, name, mimeType)",
            includeItemsFromAllDrives=True,
            supportsAllDrives=True
        ).execute()
        
        files = results.get('files', [])
        downloaded_files = []

        # Rebuild indexing artifacts for the newly selected folder.
        if os.path.exists("temp_docs"):
            shutil.rmtree("temp_docs")
        os.makedirs("temp_docs", exist_ok=True)
        
        for file in files:
            file_id = file.get('id')
            file_name = sanitize_filename(file.get('name', 'untitled'))
            mime_type = file.get('mimeType')
            
            # Export Google Docs to text or pdf, download standard files
            if mime_type == 'application/vnd.google-apps.document':
                request = service.files().export_media(fileId=file_id, mimeType='text/plain')
            elif mime_type in ('application/pdf', 'text/plain', 'text/markdown'):
                request = service.files().get_media(fileId=file_id)
            else:
                continue # Skip unsupported formats for this demo
                
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while done is False:
                status, done = downloader.next_chunk()
            
            file_path = f"temp_docs/{file_name}"
            # ensure extension is correct if we exported google doc
            if mime_type == 'application/vnd.google-apps.document' and not file_path.endswith('.txt'):
                file_path += ".txt"
                
            with open(file_path, "wb") as f:
                f.write(fh.getvalue())
                
            downloaded_files.append(file_path)
            
        from rag_engine import build_index
        build_index("temp_docs")
        
        return {"message": f"Successfully indexed {len(downloaded_files)} files.", "files": downloaded_files}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

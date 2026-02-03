import io
import os
from typing import List, Dict

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from ..config import settings
from ..storage import ensure_dir

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def get_drive_service():
    ensure_dir(os.path.dirname(settings.drive_token_path))
    creds = None
    if os.path.exists(settings.drive_token_path):
        creds = Credentials.from_authorized_user_file(settings.drive_token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(settings.drive_client_secret, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(settings.drive_token_path, "w") as token:
            token.write(creds.to_json())
    return build("drive", "v3", credentials=creds)


def list_shared_folder_files(folder_id: str) -> List[Dict[str, str]]:
    service = get_drive_service()
    files = []
    page_token = None
    query = f"'{folder_id}' in parents and trashed=false"
    while True:
        response = service.files().list(
            q=query,
            spaces="drive",
            fields="nextPageToken, files(id, name, mimeType)",
            pageToken=page_token,
        ).execute()
        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    return files


def download_file(file_id: str, dest_path: str) -> str:
    service = get_drive_service()
    request = service.files().get_media(fileId=file_id)
    fh = io.FileIO(dest_path, "wb")
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
    return dest_path

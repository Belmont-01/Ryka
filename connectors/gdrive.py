"""
Ryka — connectors/gdrive.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Google Drive connector via service account.
"""

import io
from typing import Tuple

import streamlit as st

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    _GDRIVE_AVAILABLE = True
except ImportError:
    _GDRIVE_AVAILABLE = False

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
_SHEET_EXPORT_MIME = "text/csv"


class GDriveError(RuntimeError):
    pass


class DriveFile(io.BytesIO):
    def __init__(self, data: bytes, name: str):
        super().__init__(data)
        self.name = name


def is_available() -> bool:
    return _GDRIVE_AVAILABLE


def _get_credentials():
    if "gcp_service_account" not in st.secrets:
        raise GDriveError("No [gcp_service_account] block in secrets.toml.")
    info = dict(st.secrets["gcp_service_account"])
    return service_account.Credentials.from_service_account_info(info, scopes=SCOPES)


def _get_service():
    if not _GDRIVE_AVAILABLE:
        raise GDriveError("Run: pip install google-api-python-client google-auth")
    return build("drive", "v3", credentials=_get_credentials(), cache_discovery=False)


def extract_file_id(url_or_id: str) -> str:
    url_or_id = url_or_id.strip()
    if "/d/" in url_or_id:
        return url_or_id.split("/d/")[1].split("/")[0]
    if "id=" in url_or_id:
        return url_or_id.split("id=")[1].split("&")[0]
    return url_or_id


@st.cache_data(ttl=300, show_spinner="Refreshing from Google Drive…")
def fetch_drive_file(file_id: str) -> Tuple[bytes, str]:
    service = _get_service()

    try:
        meta = service.files().get(fileId=file_id, fields="mimeType,name").execute()
    except Exception as exc:
        raise GDriveError(f"Could not read file metadata: {exc}") from exc

    mime = meta.get("mimeType", "")
    name = meta.get("name", "drive_file")
    buffer = io.BytesIO()

    try:
        if mime == "application/vnd.google-apps.spreadsheet":
            request = service.files().export_media(fileId=file_id, mimeType=_SHEET_EXPORT_MIME)
            name = f"{name}.csv"
        else:
            request = service.files().get_media(fileId=file_id)

        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    except Exception as exc:
        raise GDriveError(f"Download failed: {exc}") from exc

    buffer.seek(0)
    return buffer.getvalue(), name


def load_from_drive(file_id_or_url: str) -> DriveFile:
    file_id = extract_file_id(file_id_or_url)
    data, name = fetch_drive_file(file_id)
    return DriveFile(data, name)

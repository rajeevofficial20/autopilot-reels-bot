from pathlib import Path
from typing import List
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_to_youtube_shorts(
    video_path: Path,
    title: str,
    description: str,
    hashtags: List[str],
    client_id: str,
    client_secret: str,
    refresh_token: str,
    privacy_status: str = "public",
) -> str:
    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("Missing YouTube OAuth credentials in .env (run auth_youtube.py first).")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    creds.refresh(Request())

    youtube = build("youtube", "v3", credentials=creds)

    clean_title = title.strip()
    if "#shorts" not in clean_title.lower():
        clean_title = f"{clean_title[:90]} #Shorts"

    tags = [h.lstrip("#") for h in hashtags][:15]
    full_description = f"{description.strip()}\n\n{' '.join(hashtags)} #Shorts"

    body = {
        "snippet": {
            "title": clean_title[:100],
            "description": full_description,
            "tags": tags,
            "categoryId": "27",  # 23 = Comedy
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[YouTubeUploader] Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    url = f"https://youtube.com/shorts/{video_id}"
    print(f"[YouTubeUploader] Published YouTube Short: {url}")
    return url

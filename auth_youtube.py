"""
One-time helper script to authorize your YouTube channel and get a Refresh Token.
1. Download OAuth Desktop credentials JSON from Google Cloud Console and save it as client_secrets.json
2. Run: python auth_youtube.py
3. Copy the printed YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN into your .env file.
"""

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("\n=== COPY THESE INTO YOUR .env AND GITHUB SECRETS ===")
    print(f"YOUTUBE_CLIENT_ID={creds.client_id}")
    print(f"YOUTUBE_CLIENT_SECRET={creds.client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    print("====================================================\n")


if __name__ == "__main__":
    main()

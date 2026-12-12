import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Config:
    ROOT_DIR = ROOT_DIR
    DATA_DIR = ROOT_DIR / "data"
    MUSIC_DIR = ROOT_DIR / "assets" / "music"
    CLIPS_DIR = ROOT_DIR / "assets" / "clips"
    OUTPUT_DIR = ROOT_DIR / "output"
    TEMP_DIR = ROOT_DIR / "temp"
    HISTORY_FILE = DATA_DIR / "posted_history.json"

    # AI & Stock
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "").strip()
    PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "").strip()

    # Voice & Audio (ElevenLabs primary + Edge-TTS auto-fallback)
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
    ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()
    ELEVENLABS_MODEL = os.getenv("ELEVENLABS_MODEL", "eleven_flash_v2_5").strip()
    TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-SwaraNeural").strip()
    TTS_RATE = os.getenv("TTS_RATE", "+12%").strip()
    BGM_VOLUME = float(os.getenv("BGM_VOLUME", "0.12"))

    # YouTube Shorts
    ENABLE_YOUTUBE_UPLOAD = os.getenv("ENABLE_YOUTUBE_UPLOAD", "false").lower() == "true"
    YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    YOUTUBE_PRIVACY_STATUS = os.getenv("YOUTUBE_PRIVACY_STATUS", "public").strip()

    # Instagram Reels + Cloudflare R2
    ENABLE_INSTAGRAM_UPLOAD = os.getenv("ENABLE_INSTAGRAM_UPLOAD", "false").lower() == "true"
    IG_USER_ID = os.getenv("IG_USER_ID", "").strip()
    IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()
    R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID", "").strip()
    R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    R2_BUCKET_NAME = os.getenv("R2_BUCKET_NAME", "").strip()
    R2_PUBLIC_BASE_URL = os.getenv("R2_PUBLIC_BASE_URL", "").strip().rstrip("/")
    DELETE_R2_AFTER_PUBLISH = os.getenv("DELETE_R2_AFTER_PUBLISH", "true").lower() == "true"

    @classmethod
    def ensure_dirs(cls) -> None:
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.MUSIC_DIR.mkdir(parents=True, exist_ok=True)
        cls.CLIPS_DIR.mkdir(parents=True, exist_ok=True)
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        cls.TEMP_DIR.mkdir(parents=True, exist_ok=True)

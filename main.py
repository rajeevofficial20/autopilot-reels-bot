import argparse
import shutil
from datetime import datetime
from pathlib import Path

from src.config import Config
from src.topic_fetcher import fetch_fresh_topic, save_topic_to_history
from src.script_generator import generate_hinglish_script
from src.voice_generator import generate_scene_voices
from src.stock_fetcher import fetch_clips_for_scenes
from src.video_editor import assemble_final_video
from src.youtube_uploader import upload_to_youtube_shorts
from src.instagram_uploader import upload_to_instagram_reels


def run_pipeline(custom_topic: str = "", skip_upload: bool = False) -> Path:
    Config.ensure_dirs()
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_dir = Config.TEMP_DIR / f"run_{run_id}"
    work_dir.mkdir(parents=True, exist_ok=True)
    output_video = Config.OUTPUT_DIR / f"reel_{run_id}.mp4"

    try:
        # 1. Pick a fresh funny/fact topic
        if custom_topic:
            topic_obj = {"id": f"custom::{custom_topic}", "raw_topic": custom_topic}
        else:
            topic_obj = fetch_fresh_topic(Config.HISTORY_FILE)

        # 2. Write Hinglish comedy script via Gemini (Free Tier)
        script = generate_hinglish_script(
            topic=topic_obj["raw_topic"],
            api_key=Config.GEMINI_API_KEY,
            model_name=Config.GEMINI_MODEL,
        )

        # 3. Generate studio voiceover (ElevenLabs if configured, else Edge-TTS fallback)
        scenes = generate_scene_voices(
            scenes=script["scenes"],
            work_dir=work_dir,
            voice=Config.TTS_VOICE,
            rate=Config.TTS_RATE,
            elevenlabs_api_key=Config.ELEVENLABS_API_KEY,
            elevenlabs_voice_id=Config.ELEVENLABS_VOICE_ID,
            elevenlabs_model=Config.ELEVENLABS_MODEL,
        )

        # 4. Download HD stock videos from Pixabay (with optional Pexels / local fallback)
        scenes = fetch_clips_for_scenes(
            scenes=scenes,
            work_dir=work_dir,
            pixabay_api_key=Config.PIXABAY_API_KEY,
            pexels_api_key=Config.PEXELS_API_KEY,
            local_clips_dir=Config.CLIPS_DIR,
        )

        # 5. Assemble final 1080x1920 Reel/Short with bold captions & optional BGM
        assemble_final_video(
            scenes=scenes,
            work_dir=work_dir,
            output_path=output_video,
            music_dir=Config.MUSIC_DIR,
            bgm_volume=Config.BGM_VOLUME,
        )

        # 6. Auto-upload to YouTube Shorts & Instagram Reels
        if not skip_upload:
            if Config.ENABLE_YOUTUBE_UPLOAD:
                upload_to_youtube_shorts(
                    video_path=output_video,
                    title=script["title"],
                    description=script["description"],
                    hashtags=script.get("hashtags", []),
                    client_id=Config.YOUTUBE_CLIENT_ID,
                    client_secret=Config.YOUTUBE_CLIENT_SECRET,
                    refresh_token=Config.YOUTUBE_REFRESH_TOKEN,
                    privacy_status=Config.YOUTUBE_PRIVACY_STATUS,
                )

            if Config.ENABLE_INSTAGRAM_UPLOAD:
                upload_to_instagram_reels(
                    video_path=output_video,
                    caption=script["description"],
                    hashtags=script.get("hashtags", []),
                    ig_user_id=Config.IG_USER_ID,
                    access_token=Config.IG_ACCESS_TOKEN,
                    r2_account_id=Config.R2_ACCOUNT_ID,
                    r2_access_key=Config.R2_ACCESS_KEY_ID,
                    r2_secret_key=Config.R2_SECRET_ACCESS_KEY,
                    r2_bucket=Config.R2_BUCKET_NAME,
                    r2_public_base_url=Config.R2_PUBLIC_BASE_URL,
                    delete_after_publish=Config.DELETE_R2_AFTER_PUBLISH,
                )
        else:
            print("[Main] --skip-upload enabled: Video generated locally without uploading.")

        # 7. Save topic to history so it never repeats
        save_topic_to_history(Config.HISTORY_FILE, topic_obj["id"])
        print(f"\nDONE! Video saved at: {output_video}")
        return output_video
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="100% Free Autopilot Hinglish Reels & Shorts Bot")
    parser.add_argument("--topic", type=str, default="", help="Optional custom topic instead of Reddit RSS")
    parser.add_argument("--skip-upload", action="store_true", help="Generate video locally without uploading")
    args = parser.parse_args()

    run_pipeline(custom_topic=args.topic, skip_upload=args.skip_upload)

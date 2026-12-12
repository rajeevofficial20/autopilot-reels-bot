import asyncio
import subprocess
from pathlib import Path
from typing import Dict, List
import edge_tts
import requests


def get_media_duration(file_path: Path) -> float:
    """Use ffprobe to measure exact audio/video duration in seconds."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def _synthesize_elevenlabs(text: str, out_path: Path, api_key: str, voice_id: str, model_id: str) -> bool:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.78,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200 and len(resp.content) > 2048:
            out_path.write_bytes(resp.content)
            return True
        print(f"[VoiceGenerator:ElevenLabs] Status {resp.status_code}: {resp.text[:160]} -> falling back to Edge-TTS")
        return False
    except Exception as exc:
        print(f"[VoiceGenerator:ElevenLabs] Error ({exc}) -> falling back to Edge-TTS")
        return False


async def _synthesize_edge_single(text: str, out_path: Path, voice: str, rate: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


async def _synthesize_all(
    scenes: List[Dict],
    work_dir: Path,
    voice: str,
    rate: str,
    elevenlabs_api_key: str = "",
    elevenlabs_voice_id: str = "pNInz6obpgDQGcFmaJgB",
    elevenlabs_model: str = "eleven_flash_v2_5",
) -> List[Dict]:
    enriched = []
    use_elevenlabs = bool(elevenlabs_api_key)

    for idx, scene in enumerate(scenes):
        audio_path = work_dir / f"scene_{idx:02d}.mp3"
        spoken_text = (scene.get("tts_hindi") or scene.get("caption_hinglish") or "").strip()
        if not spoken_text:
            continue

        engine = "Edge-TTS"
        if use_elevenlabs:
            ok = _synthesize_elevenlabs(
                text=spoken_text,
                out_path=audio_path,
                api_key=elevenlabs_api_key,
                voice_id=elevenlabs_voice_id,
                model_id=elevenlabs_model,
            )
            if ok:
                engine = "ElevenLabs"
            else:
                use_elevenlabs = False
                await _synthesize_edge_single(spoken_text, audio_path, voice=voice, rate=rate)
        else:
            await _synthesize_edge_single(spoken_text, audio_path, voice=voice, rate=rate)

        duration = get_media_duration(audio_path)
        item = dict(scene)
        item["audio_path"] = audio_path
        item["duration"] = round(max(duration, 1.0), 3)
        enriched.append(item)
        print(f"[VoiceGenerator:{engine}] Scene {idx + 1}: {item['duration']}s -> {scene.get('caption_hinglish')}")
    return enriched


def generate_scene_voices(
    scenes: List[Dict],
    work_dir: Path,
    voice: str,
    rate: str = "+12%",
    elevenlabs_api_key: str = "",
    elevenlabs_voice_id: str = "pNInz6obpgDQGcFmaJgB",
    elevenlabs_model: str = "eleven_flash_v2_5",
) -> List[Dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    return asyncio.run(
        _synthesize_all(
            scenes,
            work_dir,
            voice=voice,
            rate=rate,
            elevenlabs_api_key=elevenlabs_api_key,
            elevenlabs_voice_id=elevenlabs_voice_id,
            elevenlabs_model=elevenlabs_model,
        )
    )

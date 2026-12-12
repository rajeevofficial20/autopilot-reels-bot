import random
import subprocess
import textwrap
from pathlib import Path
from typing import Dict, List, Optional


def _format_ass_time(seconds: float) -> str:
    cs_total = int(round(max(seconds, 0.0) * 100))
    hours = cs_total // 360000
    cs_total %= 360000
    minutes = cs_total // 6000
    cs_total %= 6000
    secs = cs_total // 100
    cs = cs_total % 100
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def _wrap_caption(text: str, width: int = 20) -> str:
    clean = text.replace("{", "").replace("}", "").replace("\n", " ").strip()
    lines = textwrap.wrap(clean, width=width)
    return "\\N".join(lines[:3])


def build_ass_subtitles(scenes: List[Dict], ass_path: Path) -> Path:
    """Create bold, high-contrast Reels/Shorts ASS captions synced to exact scene timings."""
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ReelsBold,DejaVu Sans,74,&H0000FFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,2,70,70,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    cursor = 0.0
    for scene in scenes:
        dur = float(scene["duration"])
        caption = (scene.get("caption_hinglish") or "").strip()
        if caption:
            # Split longer captions into two snappy chunks for higher retention
            words = caption.split()
            if len(words) >= 6 and dur >= 2.2:
                mid = len(words) // 2
                part1 = _wrap_caption(" ".join(words[:mid]), width=18)
                part2 = _wrap_caption(" ".join(words[mid:]), width=18)
                half = dur * (len(" ".join(words[:mid])) / max(len(caption), 1))
                events.append(
                    f"Dialogue: 0,{_format_ass_time(cursor)},{_format_ass_time(cursor + half)},ReelsBold,,0,0,0,,{part1}"
                )
                events.append(
                    f"Dialogue: 0,{_format_ass_time(cursor + half)},{_format_ass_time(cursor + dur)},ReelsBold,,0,0,0,,{part2}"
                )
            else:
                wrapped = _wrap_caption(caption, width=18)
                events.append(
                    f"Dialogue: 0,{_format_ass_time(cursor)},{_format_ass_time(cursor + dur)},ReelsBold,,0,0,0,,{wrapped}"
                )
        cursor += dur

    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return ass_path


def _run_ffmpeg(args: List[str], cwd: Optional[Path] = None) -> None:
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + args
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def _pick_bgm(music_dir: Path) -> Optional[Path]:
    if not music_dir.exists():
        return None
    tracks = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    return random.choice(tracks) if tracks else None


def assemble_final_video(
    scenes: List[Dict],
    work_dir: Path,
    output_path: Path,
    music_dir: Path,
    bgm_volume: float = 0.12,
) -> Path:
    """Normalize each stock clip to 1080x1920, concat video+audio, burn captions, mix BGM."""
    work_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    video_list_lines = []
    audio_list_lines = []
    total_duration = 0.0

    for idx, scene in enumerate(scenes):
        dur = float(scene["duration"])
        total_duration += dur
        raw_clip = Path(scene["clip_path"]).resolve()
        norm_clip = work_dir / f"norm_{idx:02d}.mp4"

        # Loop if shorter than scene audio, crop cleanly to 9:16 1080x1920 at 30fps
        _run_ffmpeg([
            "-stream_loop", "-1",
            "-i", str(raw_clip),
            "-t", f"{dur:.3f}",
            "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=yuv420p",
            "-an",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            str(norm_clip),
        ])
        video_list_lines.append(f"file '{norm_clip.name}'")
        audio_list_lines.append(f"file '{Path(scene['audio_path']).name}'")

    (work_dir / "videos.txt").write_text("\n".join(video_list_lines) + "\n", encoding="utf-8")
    (work_dir / "audios.txt").write_text("\n".join(audio_list_lines) + "\n", encoding="utf-8")

    merged_video = work_dir / "merged_video.mp4"
    merged_voice = work_dir / "merged_voice.mp3"

    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", "videos.txt", "-c", "copy", merged_video.name], cwd=work_dir)
    _run_ffmpeg([
        "-f", "concat", "-safe", "0", "-i", "audios.txt",
        "-c:a", "libmp3lame", "-q:a", "2", merged_voice.name
    ], cwd=work_dir)

    ass_file = build_ass_subtitles(scenes, work_dir / "captions.ass")
    bgm_track = _pick_bgm(music_dir)

    if bgm_track:
        print(f"[VideoEditor] Mixing background music: {bgm_track.name}")
        _run_ffmpeg([
            "-i", merged_video.name,
            "-i", merged_voice.name,
            "-stream_loop", "-1", "-i", str(bgm_track.resolve()),
            "-filter_complex",
            (
                f"[0:v]ass={ass_file.name}[vout];"
                f"[1:a]volume=1.15[voice];"
                f"[2:a]volume={bgm_volume:.2f},afade=t=in:st=0:d=0.6,afade=t=out:st={max(total_duration - 1.5, 0):.2f}:d=1.5[bgm];"
                f"[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            ),
            "-map", "[vout]",
            "-map", "[aout]",
            "-t", f"{total_duration:.3f}",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "21",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output_path.resolve()),
        ], cwd=work_dir)
    else:
        print("[VideoEditor] No BGM found in assets/music/ — rendering with voiceover + captions only.")
        _run_ffmpeg([
            "-i", merged_video.name,
            "-i", merged_voice.name,
            "-vf", f"ass={ass_file.name}",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "21",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output_path.resolve()),
        ], cwd=work_dir)

    print(f"[VideoEditor] Final Reel/Short ready: {output_path}")
    return output_path

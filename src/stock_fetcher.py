import random
import shutil
import time
from pathlib import Path
from typing import Dict, List, Optional, Set
import requests

FALLBACK_KEYWORDS = [
    "funny",
    "laughing",
    "shocked",
    "city night",
    "thinking",
    "happy friends",
    "nature",
]


def _download_stream(url: str, out_path: Path) -> bool:
    dl = requests.get(url, stream=True, timeout=30)
    if dl.status_code != 200:
        return False
    with open(out_path, "wb") as f:
        for chunk in dl.iter_content(chunk_size=1024 * 128):
            if chunk:
                f.write(chunk)
    return out_path.exists() and out_path.stat().st_size > 10240


def _pick_pixabay_url(videos_dict: Dict) -> Optional[str]:
    for quality in ("medium", "large", "small", "tiny"):
        info = videos_dict.get(quality) or {}
        url = info.get("url")
        if url:
            return url
    return None


def _search_pixabay(keyword: str, api_key: str, out_path: Path, used_ids: Set[str]) -> bool:
    queries = [keyword] + random.sample(FALLBACK_KEYWORDS, k=3)
    for query in queries:
        for attempt in range(2):
            try:
                resp = requests.get(
                    "https://pixabay.com/api/videos/",
                    params={
                        "key": api_key,
                        "q": query[:100],
                        "per_page": 15,
                        "safesearch": "true",
                    },
                    timeout=15,
                )
                if resp.status_code != 200:
                    time.sleep(1.0)
                    continue
                hits = resp.json().get("hits", [])
                if not hits:
                    break

                def is_vertical(hit: Dict) -> bool:
                    v = (hit.get("videos") or {}).get("medium") or {}
                    return (v.get("height") or 0) >= (v.get("width") or 0)

                vertical_hits = [h for h in hits if is_vertical(h)]
                other_hits = [h for h in hits if not is_vertical(h)]
                random.shuffle(vertical_hits)
                random.shuffle(other_hits)

                for hit in vertical_hits + other_hits:
                    uid = f"pixabay:{hit.get('id')}"
                    if uid in used_ids:
                        continue
                    url = _pick_pixabay_url(hit.get("videos") or {})
                    if not url:
                        continue
                    if _download_stream(url, out_path):
                        used_ids.add(uid)
                        print(f"[StockFetcher:Pixabay] Downloaded clip for '{query}' -> {out_path.name}")
                        time.sleep(0.5)
                        return True
                break
            except Exception as exc:
                print(f"[StockFetcher:Pixabay] Network retry ({attempt + 1}/2) on '{query}': {type(exc).__name__}")
                time.sleep(1.5)
    return False


def _pick_pexels_url(video_files: List[Dict]) -> Optional[str]:
    mp4s = [vf for vf in video_files if vf.get("file_type") == "video/mp4" and vf.get("link")]
    if not mp4s:
        return None
    vertical = [vf for vf in mp4s if (vf.get("height") or 0) >= (vf.get("width") or 0)]
    pool = vertical if vertical else mp4s
    pool.sort(key=lambda vf: abs((vf.get("width") or 720) - 1080))
    return pool[0]["link"]


def _search_pexels(keyword: str, api_key: str, out_path: Path, used_ids: Set[str]) -> bool:
    headers = {"Authorization": api_key}
    queries = [keyword] + random.sample(FALLBACK_KEYWORDS, k=3)
    for query in queries:
        try:
            resp = requests.get(
                "https://api.pexels.com/videos/search",
                headers=headers,
                params={"query": query, "orientation": "portrait", "size": "medium", "per_page": 10},
                timeout=15,
            )
            if resp.status_code != 200:
                continue
            videos = resp.json().get("videos", [])
            random.shuffle(videos)
            for vid in videos:
                uid = f"pexels:{vid.get('id')}"
                if uid in used_ids:
                    continue
                link = _pick_pexels_url(vid.get("video_files", []))
                if not link:
                    continue
                if _download_stream(link, out_path):
                    used_ids.add(uid)
                    print(f"[StockFetcher:Pexels] Downloaded clip for '{query}' -> {out_path.name}")
                    time.sleep(0.5)
                    return True
        except Exception as exc:
            print(f"[StockFetcher:Pexels] Retry after error on '{query}': {type(exc).__name__}")
            time.sleep(1.0)
    return False


def fetch_clips_for_scenes(
    scenes: List[Dict],
    work_dir: Path,
    pixabay_api_key: str = "",
    pexels_api_key: str = "",
    local_clips_dir: Optional[Path] = None,
) -> List[Dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    used_ids: Set[str] = set()
    downloaded_so_far: List[Path] = []
    local_clips = list(local_clips_dir.glob("*.mp4")) if (local_clips_dir and local_clips_dir.exists()) else []

    if not pixabay_api_key and not pexels_api_key and not local_clips:
        raise ValueError(
            "No stock video source configured! Add PIXABAY_API_KEY in .env "
            "or drop .mp4 clips into assets/clips/."
        )

    updated = []
    for idx, scene in enumerate(scenes):
        clip_path = work_dir / f"raw_clip_{idx:02d}.mp4"
        kw = (scene.get("stock_keyword") or "funny").strip()

        ok = False
        if pixabay_api_key:
            ok = _search_pixabay(kw, api_key=pixabay_api_key, out_path=clip_path, used_ids=used_ids)
        if not ok and pexels_api_key:
            ok = _search_pexels(kw, api_key=pexels_api_key, out_path=clip_path, used_ids=used_ids)
        if not ok and local_clips:
            chosen_local = random.choice(local_clips)
            shutil.copy2(chosen_local, clip_path)
            print(f"[StockFetcher:Local] Used local clip {chosen_local.name} -> {clip_path.name}")
            ok = True
        if not ok and downloaded_so_far:
            fallback_clip = random.choice(downloaded_so_far)
            shutil.copy2(fallback_clip, clip_path)
            print(f"[StockFetcher:Fallback] Reused {fallback_clip.name} due to temporary network drop")
            ok = True

        if not ok:
            raise RuntimeError(f"Could not fetch a stock clip for keyword '{kw}'.")

        downloaded_so_far.append(clip_path)
        item = dict(scene)
        item["clip_path"] = clip_path
        updated.append(item)
    return updated

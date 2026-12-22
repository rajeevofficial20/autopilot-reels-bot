import json
import random
from pathlib import Path
from typing import Dict, List
import feedparser
import requests

EDUCATIONAL_RSS_FEEDS = [
    "https://www.reddit.com/r/todayilearned/hot.rss?limit=25",
    "https://www.reddit.com/r/interestingasfuck/hot.rss?limit=25",
    "https://www.reddit.com/r/science/hot.rss?limit=25",
    "https://www.reddit.com/r/space/hot.rss?limit=25",
]

EDUCATIONAL_FACT_BANK = [
    "Why airplane windows are always round instead of square — the real engineering science behind it.",
    "How the human brain deletes old memories while you sleep to make space for new learning.",
    "Why Mount Everest is still growing taller every single year due to tectonic plates.",
    "How GPS satellites have to adjust for Einstein's relativity every day, or Google Maps would fail by kilometers.",
    "Why the ocean looks blue even though water itself is completely colorless.",
    "How ancient Indian mathematicians invented zero and changed modern science and computers forever.",
    "Why time actually moves slightly faster on top of a mountain than at sea level.",
    "How trees underground talk to each other and share nutrients using a fungal 'Wood Wide Web'.",
    "Why you can never hear your own voice the same way others hear it (bone conduction science).",
    "How lightning is 5 times hotter than the surface of the Sun.",
    "Why astronauts grow up to 2 inches taller when they live in space.",
    "How the Great Pyramid of Giza was aligned almost perfectly with true north without modern compasses.",
    "Why the Sahara Desert used to be a green, lush forest full of rivers just 6,000 years ago.",
    "How your heart pumps enough blood in your lifetime to fill two entire supertankers.",
    "Why the Dead Sea makes every human float effortlessly without swimming.",
    "How fiber optic cables under the ocean carry 99% of the entire world's internet.",
    "Why Venus spins backwards compared to almost every other planet in our solar system.",
    "How the human eye can distinguish around 10 million different colors.",
    "Why ancient Roman concrete gets stronger over thousands of years while modern concrete cracks.",
    "How butterflies actually taste food using sensors on their feet.",
    "Why Earth's magnetic field protects us from deadly solar radiation every second.",
    "How a single teaspoon of a neutron star would weigh billions of tons on Earth.",
    "Why cold water can sometimes freeze faster than hot water (the Mpemba effect).",
    "How the library of Takshashila and Nalanda shaped ancient global education.",
    "Why yawning is scientifically contagious and linked to empathy in the brain.",
]


def load_history(history_file: Path) -> List[str]:
    if not history_file.exists():
        return []
    try:
        data = json.loads(history_file.read_text(encoding="utf-8"))
        return data.get("used_topics", [])
    except Exception:
        return []


def save_topic_to_history(history_file: Path, topic_id: str) -> None:
    history = load_history(history_file)
    if topic_id not in history:
        history.append(topic_id)
    history = history[-500:]
    history_file.parent.mkdir(parents=True, exist_ok=True)
    history_file.write_text(
        json.dumps({"used_topics": history}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _pick_from_edu_bank(used_topics: set) -> Dict[str, str]:
    unused = [t for t in EDUCATIONAL_FACT_BANK if f"edu::{t}" not in used_topics]
    pool = unused if unused else EDUCATIONAL_FACT_BANK
    chosen = random.choice(pool)
    print(f"[TopicFetcher] Picked educational fact: {chosen}")
    return {"id": f"edu::{chosen}", "raw_topic": chosen, "source": "edu_bank"}


def fetch_fresh_topic(history_file: Path) -> Dict[str, str]:
    """Mix 60% curated educational facts and 40% live science/TIL Reddit RSS, never repeating."""
    used_topics = set(load_history(history_file))

    if random.random() < 0.6:
        return _pick_from_edu_bank(used_topics)

    feeds = EDUCATIONAL_RSS_FEEDS[:]
    random.shuffle(feeds)
    headers = {"User-Agent": "AutopilotReelsBot/1.0 (Educational Automation)"}

    for feed_url in feeds:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=10)
            if resp.status_code != 200:
                continue
            parsed = feedparser.parse(resp.text)
            candidates = []
            for entry in parsed.entries:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or title).strip()
                if not title or len(title) < 25 or len(title) > 200:
                    continue
                if link in used_topics or title in used_topics:
                    continue
                lower = title.lower()
                if any(bad in lower for bad in ["[meta]", "subreddit", "moderator", "rule ", "megathread", "trump", "biden", "election", "nsfw"]):
                    continue
                candidates.append({"id": link, "raw_topic": title, "source": feed_url})

            if candidates:
                chosen = random.choice(candidates[:10])
                print(f"[TopicFetcher] Picked Reddit educational topic: {chosen['raw_topic']}")
                return chosen
        except Exception as exc:
            print(f"[TopicFetcher] Feed skipped ({feed_url}): {exc}")

    return _pick_from_edu_bank(used_topics)

import json
import random
from pathlib import Path
from typing import Dict, List
import feedparser
import requests

REDDIT_RSS_FEEDS = [
    "https://www.reddit.com/r/todayilearned/hot.rss?limit=25",
    "https://www.reddit.com/r/funfacts/hot.rss?limit=25",
    "https://www.reddit.com/r/Showerthoughts/hot.rss?limit=25",
    "https://www.reddit.com/r/weirdfacts/hot.rss?limit=25",
]

VIRAL_FUNNY_FACT_BANK = [
    "Australia literally fought a war against Emus (birds) in 1932 with machine guns — and LOST.",
    "Why your brain randomly plays your most embarrassing 5-year-old memory at 3 AM when you try to sleep (real psychology fact).",
    "Humans are the only species on Earth that pays rent to live on the planet they were born on.",
    "Dolphins actually get high on pufferfish toxins on purpose and pass it around like a party.",
    "Cows have best friends and literally get stressed out when separated from their BFF.",
    "In Switzerland, it is illegal to own just ONE guinea pig because they get lonely.",
    "Bananas are slightly radioactive — you would have to eat 10 million bananas at once to get radiation poisoning.",
    "Your nose can remember 50,000 different scents, yet you still forget why you walked into a room.",
    "A cockroach can survive for a week without its head — it only dies because it cannot drink water.",
    "Cleopatra lived closer in time to the iPhone than to the building of the Great Pyramid of Giza.",
    "Oxford University is older than the Aztec Empire.",
    "Octopuses sometimes punch fish for literally no reason except pure spite.",
    "Sharks are older than trees — sharks existed 400 million years ago, trees only 350 million.",
    "Wombats poop in perfect cubes so their poop does not roll away.",
    "The shortest war in history lasted only 38 minutes (Anglo-Zanzibar War, 1896).",
    "Your stomach gets a brand new lining every 3 to 4 days so it does not digest itself.",
    "Penguins propose to their crush by giving them the smoothest pebble they can find.",
    "Honey never spoils — archaeologists found 3,000-year-old honey in Egyptian tombs that is still edible.",
    "In 1997, a cat named Stubbs was elected Mayor of a town in Alaska and served for 20 years.",
    "Procrastination is not laziness — psychology says your brain is literally trying to protect you from stress.",
    "Squirrels plant thousands of trees every year simply because they forget where they hid their nuts.",
    "A group of flamingos is officially called a 'flamboyance'.",
    "Crows can hold grudges against specific human faces for years and even teach their kids to hate you.",
    "Sloths can hold their breath longer than dolphins — up to 40 minutes underwater.",
    "The inventor of the Pringles can was literally buried in a Pringles can.",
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


def _pick_from_viral_bank(used_topics: set) -> Dict[str, str]:
    unused = [t for t in VIRAL_FUNNY_FACT_BANK if f"bank::{t}" not in used_topics]
    pool = unused if unused else VIRAL_FUNNY_FACT_BANK
    chosen = random.choice(pool)
    print(f"[TopicFetcher] Picked viral funny fact: {chosen}")
    return {"id": f"bank::{chosen}", "raw_topic": chosen, "source": "viral_bank"}


def fetch_fresh_topic(history_file: Path) -> Dict[str, str]:
    """Mix 60% curated viral funny facts and 40% live Reddit RSS facts, never repeating."""
    used_topics = set(load_history(history_file))

    if random.random() < 0.6:
        return _pick_from_viral_bank(used_topics)

    feeds = REDDIT_RSS_FEEDS[:]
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
                if any(bad in lower for bad in ["[meta]", "subreddit", "moderator", "rule ", "megathread", "trump", "biden", "election"]):
                    continue
                candidates.append({"id": link, "raw_topic": title, "source": feed_url})

            if candidates:
                chosen = random.choice(candidates[:10])
                print(f"[TopicFetcher] Picked Reddit topic: {chosen['raw_topic']}")
                return chosen
        except Exception as exc:
            print(f"[TopicFetcher] Feed skipped ({feed_url}): {exc}")

    return _pick_from_viral_bank(used_topics)

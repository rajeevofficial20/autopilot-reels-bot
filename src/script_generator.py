import json
import time
from typing import Any, Dict, List
from google import genai
from google.genai import types


SYSTEM_PROMPT = """You are a top viral Indian Instagram Reels & YouTube Shorts comedy creator (stand-up + meme energy).
Your niche: Mind-blowing real facts told with hilarious, sarcastic, desi relatable Hinglish commentary.

Write a fast, punchy 22 to 32 second short video script based on the given topic.
Rules:
1. Break the script into 6 to 7 ultra-snappy scenes (each scene 1 short punchy sentence, 6 to 12 words max).
2. Scene 1 MUST be an instant scroll-stopping hook — NO boring intros like "Kya aapko pata hai". Start mid-story or with a crazy statement (e.g., "Bhai ek desh ne chidiyon se jung ladi aur haar gaya!").
3. Add 1-2 funny relatable Indian analogies (like hostel life, 3 AM overthinking, dost jo udhaar wapas nahi karta, mummy ki flying chappal, salary day) where it naturally fits.
4. Final scene MUST land a killer punchline + fun CTA ("Apne us dost ko bhejo... aur follow thok do!").
5. For EACH scene, output:
   - "tts_hindi": Exact spoken line in natural Devanagari Hindi + common English words so Indian Hindi TTS sounds natural and expressive.
   - "caption_hinglish": Exact same line in crisp Roman Hinglish (max 42 chars) for bold on-screen captions.
   - "stock_keyword": 2 simple English words for Pixabay video search (e.g., "funny bird", "shocked man", "laughing friends", "soldier running", "confused cat").
6. Keep the core fact 100% real and family-friendly.
7. Output STRICT JSON only (no markdown fences):
{
  "title": "Catchy funny Hinglish title under 70 chars #Shorts",
  "description": "Funny 2-line Hinglish caption + engaging question for comments",
  "hashtags": ["#funnyfacts", "#hindifacts", "#comedyreels", "#hindicomedy", "#reelsindia", "#shorts"],
  "scenes": [
    {
      "tts_hindi": "...",
      "caption_hinglish": "...",
      "stock_keyword": "..."
    }
  ]
}
"""


def _build_model_list(primary_model: str) -> List[str]:
    candidates = [
        primary_model,
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-3.8-flash",
    ]
    seen = set()
    ordered = []
    for m in candidates:
        m = (m or "").strip()
        if m and m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered


def generate_hinglish_script(topic: str, api_key: str, model_name: str = "gemini-3.5-flash-lite") -> Dict[str, Any]:
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing in .env")

    client = genai.Client(api_key=api_key)
    user_prompt = f"Turn this real fact into a super funny, high-retention Hinglish comedy Reel script:\n{topic}"
    models_to_try = _build_model_list(model_name)

    last_error = None
    for round_num in range(1, 4):
        for current_model in models_to_try:
            try:
                print(f"[ScriptGenerator] Trying model '{current_model}' (attempt {round_num}/3)...")
                response = client.models.generate_content(
                    model=current_model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        temperature=0.95,
                    ),
                )
                raw_text = (response.text or "").strip()
                if raw_text.startswith("```"):
                    raw_text = raw_text.strip("`").replace("json\n", "", 1).strip()

                data = json.loads(raw_text)
                if "scenes" not in data or not isinstance(data["scenes"], list) or len(data["scenes"]) < 3:
                    raise ValueError(f"Invalid script JSON returned by {current_model}")

                print(f"[ScriptGenerator] Success with '{current_model}' -> {data.get('title')}")
                print(f"[ScriptGenerator] Total scenes: {len(data['scenes'])}")
                return data
            except Exception as exc:
                last_error = exc
                print(f"[ScriptGenerator] Model '{current_model}' failed: {exc}")
                time.sleep(3)

        if round_num < 3:
            wait_sec = 15 * round_num
            print(f"[ScriptGenerator] All models busy (503/rate-limit). Waiting {wait_sec}s before retry...")
            time.sleep(wait_sec)

    raise RuntimeError(f"Gemini script generation failed after all retries: {last_error}")

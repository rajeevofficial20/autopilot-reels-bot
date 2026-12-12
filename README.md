# Autopilot Reels & Shorts Bot (100% Free Stack)

Ye ek fully automated Python bot hai jo bina kisi manual kaam ke roz:
1. **Reddit RSS** (`r/todayilearned`, `r/funfacts`, `r/Showerthoughts`, `r/weirdfacts`) se fresh funny/weird fact uthata hai (`data/posted_history.json` se duplicate topics rokta hai).
2. **Gemini API (Free Tier)** se viral **Hinglish comedy/fact script** likhwata hai (Devanagari TTS lines + Roman Hinglish on-screen captions + Pexels stock keywords).
3. **Edge-TTS** (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) se natural Indian voiceover banata hai.
4. **Pixabay Free API** se HD stock clips download karta hai (auto 9:16 vertical crop; optional `assets/clips/` local fallback bhi hai).
5. **FFmpeg** se 1080x1920 vertical video edit karta hai — bold Reels captions + optional background music ke saath.
6. **YouTube Shorts** (YouTube Data API v3) aur **Instagram Reels** (Cloudflare R2 + Official Instagram Graph API) dono par automatically upload karta hai.
7. **GitHub Actions** ke through roz shaam 6:00 PM IST par 100% free cloud autopilot par chalta hai.

---

## Step 1: Local Setup (Apne PC par test karein)

### Prerequisites
- **Python 3.10+**
- **FFmpeg** installed aur system `PATH` me hona chahiye:
  - Windows: `winget install Gyan.FFmpeg` (install ke baad terminal restart karein)
  - Mac: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`

### Install & First Test (Upload ke bina video generate karein)
```bash
# 1. Virtual environment banayein
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# 2. Packages install karein
pip install -r requirements.txt

# 3. .env file banayein
cp .env.example .env
```

`.env` file khol kar sirf ye **2 free keys** dalein pehle test ke liye:
- `GEMINI_API_KEY` -> [Google AI Studio](https://aistudio.google.com/apikey) se free lein.
- `PIXABAY_API_KEY` -> [Pixabay API Docs](https://pixabay.com/api/docs/) par free account banate hi page ke upar aapki API key turant dikh jayegi (approval ka wait nahi karna padta).

Optional: Koi bhi copyright-free funny/upbeat `.mp3` music file `assets/music/` folder me daal dein.

Ab local test run karein:
```bash
python main.py --skip-upload
```
Aapki pehli Hinglish Comedy/Fact Reel `output/reel_YYYYMMDD_HHMMSS.mp4` me ready mil jayegi!

---

## Step 2: YouTube Shorts Auto-Upload Setup (Free)

1. [Google Cloud Console](https://console.cloud.google.com/) me naya project banayein.
2. **APIs & Services -> Library** me jakar **YouTube Data API v3** enable karein.
3. **OAuth consent screen** set karein (External -> Testing -> apna Gmail Test User me add karein).
4. **Credentials -> Create Credentials -> OAuth client ID -> Desktop app** banayein aur JSON download karke project folder me `client_secrets.json` naam se save karein.
5. Terminal me run karein:
   ```bash
   python auth_youtube.py
   ```
6. Browser me apne YouTube channel wale Google account se login karein. Terminal me `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, aur `YOUTUBE_REFRESH_TOKEN` print honge — inhe `.env` me paste karein aur `ENABLE_YOUTUBE_UPLOAD=true` set karein.

---

## Step 3: Instagram Reels Auto-Upload Setup (Free)

Instagram Graph API video file ko direct upload nahi leti, balki ek public `.mp4` URL maangti hai. Iske liye **Cloudflare R2** ka 100% free tier (10 GB/month, zero egress) use hota hai (aur upload ke baad file auto-delete ho jati hai):

1. **Cloudflare R2 Setup:**
   - [Cloudflare Dashboard](https://dash.cloudflare.com/) -> **R2** -> Create Bucket (`autopilot-reels`).
   - Bucket Settings -> **Public Development URL (`r2.dev`)** enable karein -> URL ko `R2_PUBLIC_BASE_URL` me dalein.
   - **Manage R2 API Tokens -> Create API Token** (Object Read & Write) -> `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` ko `.env` me dalein.
2. **Instagram Graph API Setup:**
   - Apne Instagram account ko **Professional (Creator/Business)** me switch karein aur ek Facebook Page se link karein.
   - [Meta for Developers](https://developers.facebook.com/) par app banayein (**Instagram Graph API** add karein).
   - Permissions: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
   - Graph API Explorer se apna **Instagram Business Account ID** (`IG_USER_ID`) aur **Long-Lived Access Token** (`IG_ACCESS_TOKEN`) nikal kar `.env` me dalein aur `ENABLE_INSTAGRAM_UPLOAD=true` set karein.

---

## Step 4: 100% Free Cloud Autopilot (GitHub Actions)

Apna PC band hone par bhi roz video banane aur upload karne ke liye:
1. Is project ko ek **private GitHub repository** me push karein (`.env` push nahi hoga kyunki `.gitignore` me hai).
2. GitHub Repo -> **Settings -> Secrets and variables -> Actions -> New repository secret** me jakar apni `.env` wali saari keys add kar dein.
3. **Actions** tab me jakar **Daily Autopilot Reels & Shorts** workflow par click karein aur **Run workflow** dabakar live test karein.
4. Ab har roz shaam **6:00 PM IST** par bot khud chalega! (Timing change karne ke liye `.github/workflows/autopilot.yml` me `cron` line edit kar sakte hain.)

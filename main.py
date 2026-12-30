import os
import re
import pathlib
import json
import time
import textwrap
from datetime import datetime
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ================= SETUP =================
def _key_dhundho():
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key:
        print("Key secret me mil gayi")
        return key
    for file in pathlib.Path(".").rglob("*"):
        if ".git" in file.parts or not file.is_file():
            continue
        if file.suffix.lower() in {".jpg", ".jpeg", ".png", ".zip", ".pyc"}:
            continue
        try:
            if file.stat().st_size > 1000000:
                continue
            text = file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        mila = re.search(r"gsk_[A-Za-z0-9_\-]{20,}", text)
        if mila:
            print("Key mil gayi, file:", file)
            return mila.group(0)
    print("Key kahi nahi mili")
    return ""

GROQ_API_KEY = _key_dhundho()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or os.getenv("FACEBOOK_PAGE_ID") or "").strip()
FB_PAGE_TOKEN = (os.getenv("FB_PAGE_TOKEN") or os.getenv("FACEBOOK_PAGE_TOKEN") or "").strip()

OUTPUT_DIR = "output"
POSTER_PATH = os.path.join(OUTPUT_DIR, "poster.jpg")
STORY_PATH = os.path.join(OUTPUT_DIR, "story.txt")
CAPTION_PATH = os.path.join(OUTPUT_DIR, "caption.txt")

THEMES = [
    "dhokha aur palatwaar, pati-patni ke beech jhatka wala sach",
    "adhuri mohabbat, saalo baad achanak mulakaat aur dard",
    "papa ka karz, beti ya bete ne chupchaap izzat bacha li",
    "maa-beti ka apnapan, saas-bahu ke beech galatfehmi aur sach",
    "horror ke saath family drama, apnapan aur bhagwan par bharosa",
    "bhai-behen ka rishta, paisa aate hi rang badla aur phir palatwaar",
    "budhi maa ka intezaar, beta sheher gaya aur ek chitthi ne sab badal diya",
]

DEFAULT_HASHTAGS = [
    "#SachhiKahaniyan", "#EmotionalStory", "#HindiStory", "#MoralStory",
    "#FamilyStory", "#DilKoChhuJaaye", "#Kahani", "#StoryWithPriyanka",
    "#ViralStory", "#FacebookStory", "#Maa", "#Papa", "#PatiPatni",
    "#Apnapan", "#Rishte", "#Zindagi", "#Dard", "#Mohabbat", "#Dhokha",
    "#SachhiKahani", "#Emotional", "#HindiKahani", "#HeartTouching",
    "#FamilyDrama", "#IndianFamily", "#LifeStory", "#TrueFeelings",
    "#ShareKaro", "#CommentKaro", "#FollowKaro",
]

def aaj_ka_theme():
    din = datetime.now().timetuple().tm_yday
    return THEMES[din % len(THEMES)]

def groq_se_story(theme):
    if not GROQ_API_KEY:
        raise SystemExit("ERROR: GitHub Secrets me GROQ_API_KEY nahi hai. Pehle wo dalo.")

    prompt = f"""
Tum ek viral Hindi emotional story writer ho.
Aaj ka theme: {theme}

Ek bilkul nayi, lambi emotional kahani likho. Kahani kahi se copy nahi honi chahiye.

Rules:
- Kahani third person me ho. Narrator bankar "main" ya "maine" mat likho.
- Pehli line me jhatka ho, reader ruk jaaye.
- Beech me controversy / galatfehmi / dhokha ho.
- Husband-wife aur family me apnapan aur respect dikhe.
- End me bada twist ho.
- Kahani 650 se 850 shabdo ki ho.
- Chhote-chhote paragraph rakho, mobile par padhne me asaan.
- Bhasha simple Hindi Roman me ho, jaise Facebook par log padhte hai.
- End me reader se ek comment wala sawal ho.
- Title English me ho, bada aur saaf, poster par likhne layak, zyada se zyada 7 shabd.
- Image prompt English me ho, Indian family ka emotional cinematic scene, photo me koi text nahi.

Sirf JSON do, aur kuch nahi. Isi format me:
{{
  "title_en": "English title here",
  "image_prompt": "English image prompt here",
  "story": "Puri kahani yaha, paragraph ke beech khali line",
  "moral": "Ek line ki seekh Hindi Roman me",
  "hashtags": ["#tag1", "#tag2"]
}}
"""

    jawab = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": GROQ_MODEL,
            "messages": [
                {"role": "system", "content": "Tum sirf valid JSON dete ho."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.9,
            "max_tokens": 3000,
        },
        timeout=120,
    )
    jawab.raise_for_status()
    text = jawab.json()["choices"][0]["message"]["content"].strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        shuru = text.find("{")
        khatam = text.rfind("}")
        if shuru == -1 or khatam == -1:
            raise SystemExit("ERROR: Groq ne sahi JSON nahi diya. Ek baar phir Run karo.")
        data = json.loads(text[shuru:khatam + 1])

    data.setdefault("title_en", "A Heart Touching Story")
    data.setdefault("image_prompt", "emotional Indian family at home, cinematic light")
    data.setdefault("story", "")
    data.setdefault("moral", "Rishte paiso se nahi, apnapan se bachte hai.")
    data.setdefault("hashtags", [])
    return data

def caption_banao(data):
    story = data["story"].strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", story) if p.strip()]
    story_dot = "\n.\n".join(paragraphs)

    tags = []
    for tag in list(data.get("hashtags", [])) + DEFAULT_HASHTAGS:
        tag = str(tag).strip()
        if tag and not tag.startswith("#"):
            tag = "#" + tag.replace(" ", "")
        if tag and tag.lower() not in [t.lower() for t in tags]:
            tags.append(tag)
        if len(tags) >= 30:
            break

    caption = (
        f"{data['title_en']}\n"
        ".\n"
        f"{story_dot}\n"
        ".\n"
        f"Seekh: {data['moral']}\n"
        ".\n"
        "Like aur follow jarur kare\n"
        ".\n"
        + " ".join(tags)
    )
    return caption

def pollinations_se_photo(image_prompt):
    pura_prompt = (
        image_prompt
        + ", photorealistic, cinematic, emotional Indian family, "
          "vertical portrait, no text, no words, no watermark, no logo"
    )
    seed = datetime.now().strftime("%Y%m%d")
    url = (
        "https://image.pollinations.ai/prompt/"
        + quote(pura_prompt)
        + f"?width=1080&height=1350&seed={seed}&model=flux&nologo=true"
    )

    for koshish in range(1, 4):
        try:
            print(f"Pollinations photo koshish {koshish}...")
            r = requests.get(url, timeout=180)
            if r.ok and "image" in r.headers.get("Content-Type", "") and len(r.content) > 20000:
                raw_path = os.path.join(OUTPUT_DIR, "raw_photo.jpg")
                with open(raw_path, "wb") as f:
                    f.write(r.content)
                return raw_path
            print("Photo nahi aayi, status:", r.status_code)
        except Exception as e:
            print("Photo error:", e)
        time.sleep(15)

    print("Pollinations fail, backup background ban raha hai. System rukega nahi.")
    img = Image.new("RGB", (1080, 1350), (24, 32, 64))
    draw = ImageDraw.Draw(img)
    for y in range(1350):
        rang = int(24 + (y / 1350) * 70)
        draw.line([(0, y), (1080, y)], fill=(rang, 32, 64 + int(y / 1350 * 40)))
    raw_path = os.path.join(OUTPUT_DIR, "raw_photo.jpg")
    img.save(raw_path, quality=92)
    return raw_path

def font_lo(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def beech_me_likho(draw, text, y, font, rang, chaudi=1080):
    box = draw.textbbox((0, 0), text, font=font)
    x = (chaudi - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=font, fill=rang)
    return y + (box[3] - box[1])

def poster_banao(raw_path, title):
    img = Image.open(raw_path).convert("RGB")
    img = ImageOps.fit(img, (1080, 1350))
    draw = ImageDraw.Draw(img, "RGBA")

    draw.rectangle([0, 0, 1080, 150], fill=(8, 28, 74, 255))
    beech_me_likho(draw, "SACHHI KAHANIYAN OFFICIAL", 32, font_lo(46), (255, 255, 255))
    beech_me_likho(draw, "READ  •  THINK  •  FEEL", 92, font_lo(30, bold=False), (255, 205, 80))

    draw.rectangle([0, 1010, 1080, 1350], fill=(255, 255, 255, 255))
    draw.rectangle([0, 1010, 1080, 1022], fill=(255, 170, 0, 255))

    title = title.upper().strip()
    size = 64
    while size > 34:
        lines = textwrap.wrap(title, width=22)
        if len(lines) <= 3:
            break
        size -= 6
    y = 1050
    for line in textwrap.wrap(title, width=22)[:3]:
        y = beech_me_likho(draw, line, y, font_lo(size), (10, 25, 60)) + 8

    beech_me_likho(draw, "STORY WITH PRIYANKA", 1262, font_lo(34), (180, 30, 40))
    draw.text((760, 1312), "sachhikahaniyanofficial", font=font_lo(20, bold=False), fill=(120, 120, 120))

    img.save(POSTER_PATH, quality=94)
    print("Poster ready:", POSTER_PATH)

def facebook_post_karo(caption):
    if not FB_PAGE_ID or not FB_PAGE_TOKEN:
        print("FB_PAGE_ID / FB_PAGE_TOKEN nahi hai, isliye auto-post skip.")
        print("Poster aur story output me save hai, wahi se download karke post kar do.")
        return

    with open(POSTER_PATH, "rb") as photo:
        r = requests.post(
            f"https://graph.facebook.com/v21.0/{FB_PAGE_ID}/photos",
            data={"caption": caption, "access_token": FB_PAGE_TOKEN},
            files={"source": photo},
            timeout=180,
        )
    print("Facebook jawab:", r.status_code, r.text[:500])
    if r.ok:
        print("FACEBOOK POST HO GAYA.")
    else:
        print("FACEBOOK POST FAIL. Token check karo, poster output me safe hai.")

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    theme = aaj_ka_theme()
    print("Aaj ka theme:", theme)

    data = groq_se_story(theme)
    print("Title:", data["title_en"])

    caption = caption_banao(data)
    with open(STORY_PATH, "w", encoding="utf-8") as f:
        f.write(data["story"])
    with open(CAPTION_PATH, "w", encoding="utf-8") as f:
        f.write(caption)

    raw = pollinations_se_photo(data["image_prompt"])
    poster_banao(raw, data["title_en"])
    facebook_post_karo(caption)
    print("KAAM KHATAM. output/poster.jpg aur output/caption.txt ready hai.")

if __name__ == "__main__":
    main()

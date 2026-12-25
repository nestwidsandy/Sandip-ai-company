#!/usr/bin/env python3
"""Generate and publish one Hindi story poster for Sachhi Kahaniyan Official."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path("output")
RETRY_STATUSES = {429, 500, 502, 503, 504}


def fail(message):
    print(f"FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def request_json(url, payload, headers, timeout=60):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method="POST" if payload is not None else "GET",
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code in RETRY_STATUSES and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            raise
        except urllib.error.URLError as error:
            fail(f"Network error: {error.reason}")
    fail("Gemini request retries exhausted")


def create_story(key):
    prompt = """सच्ची कहानियाँ Official के लिए एक लंबी, भावनात्मक हिंदी पारिवारिक कहानी लिखें।
विषय: विश्वासघात और न्यायसंगत पलटवार। केवल तीसरे व्यक्ति में वर्णन हो; प्रथम/द्वितीय व्यक्ति की कहानी-वाचक भाषा नहीं।
पहली पंक्ति जोरदार हुक हो। बीच में विवादास्पद नैतिक मोड़ हो। अंत रहस्य और ठीक इस सवाल पर हो: "Aap hote to kya karte?"
रचना: शीर्षक "Story with Priyanka", फिर "Part 1", फिर कहानी। हर 2 या 3 पंक्तियों के बाद अकेली डॉट वाली पंक्ति (.) दें।
कहानी के बाद अलग पंक्ति "Sikh" और फिर "like aur follow jarur kare" लिखें।
अंतिम भाग में ठीक 30 प्रचलित, प्रसंगानुकूल हैशटैग हों। केवल पोस्ट का पूरा कैप्शन दें, अतिरिक्त टिप्पणी नहीं।"""
    headers = {"Content-Type": "application/json", "x-goog-api-key": key}
    try:
        catalog = request_json(
            "https://generativelanguage.googleapis.com/v1beta/models",
            None,
            headers,
        )
    except urllib.error.HTTPError as error:
        fail(f"HTTP {error.code}")
    models = [
        item.get("name", "")
        for item in catalog.get("models", [])
        if "generateContent" in item.get("supportedGenerationMethods", [])
        and item.get("name")
    ]
    models.sort(key=lambda name: ("flash" not in name.lower(), "image" in name.lower(), name))
    if not models:
        fail("No Gemini text-generation models are available")
    for model in models:
        try:
            result = request_json(
                f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent",
                {"contents": [{"parts": [{"text": prompt}]}]},
                headers,
            )
        except urllib.error.HTTPError as error:
            if error.code == 404:
                continue
            fail(f"HTTP {error.code}")
        try:
            caption = result["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError, TypeError):
            continue
        if caption:
            return caption
    fail("No discovered Gemini model generated story text")


def make_poster():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1080, 1080), "#142337")
    draw = ImageDraw.Draw(image)
    for y in range(1080):
        blend = y / 1079
        color = tuple(round(a * (1 - blend) + b * blend) for a, b in zip((16, 27, 44), (38, 58, 80)))
        draw.line((0, y, 1079, y), fill=color)
    draw.ellipse((740, 35, 1080, 375), fill="#26384a")
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    def centered(text, y, size, color, font_path=regular):
        font = ImageFont.truetype(font_path, size)
        draw.text((540, y), text, anchor="mm", fill=color, font=font)

    centered("SACHHI KAHANIYAN OFFICIAL", 150, 38, "#e9c779", bold)
    centered("Story with Priyanka", 335, 52, "#ffffff")
    centered("BETRAYAL", 525, 88, "#f3d28a", bold)
    centered("& PAYBACK", 640, 76, "#ffffff", bold)
    centered("PART 1", 790, 48, "#e9c779", bold)
    draw.text(
        (1035, 1040),
        "sachhikahaniyanofficial",
        anchor="rs",
        fill="#aab3bc",
        font=ImageFont.truetype(regular, 22),
    )
    image.save(OUTPUT / "post_now.png", format="PNG")


def publish(page_id, token, caption):
    boundary = "----PostNowBoundary"
    image = (OUTPUT / "post_now.png").read_bytes()
    fields = {"access_token": token, "caption": caption}
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    body.extend(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"post_now.png\"\r\nContent-Type: image/png\r\n\r\n".encode()
    )
    body.extend(image)
    body.extend(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        f"https://graph.facebook.com/v23.0/{page_id}/photos",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        fail(f"Facebook HTTP {error.code}")
    except urllib.error.URLError:
        fail("Could not reach Facebook Graph API")
    if result.get("error"):
        fail(f"Facebook Graph API error code {result['error'].get('code', 'unknown')}")
    post_id = result.get("post_id") or result.get("id")
    if not post_id:
        fail("Facebook response did not include a post ID")
    print(f"POSTED: {post_id}")


def main():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        fail("GEMINI_API_KEY")
    caption = create_story(key)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "post_now.txt").write_text(caption + "\n", encoding="utf-8")
    make_poster()
    page_id = os.environ.get("FACEBOOK_PAGE_ID", "").strip()
    token = os.environ.get("FACEBOOK_PAGE_TOKEN", "").strip()
    missing = [
        name
        for name, value in (
            ("FACEBOOK_PAGE_TOKEN", token),
            ("FACEBOOK_PAGE_ID", page_id),
        )
        if not value
    ]
    if missing:
        fail(", ".join(missing))
    publish(page_id, token, caption)


if __name__ == "__main__":
    main()

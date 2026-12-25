#!/usr/bin/env python3
"""Generate and publish one Hindi story poster for Sachhi Kahaniyan Official."""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OUTPUT = Path("output")
RETRY_STATUSES = {429, 500, 502, 503, 504}


def fail(message):
    print(f"FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def request_json(url, payload, headers, timeout=60):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code in RETRY_STATUSES and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            fail(f"HTTP {error.code}")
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
    result = request_json(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
        {"contents": [{"parts": [{"text": prompt}]}]},
        {"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        caption = result["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        fail("Gemini returned no story text")
    if not caption:
        fail("Gemini returned an empty story")
    return caption


def make_poster():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080">
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#101b2c"/><stop offset="1" stop-color="#263a50"/></linearGradient></defs>
<rect width="1080" height="1080" fill="url(#bg)"/>
<circle cx="910" cy="225" r="190" fill="#d2a65a" opacity=".11"/>
<text x="540" y="150" text-anchor="middle" fill="#e9c779" font-family="DejaVu Sans" font-size="38" letter-spacing="3">SACHHI KAHANIYAN OFFICIAL</text>
<text x="540" y="335" text-anchor="middle" fill="#ffffff" font-family="DejaVu Sans" font-size="52">Story with Priyanka</text>
<text x="540" y="525" text-anchor="middle" fill="#f3d28a" font-family="DejaVu Sans" font-size="88" font-weight="bold">BETRAYAL</text>
<text x="540" y="640" text-anchor="middle" fill="#ffffff" font-family="DejaVu Sans" font-size="76" font-weight="bold">&amp; PAYBACK</text>
<text x="540" y="790" text-anchor="middle" fill="#e9c779" font-family="DejaVu Sans" font-size="48">PART 1</text>
<text x="1035" y="1040" text-anchor="end" fill="#ffffff" opacity=".55" font-family="DejaVu Sans" font-size="22">sachhikahaniyanofficial</text>
</svg>"""
    svg_path = OUTPUT / "post_now.svg"
    svg_path.write_text(svg, encoding="utf-8")
    try:
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(svg_path),
             "-frames:v", "1", str(OUTPUT / "post_now.png")],
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        fail("Could not render poster PNG")
    svg_path.unlink()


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
    secrets = ("GEMINI_API_KEY", "FACEBOOK_PAGE_TOKEN", "FACEBOOK_PAGE_ID")
    missing = [name for name in secrets if not os.environ.get(name, "").strip()]
    if missing:
        fail(", ".join(missing))
    key, token, page_id = (os.environ[name].strip() for name in secrets)
    caption = create_story(key)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "post_now.txt").write_text(caption + "\n", encoding="utf-8")
    make_poster()
    publish(page_id, token, caption)


if __name__ == "__main__":
    main()

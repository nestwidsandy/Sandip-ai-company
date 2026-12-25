#!/usr/bin/env python3
"""Generate and publish one page-specific post to each configured Facebook Page."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KEY = os.getenv("GEMINI_API_KEY", "").strip()
OUTPUT = Path("output")
PAGES = (
    {
        "name": "Sachi Kahaniyan Official",
        "slug": "sachi_kahaniyan_official",
        "token_secret": "SACHHI_FB_PAGE_TOKEN",
        "id_secret": "SACHHI_FB_PAGE_ID",
        "title": "Maa, Papa Aur Parivaar",
        "accent": "#e8bd72",
        "prompt": """Write an engaging Hindi maa, papa, and parivar emotional story, Part 1, for Sachi Kahaniyan Official. Start with a compelling hook and end on suspense. Return only the complete Facebook caption.""",
        "fallback_caption": """माँ की पुरानी अलमारी में नील को एक चिट्ठी मिली। उस पर उसके पिता की लिखावट थी: “जब तुम यह पढ़ोगे, तब तुम्हें हमारे परिवार का सबसे बड़ा सच पता चल चुका होगा।” नील ने काँपते हाथों से अगली पंक्ति पढ़ी—और तभी दरवाज़े पर दस्तक हुई।\n\nPart 1""",
    },
    {
        "name": "Story With Priyanka",
        "slug": "story_with_priyanka",
        "token_secret": "PRIYANKA_FB_PAGE_TOKEN",
        "id_secret": "PRIYANKA_FB_PAGE_ID",
        "title": "Dil Se Dil Tak",
        "accent": "#e6a6b5",
        "prompt": """Write a Hindi Dil Se Dil Tak emotional story, Part 1, for Story With Priyanka, with a separate section of simple, safe ghar ke upay. Do not present remedies as medical treatment or guarantees. End the story with suspense. Return only the complete Facebook caption.""",
        "fallback_caption": """कई दिनों की चुप्पी के बाद, मीरा ने अपने भाई को एक चिट्ठी लिखी। जवाब में सिर्फ़ एक पुरानी तस्वीर आई—और उसके पीछे लिखे नाम ने मीरा को चौंका दिया।\n\nघर का सरल उपाय: रोज़ कुछ मिनट परिवार के साथ बिना किसी व्यवधान के बैठकर बात करें। यह इलाज नहीं, बस एक-दूसरे को सुनने की छोटी आदत है।\n\nPart 1""",
    },
    {
        "name": "Supreme Properties",
        "slug": "supreme_properties",
        "token_secret": "SUPREME_FB_PAGE_TOKEN",
        "id_secret": "SUPREME_FB_PAGE_ID",
        "title": "PROPERTY INSIGHTS",
        "accent": "#d8b56d",
        "prompt": """Write a professional English property post for Supreme Properties. Do not write a story or invent a flat, price, location, availability, owner detail, or specific deal. Return only the complete Facebook caption.""",
        "fallback_caption": """Thinking about your property requirements? Supreme Properties welcomes a professional conversation about your general real estate needs. No specific listings or availability are represented here.\n\nNestWidSandy EST 2004""",
    },
)


class PostError(Exception):
    pass


def ask_ultron(prompt):
    for model in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash"]:
        config = {"maxOutputTokens": 512}
        if model.startswith("gemini-3"):
            config["thinkingConfig"] = {"thinkingLevel": "low"}
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": config,
        }).encode()
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        for attempt in range(3):
            req = urllib.request.Request(
                url, data=body,
                headers={"Content-Type": "application/json", "x-goog-api-key": KEY},
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.load(r)
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as e:
                print("ERROR", model, e.code)
                if e.code != 503:
                    break
                time.sleep(5)
            except (urllib.error.URLError, TimeoutError):
                print("ERROR", model, "network")
                break
    raise SystemExit("FAILED: Ultron did not reply")


def make_poster(page):
    image = Image.new("RGB", (1080, 1080), "#142337")
    draw = ImageDraw.Draw(image)
    for y in range(1080):
        t = y / 1079
        color = tuple(round(a * (1 - t) + b * t) for a, b in zip((16, 27, 44), (38, 58, 80)))
        draw.line((0, y, 1079, y), fill=color)
    draw.ellipse((770, 25, 1110, 365), fill="#26384a")
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    def centered(text, y, size, color, font_path=regular):
        font = ImageFont.truetype(font_path, size)
        draw.text((540, y), text, anchor="mm", fill=color, font=font)

    centered(page["name"], 150, 38, page["accent"], bold)
    centered(page["title"], 440, 68 if len(page["title"]) < 24 else 52, "#ffffff", bold)
    centered(
        "PART 1" if page["slug"] != "supreme_properties" else "PROPERTY GUIDANCE",
        590, 42, page["accent"], bold,
    )
    if page["slug"] == "supreme_properties":
        centered("NestWidSandy EST 2004", 710, 38, "#ffffff", regular)
    draw.line((360, 800, 720, 800), fill=page["accent"], width=3)
    centered(page["name"], 900, 28, "#c4cbd2")
    path = OUTPUT / f"{page['slug']}.png"
    image.save(path, format="PNG")
    return path


def publish_photo(page_id, token, image_path, caption):
    boundary = "----PostNow" + uuid.uuid4().hex
    body = bytearray()
    for name, value in (("access_token", token), ("caption", caption)):
        body.extend(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode("utf-8")
        )
    body.extend(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"{image_path.name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
    )
    body.extend(image_path.read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode())
    request = urllib.request.Request(
        f"https://graph.facebook.com/v23.0/{page_id}/photos",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise PostError(f"Facebook HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise PostError("Facebook request timed out or could not connect") from None
    if result.get("error"):
        raise PostError(f"Facebook API error code {result['error'].get('code', 'unknown')}")
    post_id = result.get("post_id") or result.get("id")
    if not post_id:
        raise PostError("Facebook response did not include a post ID")
    return post_id


def process_page(page):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    token = os.environ.get(page["token_secret"], "").strip()
    poster = make_poster(page)
    try:
        caption = ask_ultron(page["prompt"])
    except SystemExit as error:
        if token:
            raise
        print(f"CAPTION FALLBACK: {page['name']} | {error}", file=sys.stderr)
        caption = page["fallback_caption"]
    (OUTPUT / f"{page['slug']}.txt").write_text(caption + "\n", encoding="utf-8")

    if not token:
        print(f"TOKEN MISSING: {page['name']}")
        return "TOKEN MISSING"

    page_id = os.environ.get(page["id_secret"], "").strip()
    if not page_id:
        raise PostError(f"Missing page ID secret: {page['id_secret']}")
    post_id = publish_photo(page_id, token, poster, caption)
    print(f"POSTED: {page['name']} | {post_id}")
    return "POSTED"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    status_file = OUTPUT / "post_now_status.txt"
    statuses = []
    failures = 0
    for page in PAGES:
        try:
            status = process_page(page)
        except PostError as error:
            failures += 1
            status = f"FAILED: {error}"
            print(f"FAILED: {page['name']} | {error}", file=sys.stderr)
        except (OSError, ValueError) as error:
            failures += 1
            status = f"FAILED: {type(error).__name__}: {error}"
            print(f"FAILED: {page['name']} | {type(error).__name__}: {error}", file=sys.stderr)
        except SystemExit as error:
            failures += 1
            status = f"FAILED: {error}"
            print(f"FAILED: {page['name']} | {error}", file=sys.stderr)
        statuses.append(f"{page['name']}: {status}")
        status_file.write_text("\n".join(statuses) + "\n", encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create and publish one page-specific post to each configured Facebook Page."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
RETRY_STATUSES = (429, 500, 502, 503, 504)
OUTPUT = Path("output")
PAGES = (
    {
        "name": "Sachi Kahaniyan Official",
        "slug": "sachi_kahaniyan_official",
        "id_secret": "SACHHI_FB_PAGE_ID",
        "token_secret": "SACHHI_FB_PAGE_TOKEN",
        "title": "Maa, Papa Aur Parivaar",
        "accent": "#e8bd72",
        "prompt": """Write a long, emotional Hindi family story, Part 1, for Sachi Kahaniyan Official about maa, papa, and parivar. Use Hindi. Start with a strong hook and end with suspense. After the story put a standalone line "Sikh", then exactly 30 relevant hashtags. Return only the complete Facebook caption.""",
    },
    {
        "name": "Story With Priyanka",
        "slug": "story_with_priyanka",
        "id_secret": "PRIYANKA_FB_PAGE_ID",
        "token_secret": "PRIYANKA_FB_PAGE_TOKEN",
        "title": "Dil Se Dil Tak",
        "accent": "#e6a6b5",
        "prompt": """Write a Hindi "Dil Se Dil Tak" emotional story, Part 1, for Story With Priyanka, and include a separate useful section of safe, simple ghar ke upay. Do not present remedies as medical treatment or guarantees. End the story with suspense. After the story and remedies put a standalone line "Sikh", then exactly 30 relevant hashtags. Return only the complete Facebook caption.""",
    },
    {
        "name": "Supreme Properties",
        "slug": "supreme_properties",
        "id_secret": "SUPREME_FB_PAGE_ID",
        "token_secret": "SUPREME_FB_PAGE_TOKEN",
        "title": "PROPERTY INSIGHTS",
        "accent": "#d8b56d",
        "prompt": """Write a concise, professional English Facebook post for Supreme Properties. Include the exact brand text "NestWidSandy EST 2004" and a helpful general invitation to discuss property requirements. Do not write a story or invent a property, flat, location, price, availability, owner, or specific deal. Keep it factual and polished.""",
    },
)


class PostError(Exception):
    pass


def ask_ultron(q):
    if not GEMINI_API_KEY:
        return "ERROR: GEMINI_API_KEY missing"
    models = []
    for model in (GEMINI_MODEL, "gemini-3.6-flash", "gemini-2.5-flash"):
        if model and model not in models:
            models.append(model)
    last_error = "ERROR: No Gemini model returned text"
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        configs = [{"maxOutputTokens": 512}]
        if model.startswith("gemini-3"):
            configs.insert(0, {"maxOutputTokens": 512, "thinkingConfig": {"thinkingLevel": "low"}})
        for config_index, config in enumerate(configs):
            body = json.dumps(
                {
                    "contents": [{"parts": [{"text": q}]}],
                    "generationConfig": config,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY},
            )
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(request, timeout=60) as response:
                        result = json.load(response)
                    text = "".join(
                        part.get("text", "")
                        for part in result["candidates"][0]["content"]["parts"]
                    ).strip()
                    if text:
                        return text
                    last_error = f"ERROR: {model} returned no text"
                    break
                except urllib.error.HTTPError as error:
                    last_error = f"ERROR: HTTP {error.code}"
                    if error.code in RETRY_STATUSES and attempt < 2:
                        time.sleep(2**attempt)
                        continue
                    if error.code == 400 and config_index == 0 and len(configs) > 1:
                        break
                    break
                except (urllib.error.URLError, TimeoutError, KeyError, IndexError, TypeError, ValueError):
                    last_error = f"ERROR: {model} request failed"
                    break
    return last_error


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
    centered("PART 1" if page["slug"] != "supreme_properties" else "PROPERTY GUIDANCE", 590, 42, page["accent"], bold)
    if page["slug"] == "supreme_properties":
        centered("NestWidSandy EST 2004", 710, 38, "#ffffff", regular)
    draw.line((360, 800, 720, 800), fill=page["accent"], width=3)
    draw.text(
        (540, 900),
        page["name"],
        anchor="mm",
        fill="#c4cbd2",
        font=ImageFont.truetype(regular, 28),
    )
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


def process_page(page, key):
    page_id = os.environ.get(page["id_secret"], "").strip()
    token = os.environ.get(page["token_secret"], "").strip()
    missing = [name for name, value in ((page["id_secret"], page_id), (page["token_secret"], token)) if not value]
    if missing:
        raise PostError(f"Missing secret(s): {', '.join(missing)}")
    if not key:
        raise PostError("Missing secret: GEMINI_API_KEY")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    caption = ask_ultron(page["prompt"])
    if caption.startswith("ERROR:"):
        raise PostError(caption)
    (OUTPUT / f"{page['slug']}.txt").write_text(caption + "\n", encoding="utf-8")
    poster = make_poster(page)
    return publish_photo(page_id, token, poster, caption)


def main():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    failures = 0
    for page in PAGES:
        try:
            post_id = process_page(page, key)
            print(f"POSTED: {page['name']} | {post_id}")
        except PostError as error:
            failures += 1
            print(f"FAILED: {page['name']} | {error}", file=sys.stderr)
        except (OSError, ValueError) as error:
            failures += 1
            print(f"FAILED: {page['name']} | {type(error).__name__}: {error}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

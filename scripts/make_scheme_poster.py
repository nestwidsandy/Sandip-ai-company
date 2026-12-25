#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


MODEL_API = "https://generativelanguage.googleapis.com/v1beta/models"
PHOTO_URL = (
    "https://images.unsplash.com/photo-1497366754035-f200968a6e72"
    "?auto=format&fit=crop&w=1440&h=1800&q=88"
)
LICENSE_URL = "https://unsplash.com/license"
OUT = Path("output/groups")
TARGET = OUT / "rs399-scheme-poster.png"


def safe_error_body(error, api_key):
    body = error.read().decode("utf-8", errors="replace")
    body = body.replace(api_key, "[REDACTED]")
    body = re.sub(r"https?://\S+", "[URL REDACTED]", body)
    try:
        parsed = json.loads(body)
        err = parsed.get("error", {})
        return json.dumps(
            {
                "status": err.get("status", "UNKNOWN"),
                "code": err.get("code", error.code),
                "message": err.get("message", "No message returned"),
            },
            ensure_ascii=True,
        )
    except json.JSONDecodeError:
        return body[:2000]


def check_gemini_models():
    log_path = OUT / "gemini-image-model-check.log"
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        log_path.write_text("GEMINI_API_KEY is missing from Actions secrets.\n", encoding="utf-8")
        print("GEMINI_API_KEY missing; no Gemini model check was possible.")
        return []

    url = f"{MODEL_API}?key={urllib.parse.quote(api_key, safe='')}"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = safe_error_body(error, api_key)
        log_path.write_text(f"Gemini model-list HTTP {error.code}: {detail}\n", encoding="utf-8")
        print(f"Gemini model-list HTTP {error.code}; exact sanitized error saved to {log_path}.")
        return []
    except (urllib.error.URLError, TimeoutError) as error:
        detail = f"{type(error).__name__}: {error}"
        detail = detail.replace(api_key, "[REDACTED]")
        log_path.write_text(f"Gemini model-list request failed: {detail}\n", encoding="utf-8")
        print(f"Gemini model-list request failed; exact sanitized error saved to {log_path}.")
        return []

    candidates = []
    for model in data.get("models", []):
        name = model.get("name", "")
        methods = model.get("supportedGenerationMethods", [])
        if ("predict" in methods and "imagen" in name.lower()) or (
            "generateContent" in methods
            and re.search(r"(^|[/-_])(image|imagen)([-_/.]|$)", name.lower())
        ):
            candidates.append(name)

    lines = ["Image-capable model candidates returned by Gemini:"]
    lines.extend(sorted(candidates) if candidates else ["No free image model confirmed."])
    lines.append("The model-list API does not expose free-tier eligibility.")
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return candidates


def download_photo(path):
    request = urllib.request.Request(
        PHOTO_URL,
        headers={"User-Agent": "Sandip-AI-Company-poster-test/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            content_type = response.headers.get("Content-Type", "")
            if not content_type.startswith("image/"):
                raise RuntimeError(f"Unsplash returned non-image content ({content_type}).")
            path.write_bytes(response.read())
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Unsplash download failed with HTTP {error.code}.") from None
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Unsplash download failed: {type(error.reason).__name__}: {error.reason}"
        ) from None
    except TimeoutError:
        raise RuntimeError("Unsplash photo download timed out.") from None


def make_poster(photo, phone_one, phone_two):
    tmp = OUT / ".rs399-poster-work"
    tmp.mkdir(parents=True, exist_ok=True)
    content = {
        "heading.txt": "MONTHLY POSTING SCHEME",
        "price.txt": "Rs. 399 Only",
        "daily.txt": "2 Posts Per Day",
        "weekend.txt": "Saturday-Sunday 5 Posts",
        "groups.txt": "Kandivali East  |  Thakur Village\nThakur Complex  |  Siddharth Nagar",
        "phone.txt": f"Phone: {phone_one}, {phone_two}",
        "facebook.txt": "Facebook: nestwidsandy",
        "instagram.txt": "Instagram: @nestwidsandy",
        "youtube.txt": "YouTube: @nestwidsandy",
    }
    files = {}
    for filename, text in content.items():
        file_path = tmp / filename
        file_path.write_text(text, encoding="utf-8")
        files[filename] = file_path

    font = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    sans = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    vf = (
        "scale=1080:1350:force_original_aspect_ratio=increase,"
        "crop=1080:1350,"
        "drawbox=x=0:y=0:w=1080:h=1350:color=0x5C4521@0.20:t=fill,"
        "drawbox=x=28:y=28:w=1024:h=1294:color=0xD6B45C:t=5,"
        "drawbox=x=52:y=52:w=976:h=1246:color=0xD6B45C@0.50:t=2,"
        "drawbox=x=84:y=88:w=912:h=1174:color=0xFFFDF6@0.94:t=fill,"
        f"drawtext=fontfile={font}:textfile={files['heading.txt']}:"
        "fontcolor=0x17243A:fontsize=46:x=(w-text_w)/2:y=142,"
        f"drawtext=fontfile={font}:textfile={files['price.txt']}:"
        "fontcolor=0x9A7130:fontsize=61:x=(w-text_w)/2:y=245,"
        "drawbox=x=245:y=345:w=590:h=3:color=0xD6B45C:t=fill,"
        f"drawtext=fontfile={sans}:textfile={files['daily.txt']}:"
        "fontcolor=0x17243A:fontsize=40:x=(w-text_w)/2:y=400,"
        f"drawtext=fontfile={sans}:textfile={files['weekend.txt']}:"
        "fontcolor=0x17243A:fontsize=34:x=(w-text_w)/2:y=475,"
        f"drawtext=fontfile={sans}:textfile={files['groups.txt']}:"
        "fontcolor=0x29354A:fontsize=27:line_spacing=18:"
        "x=(w-text_w)/2:y=600,"
        "drawbox=x=175:y=755:w=730:h=2:color=0xD6B45C:t=fill,"
        f"drawtext=fontfile={sans}:textfile={files['phone.txt']}:"
        "fontcolor=0x17243A:fontsize=25:x=(w-text_w)/2:y=820,"
        f"drawtext=fontfile={sans}:textfile={files['facebook.txt']}:"
        "fontcolor=0x29354A:fontsize=24:x=(w-text_w)/2:y=890,"
        f"drawtext=fontfile={sans}:textfile={files['instagram.txt']}:"
        "fontcolor=0x29354A:fontsize=24:x=(w-text_w)/2:y=945,"
        f"drawtext=fontfile={sans}:textfile={files['youtube.txt']}:"
        "fontcolor=0x29354A:fontsize=24:x=(w-text_w)/2:y=1000"
    )
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(photo), "-frames:v", "1",
                "-vf", vf, "-update", "1", str(TARGET),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError:
        raise RuntimeError("Poster composer dependency ffmpeg is unavailable.") from None
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()[-1:]
        raise RuntimeError("Poster composition failed: " + (detail[0] if detail else "ffmpeg error")) from None

    source = OUT / "rs399-scheme-photo-source.txt"
    source.write_text(
        f"Photo: {PHOTO_URL}\nLicense: {LICENSE_URL}\n"
        "Source: Unsplash free license; image URL retained for attribution.\n",
        encoding="utf-8",
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    check_gemini_models()
    photo = OUT / ".rs399-scheme-photo.jpg"
    try:
        download_photo(photo)
        phone_one = os.environ.get("RS399_POSTER_PHONE_PRIMARY")
        phone_two = os.environ.get("RS399_POSTER_PHONE_SECONDARY")
        if not phone_one or not phone_two:
            raise RuntimeError("Poster contact Actions secrets are missing.")
        make_poster(photo, phone_one, phone_two)
        print(f"POSTER_CREATED: {TARGET}")
        return 0
    except RuntimeError as error:
        error_log = OUT / "rs399-scheme-poster-error.log"
        message = str(error).replace(
            os.environ.get("RS399_POSTER_PHONE_PRIMARY", "not-a-phone"),
            "[REDACTED]",
        ).replace(
            os.environ.get("RS399_POSTER_PHONE_SECONDARY", "not-a-phone"),
            "[REDACTED]",
        )
        error_log.write_text(message + "\n", encoding="utf-8")
        print(f"POSTER_NOT_CREATED: {message}")
        return 1
    finally:
        photo.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())

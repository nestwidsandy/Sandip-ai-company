#!/usr/bin/env python3
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


API_ROOT = "https://generativelanguage.googleapis.com/v1beta"
API_TIMEOUT = 12
PAGE_MAP = {
    "sachhi-kahaniyan": ("Sachhi Kahaniyan Official", "output/sachhi-kahaniyan"),
    "story-with-priyanka": ("Story with Priyanka", "output/story-with-priyanka"),
    "nestwidsandy-real-estate": ("nestwidsandy", "output/real-estate/nestwidsandy"),
    "google-nestwidsandy": ("Google", "output/google/nestwidsandy"),
    "supreme-properties": ("Supreme Properties", "output/real-estate/supreme-properties"),
    "linkedin": ("Supreme Properties", "output/linkedin"),
    "comments": ("Comment Draft", "output/comments"),
    "facebook-groups": ("Facebook Groups", "output/groups"),
}


def gemini_request(key, path, payload=None, timeout=API_TIMEOUT):
    separator = "&" if "?" in path else "?"
    url = f"{API_ROOT}/{path}{separator}key={urllib.parse.quote(key, safe='')}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError:
        raise RuntimeError("Gemini API request was rejected.") from None
    except urllib.error.URLError:
        raise RuntimeError("Gemini API could not be reached.") from None
    except TimeoutError:
        raise RuntimeError("Gemini API read timed out.") from None


def discover_text_models(key):
    result = gemini_request(key, "models")
    models = [
        model["name"]
        for model in result.get("models", [])
        if "generateContent" in model.get("supportedGenerationMethods", [])
    ]
    models.sort(
        key=lambda name: (
            "flash" not in name.lower(),
            "image" in name.lower(),
            name,
        )
    )
    return models


def discover_image_models(key):
    result = gemini_request(key, "models")
    names = []
    for model in result.get("models", []):
        methods = model.get("supportedGenerationMethods", [])
        name = model.get("name", "")
        if "predict" in methods or "generateContent" in methods:
            if any(word in name.lower() for word in ("image", "imagen", "gemini")):
                names.append(name)
    names.sort(key=lambda name: ("imagen" not in name.lower(), name))
    return names


def generate_text(key, prompt):
    last_error = None
    models = discover_text_models(key)
    if not models:
        raise RuntimeError("No discovered Gemini model supports text generation.")
    for model in models[:1]:
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.8, "maxOutputTokens": 3072},
        }
        try:
            result = gemini_request(key, f"{model}:generateContent", payload)
            candidates = result.get("candidates", [])
            if not candidates:
                continue
            text = "".join(
                part.get("text", "")
                for part in candidates[0].get("content", {}).get("parts", [])
            ).strip()
            if text:
                return model, text
        except RuntimeError as error:
            last_error = error
    raise RuntimeError("No discovered Gemini model generated text.") from last_error


def generate_poster(key, heading, caption, output_path):
    prompt = (
        "Create one premium realistic 1080x1920 poster, not an SVG, flat cartoon, "
        "or text card. Clean white or cream background, thin gold border, elegant "
        "corners, large 3D English heading, realistic detailed subject and props, "
        "balanced premium spacing, and no spelling errors. "
        f"English heading: {heading}. Supporting copy: {caption[:500]}"
    )
    models = discover_image_models(key)
    for model in models[:1]:
        try:
            if "imagen" in model.lower():
                payload = {
                    "instances": [{"prompt": prompt}],
                    "parameters": {"sampleCount": 1, "aspectRatio": "9:16"},
                }
                result = gemini_request(key, f"{model}:predict", payload)
                for prediction in result.get("predictions", []):
                    encoded = prediction.get("bytesBase64Encoded")
                    if encoded:
                        output_path.write_bytes(base64.b64decode(encoded))
                        return model
            else:
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
                }
                result = gemini_request(key, f"{model}:generateContent", payload)
                for candidate in result.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            output_path.write_bytes(base64.b64decode(inline["data"]))
                            return model
        except RuntimeError:
            continue
    return None


def prompts_for_run(now):
    themes = ["maa-beti", "baap-beti", "pati-patni", "saas-bahu", "dhokha palatwaar", "papa ka karz", "adhuri mohabbat"]
    theme = themes[(now.timetuple().tm_yday + now.hour) % len(themes)]
    belief = "tantric belief" if (now.hour // 3) % 2 == 0 else "home remedy"
    return {
        "sachhi-kahaniyan": (
            "Write a 500-650 word Hindi emotional story in third person only; "
            "do not use main or maine. "
            f"Theme: {theme}. Start with a strong hook. Include a middle twist, "
            "Part 1 and Part 2, a final comment question, Moral, exactly 30 hashtags, "
            "and end with 'like aur follow jarur kare'. Poster heading must be English "
            "and show only Sachhi Kahaniyan Official."
        ),
        "story-with-priyanka": (
            f"Write a 250-350 word Hindi post about 4-item {belief} information. "
            "For household remedies, include a clear doctor-advice line and never claim "
            "a cure for serious disease. Do not include vashikaran, black magic, or "
            "harmful tantric work. End with a comment question and like/follow request."
        ),
        "nestwidsandy-real-estate": (
            "Write a professional English Mumbai real-estate post with a fresh topic, "
            "hook, and comment question. Cover only verified public information, include "
            "the source link, and cover Kandivali, Goregaon, Malad, Borivali, rent, flat "
            "rates, home loans, RERA, stamp duty, ready flats, 1BHK, or 2BHK. Never invent "
            "prices or projects. Add 15-20 hashtags."
        ),
        "google-nestwidsandy": (
            "Adapt one nestwidsandy Mumbai real-estate topic into a short English Google "
            "Business post. Include 3-5 hashtags and a call or message line. Never invent "
            "prices or projects and include a verified source link."
        ),
        "supreme-properties": (
            "Write a professional English Supreme Properties Mumbai real-estate post with "
            "a fresh verified public source and link, hook, comment question, and 15-20 "
            "hashtags. Never invent prices or projects."
        ),
        "linkedin": (
            "Write a distinct professional English Supreme Properties LinkedIn post about "
            "Mumbai real estate. Include one sourced insight, a clear hook, and 5-8 hashtags."
        ),
        "comments": (
            "Prepare eight useful, respectful comment drafts for content review. "
            "Do not like or comment automatically. Separate drafts with numbered lines."
        ),
        "facebook-groups": (
            "Create an English poster concept and decline message for these Facebook "
            "groups: Kandivali East, Thakur Village, Thakur Complex, Siddharth Nagar. "
            "Monthly scheme is Rs. 399. Members get 2 approved posts per day and "
            "5 approved posts on Saturday and Sunday. Include the exact decline "
            "message: Hello, your post was not approved because free posting is closed "
            "in this group. Monthly scheme is Rs. 399 only. You will get 2 approved "
            "posts per day. Saturday and Sunday, 5 approved posts. After payment, "
            "your posts will be approved as per this limit. For joining, contact "
            "the group administrator privately. Thank you."
        ),
    }


def extract_heading(text, fallback):
    lines = [line.strip().strip("*#") for line in text.splitlines() if line.strip()]
    for line in lines:
        if len(line) >= 3:
            return line[:80]
    return fallback


def generate_voice_video(text, poster_path, output_path, stamp):
    plain_text = "\n".join(
        line for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    if not plain_text:
        return None

    work = output_path.parent
    tts_text = work / f"tts-{stamp}.txt"
    voice_mp3 = work / f"voice-{stamp}.mp3"
    tts_text.write_text(plain_text, encoding="utf-8")
    try:
        subprocess.run(
            [
                "edge-tts",
                "--voice",
                "hi-IN-SwaraNeural",
                "--rate=-8%",
                "--file",
                str(tts_text),
                "--write-media",
                str(voice_mp3),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if poster_path and poster_path.is_file():
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    str(poster_path),
                    "-i",
                    str(voice_mp3),
                    "-vf",
                    "scale=1080:1920:force_original_aspect_ratio=decrease,"
                    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-shortest",
                    "-t",
                    "180",
                    str(output_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=0x1a1033:s=1080x1920",
                    "-i",
                    str(voice_mp3),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-shortest",
                    "-t",
                    "180",
                    str(output_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        return output_path
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    finally:
        tts_text.unlink(missing_ok=True)


def write_fallback_drafts(now):
    stamp = now.strftime("%Y-%m-%d-%H%M")
    prompts = prompts_for_run(now)
    for page_key, (brand, directory) in PAGE_MAP.items():
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        description = out / f"{page_key}-{stamp}-description.md"
        description.write_text(
            f"{brand}\n\nDraft pending: Gemini generation unavailable.\n\n"
            f"Draft status: NOT READY FOR PUBLICATION. Text generation unavailable.\n\n",
            encoding="utf-8",
        )

    groups = Path("output/groups")
    groups.mkdir(parents=True, exist_ok=True)
    message = (
        "Hello, your post was not approved because\n"
        "free posting is closed in this group.\n"
        "Monthly scheme is Rs. 399 only.\n"
        "You will get 2 approved posts per day.\n"
        "Saturday and Sunday, 5 approved posts.\n"
        "After payment, your posts will be approved\n"
        "as per this limit.\n"
        "Thank you."
    )
    (groups / "decline-message.txt").write_text(message + "\n", encoding="utf-8")
    (groups / "member-tracking.csv").write_text(
        "member_name,group_name,month,approved_weekday,"
        "approved_saturday,approved_sunday,repeat_post_declined,status\n",
        encoding="utf-8",
    )


def main():
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=5, minutes=30)))
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        print("SKIP: GEMINI_API_KEY is not configured.")
        write_fallback_drafts(now)
        print("DRAFT_STATUS: fallback descriptions and group artifacts generated")
        return 0

    stamp = now.strftime("%Y-%m-%d-%H%M")
    selected = os.environ.get("PART") or "all"
    status = {}
    try:
        for page_key, (brand, directory) in PAGE_MAP.items():
            if selected != "all" and selected != page_key:
                continue
            out = Path(directory)
            out.mkdir(parents=True, exist_ok=True)
            prompt = prompts_for_run(now)[page_key]
            try:
                model, text = generate_text(key, prompt)
            except RuntimeError as error:
                status[page_key] = {
                    "text_model": "none",
                    "description": "not-generated",
                    "poster": "not-generated",
                    "voice": "not-generated",
                    "reason": str(error),
                }
                continue
            heading = extract_heading(text, brand)
            description = out / f"{page_key}-{stamp}-description.md"
            description.write_text(text.rstrip() + "\n", encoding="utf-8")
            poster_status = "not-generated"
            poster = None
            if page_key not in ("linkedin", "comments"):
                poster = out / f"{page_key}-{stamp}-poster.png"
                image_model = generate_poster(key, heading, text, poster)
                poster_status = "generated" if image_model else "not-generated"
            voice_status = "not-generated"
            if page_key == "sachhi-kahaniyan":
                voice = out / f"{page_key}-{stamp}-voice-video.mp4"
                generated_voice = generate_voice_video(text, poster, voice, stamp)
                voice_status = "generated" if generated_voice else "not-generated"
            status[page_key] = {
                "text_model": model,
                "description": str(description),
                "poster": poster_status,
                "voice": voice_status,
            }
        print(json.dumps({"status": "drafts-ready", "pages": status}, sort_keys=True))
        return 0
    except RuntimeError as error:
        print(f"DRAFT_STATUS: {error}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

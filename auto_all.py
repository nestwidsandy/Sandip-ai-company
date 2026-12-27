#!/usr/bin/env python3
"""Generate one story batch and publish it to configured social platforms."""

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
API_ROOT = "https://generativelanguage.googleapis.com/v1beta"
PLATFORMS = {
    "Facebook": ("SACHHI_FB_PAGE_ID", "SACHHI_FB_PAGE_TOKEN"),
    "Instagram": ("INSTAGRAM_BUSINESS_ACCOUNT_ID", "INSTAGRAM_ACCESS_TOKEN"),
    "YouTube": ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"),
    "LinkedIn": ("LINKEDIN_ACCESS_TOKEN", "LINKEDIN_ORGANIZATION_ID"),
    "Google": ("GOOGLE_ACCESS_TOKEN", "GOOGLE_LOCATION_ID"),
}
FIELDS = (
    "story_part_1",
    "story_part_2",
    "moral",
    "hashtags",
    "instagram_caption",
    "youtube_title",
    "youtube_description",
    "youtube_tags",
    "linkedin_post",
    "google_post",
    "poster_heading",
)
TEXT_FIELDS = tuple(field for field in FIELDS if field not in ("hashtags", "youtube_tags"))


class PlatformError(Exception):
    """A safe-to-log publishing failure."""


def _request(url, data=None, headers=None, method=None, timeout=60):
    request = urllib.request.Request(
        url,
        data=data,
        headers=headers or {},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            return response.status, response.headers, body
    except urllib.error.HTTPError as error:
        raise PlatformError(f"HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise PlatformError("connection failed") from None


def _json_response(body, platform):
    try:
        result = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PlatformError(f"{platform} returned invalid JSON") from None
    if not isinstance(result, dict):
        raise PlatformError(f"{platform} returned an invalid response")
    if result.get("error"):
        error = result["error"]
        code = error.get("code", "unknown") if isinstance(error, dict) else "unknown"
        raise PlatformError(f"{platform} rejected the request (code {code})")
    return result


def _gemini_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured in GitHub Secrets")
    return key


def _choose_model(key):
    headers = {"x-goog-api-key": key}
    _, _, body = _request(f"{API_ROOT}/models", headers=headers)
    models = _json_response(body, "Gemini").get("models", [])
    usable = [
        model.get("name", "")
        for model in models
        if "generateContent" in model.get("supportedGenerationMethods", [])
        and "flash" in model.get("name", "").lower()
        and not any(word in model.get("name", "").lower() for word in ("image", "audio", "tts"))
    ]
    def model_priority(name):
        version = re.search(r"gemini-(\d+(?:\.\d+)*)", name.lower())
        parts = tuple(int(part) for part in version.group(1).split(".")) if version else ()
        return ("latest" not in name.lower(), tuple(-part for part in parts), name)

    usable.sort(key=model_priority)
    if not usable:
        raise RuntimeError("No available Gemini Flash text model was found")
    return usable


def _prompt(topic):
    return f"""Create the complete social-media package for this topic: {topic or "a deeply emotional Hindi family story with a surprising but hopeful twist"}.
Return exactly one valid JSON object, with no markdown or text outside it, using these keys:
{{
  "story_part_1": "A long, emotionally compelling Hindi story part 1, ending at a natural suspenseful pause",
  "story_part_2": "A long Hindi continuation that resolves the story",
  "moral": "A concise Hindi moral",
  "hashtags": ["exactly 30 distinct hashtag strings, each starting with #"],
  "instagram_caption": "An engaging Hindi Instagram caption with a question and a call to follow; do not include the 30 hashtags here",
  "youtube_title": "A compelling Hindi YouTube title",
  "youtube_description": "A Hindi YouTube description with a call to action",
  "youtube_tags": ["relevant YouTube tag strings"],
  "linkedin_post": "A thoughtful, professional Hindi LinkedIn post adapted from the story",
  "google_post": "A concise Hindi Google Business Profile post adapted from the story",
  "poster_heading": "A short, attention-grabbing English poster heading"
}}
The story must be original, long, emotional, written in Hindi and in third person. Do not invent real people, health claims, news or business facts. Keep each field plain text."""


def _generate_content(topic):
    key = _gemini_key()
    payload = {
        "contents": [{"parts": [{"text": _prompt(topic)}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.9,
            "maxOutputTokens": 8192,
        },
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    body = None
    for model in _choose_model(key)[:3]:
        for attempt in range(3):
            try:
                _, _, body = _request(
                    f"{API_ROOT}/{model}:generateContent",
                    data=data,
                    headers={"Content-Type": "application/json", "x-goog-api-key": key},
                    method="POST",
                    timeout=180,
                )
                break
            except PlatformError as error:
                if str(error) == "HTTP 503" and attempt < 2:
                    time.sleep(5)
                    continue
                if str(error) not in ("HTTP 404", "HTTP 503", "connection failed"):
                    raise
                break
        if body is not None:
            break
    if body is None:
        raise RuntimeError("No discovered Gemini Flash model accepted content generation")
    response = _json_response(body, "Gemini")
    try:
        text = response["candidates"][0]["content"]["parts"][0]["text"]
        result = json.loads(text)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise RuntimeError("Gemini did not return the required JSON content") from None
    if not isinstance(result, dict) or any(not result.get(field) for field in FIELDS):
        raise RuntimeError("Gemini response is missing one or more required fields")
    if any(not isinstance(result[field], str) or not result[field].strip() for field in TEXT_FIELDS):
        raise RuntimeError("Gemini response contains an invalid text field")
    if not isinstance(result["hashtags"], list) or len(result["hashtags"]) != 30:
        raise RuntimeError("Gemini response must contain exactly 30 hashtags")
    if not all(isinstance(tag, str) and tag.startswith("#") for tag in result["hashtags"]):
        raise RuntimeError("Gemini returned an invalid hashtag list")
    if len(set(result["hashtags"])) != 30:
        raise RuntimeError("Gemini returned duplicate hashtags")
    if not isinstance(result["youtube_tags"], list) or not all(
        isinstance(tag, str) and tag.strip() for tag in result["youtube_tags"]
    ):
        raise RuntimeError("Gemini returned invalid YouTube tags")
    return result


def _font(size, bold=False):
    candidates = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _wrap_heading(draw, heading, font, max_width):
    words = heading.split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or ["A Story of Love and Hope"]


def _create_poster(heading, path):
    image = Image.new("RGB", (1080, 1350), "white")
    draw = ImageDraw.Draw(image)
    brand = _font(42, bold=True)
    subtitle = _font(34)
    footer = _font(28)
    draw.text((540, 95), "Sachhi Kahaniyan Official", fill="#111111", font=brand, anchor="mm")
    draw.text((540, 160), "Story with Priyanka", fill="#333333", font=subtitle, anchor="mm")

    size = 76
    heading_font = _font(size, bold=True)
    lines = _wrap_heading(draw, heading.strip(), heading_font, 900)
    while any(draw.textbbox((0, 0), line, font=heading_font)[2] > 900 for line in lines) and size > 38:
        size -= 2
        heading_font = _font(size, bold=True)
        lines = _wrap_heading(draw, heading.strip(), heading_font, 900)
    line_height = size + 22
    start_y = 675 - ((len(lines) - 1) * line_height // 2)
    for index, line in enumerate(lines):
        draw.text(
            (540, start_y + index * line_height),
            line,
            fill="#111111",
            font=heading_font,
            anchor="mm",
        )
    draw.text(
        (540, 1260),
        "sachhikahaniyanofficial",
        fill="#222222",
        font=footer,
        anchor="mm",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")


def _create_youtube_video(poster_path, video_path):
    ffmpeg = os.environ.get("FFMPEG", "ffmpeg")
    command = [
        ffmpeg, "-y", "-loop", "1", "-framerate", "30", "-i", str(poster_path),
        "-t", "15", "-vf",
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:white,format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", "-movflags", "+faststart",
        "-an", str(video_path),
    ]
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg is required to create the YouTube video") from None
    except subprocess.CalledProcessError:
        raise RuntimeError("Could not create the YouTube video") from None


def generate(run_dir, topic):
    content = _generate_content(topic)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "content.json").write_text(
        json.dumps(content, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (run_dir / "story.txt").write_text(
        f"Part 1\n\n{content['story_part_1']}\n\n"
        f"Part 2\n\n{content['story_part_2']}\n\n"
        f"Moral\n\n{content['moral']}\n\n"
        f"{' '.join(content['hashtags'])}\n",
        encoding="utf-8",
    )
    for field in FIELDS:
        value = content[field]
        if isinstance(value, list):
            value = "\n".join(value)
        (run_dir / f"{field}.txt").write_text(str(value).strip() + "\n", encoding="utf-8")
    poster = run_dir / "poster.png"
    _create_poster(content["poster_heading"], poster)
    _create_youtube_video(poster, run_dir / "youtube-video.mp4")
    print(f"Generated content and assets: {run_dir.relative_to(ROOT)}")
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as output_file:
            output_file.write(f"output_dir={run_dir.relative_to(ROOT).as_posix()}\n")


def _post_url(run_dir):
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    ref = os.environ.get("GITHUB_REF_NAME", "").strip()
    if not repo or not ref:
        return ""
    relative = run_dir.relative_to(ROOT).as_posix() + "/poster.png"
    return f"https://raw.githubusercontent.com/{repo}/{urllib.parse.quote(ref, safe='/')}/{relative}"


def _multipart(fields, file_field, file_path, content_type):
    boundary = "----AutoAll" + uuid.uuid4().hex
    chunks = []
    for name, value in fields.items():
        chunks.extend([
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n".encode(),
            str(value).encode("utf-8"),
            b"\r\n",
        ])
    chunks.extend([
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; "
        f"filename=\"{file_path.name}\"\r\nContent-Type: {content_type}\r\n\r\n".encode(),
        file_path.read_bytes(),
        f"\r\n--{boundary}--\r\n".encode(),
    ])
    return boundary, b"".join(chunks)


def _publish_facebook(content, poster):
    page_id_name, token_name = PLATFORMS["Facebook"]
    missing = [name for name in (page_id_name, token_name) if not os.environ.get(name, "").strip()]
    if missing:
        return "SKIPPED missing " + ", ".join(missing)
    boundary, body = _multipart(
        {"access_token": os.environ[token_name].strip(), "caption": content["instagram_caption"]},
        "source",
        poster,
        "image/png",
    )
    _, _, response = _request(
        f"https://graph.facebook.com/v23.0/{os.environ[page_id_name].strip()}/photos",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    result = _json_response(response, "Facebook")
    post_id = result.get("post_id") or result.get("id")
    if not post_id:
        raise PlatformError("Facebook response did not include a post ID")
    return f"DONE post {post_id}"


def _publish_instagram(content, image_url):
    account_name, token_name = PLATFORMS["Instagram"]
    missing = [name for name in (account_name, token_name) if not os.environ.get(name, "").strip()]
    if missing:
        return "SKIPPED missing " + ", ".join(missing)
    if not image_url:
        return "SKIPPED no public poster URL is available"
    account = os.environ[account_name].strip()
    token = os.environ[token_name].strip()
    form = urllib.parse.urlencode({
        "image_url": image_url,
        "caption": content["instagram_caption"] + "\n\n" + " ".join(content["hashtags"]),
        "access_token": token,
    }).encode()
    _, _, response = _request(
        f"https://graph.facebook.com/v23.0/{account}/media",
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    creation_id = _json_response(response, "Instagram").get("id")
    if not creation_id:
        raise PlatformError("Instagram response did not include a media ID")
    for _ in range(12):
        status_url = (
            f"https://graph.facebook.com/v23.0/{creation_id}?"
            + urllib.parse.urlencode({"fields": "status_code", "access_token": token})
        )
        _, _, response = _request(status_url)
        status = _json_response(response, "Instagram").get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise PlatformError("Instagram could not process the poster")
        time.sleep(5)
    else:
        raise PlatformError("Instagram poster processing timed out")
    publish_form = urllib.parse.urlencode({"creation_id": creation_id, "access_token": token}).encode()
    _, _, response = _request(
        f"https://graph.facebook.com/v23.0/{account}/media_publish",
        data=publish_form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    media_id = _json_response(response, "Instagram").get("id")
    if not media_id:
        raise PlatformError("Instagram response did not include a published media ID")
    return f"DONE post {media_id}"


def _youtube_access_token():
    client_id_name, client_secret_name, refresh_name = PLATFORMS["YouTube"]
    missing = [
        name for name in (client_id_name, client_secret_name, refresh_name)
        if not os.environ.get(name, "").strip()
    ]
    if missing:
        return None, "SKIPPED missing " + ", ".join(missing)
    form = urllib.parse.urlencode({
        "client_id": os.environ[client_id_name].strip(),
        "client_secret": os.environ[client_secret_name].strip(),
        "refresh_token": os.environ[refresh_name].strip(),
        "grant_type": "refresh_token",
    }).encode()
    _, _, response = _request(
        "https://oauth2.googleapis.com/token",
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    token = _json_response(response, "YouTube OAuth").get("access_token")
    if not token:
        raise PlatformError("YouTube OAuth response did not include an access token")
    return token, ""


def _publish_youtube(content, video_path):
    token, skipped = _youtube_access_token()
    if skipped:
        return skipped
    metadata = {
        "snippet": {
            "title": content["youtube_title"][:100],
            "description": content["youtube_description"],
            "tags": content["youtube_tags"],
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    _, response_headers, _ = _request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(metadata, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(video_path.stat().st_size),
        },
        method="POST",
    )
    upload_url = response_headers.get("Location")
    if not upload_url:
        raise PlatformError("YouTube did not return an upload URL")
    _, _, response = _request(
        upload_url,
        data=video_path.read_bytes(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"},
        method="PUT",
        timeout=300,
    )
    video_id = _json_response(response, "YouTube").get("id")
    if not video_id:
        raise PlatformError("YouTube response did not include a video ID")
    return f"DONE video {video_id}"


def _publish_linkedin(content):
    token_name, organization_name = PLATFORMS["LinkedIn"]
    missing = [name for name in (token_name, organization_name) if not os.environ.get(name, "").strip()]
    if missing:
        return "SKIPPED missing " + ", ".join(missing)
    organization = os.environ[organization_name].strip()
    if not organization.startswith("urn:li:organization:"):
        organization = "urn:li:organization:" + organization
    body = json.dumps({
        "author": organization,
        "commentary": content["linkedin_post"],
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }, ensure_ascii=False).encode("utf-8")
    _, response_headers, response = _request(
        "https://api.linkedin.com/rest/posts",
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ[token_name].strip(),
            "Content-Type": "application/json",
            "LinkedIn-Version": "202601",
            "X-Restli-Protocol-Version": "2.0.0",
        },
        method="POST",
    )
    result = _json_response(response, "LinkedIn") if response else {}
    post_id = result.get("id") or result.get("urn") or response_headers.get("x-restli-id")
    if not post_id:
        raise PlatformError("LinkedIn response did not include a post ID")
    return f"DONE post {post_id}"


def _publish_google(content, image_url):
    token_name, location_name = PLATFORMS["Google"]
    missing = [name for name in (token_name, location_name) if not os.environ.get(name, "").strip()]
    if missing:
        return "SKIPPED missing " + ", ".join(missing)
    if not image_url:
        return "SKIPPED no public poster URL is available"
    location = os.environ[location_name].strip().strip("/")
    if location.startswith("https://"):
        location = location.split("/v4/", 1)[-1]
    if location.startswith("locations/"):
        return "SKIPPED GOOGLE_LOCATION_ID must include accounts/{id}/locations/{id}"
    if not location.startswith("accounts/") or "/locations/" not in location:
        return "SKIPPED GOOGLE_LOCATION_ID must include accounts/{id}/locations/{id}"
    body = json.dumps({
        "languageCode": "hi",
        "summary": content["google_post"][:1500],
        "topicType": "STANDARD",
        "media": [{"mediaFormat": "PHOTO", "sourceUrl": image_url}],
    }, ensure_ascii=False).encode("utf-8")
    _, _, response = _request(
        f"https://mybusiness.googleapis.com/v4/{location}/localPosts",
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ[token_name].strip(),
            "Content-Type": "application/json",
        },
        method="POST",
    )
    result = _json_response(response, "Google Business Profile")
    post_id = result.get("name")
    if not post_id:
        raise PlatformError("Google Business Profile response did not include a post ID")
    return f"DONE post {post_id}"


def publish(run_dir):
    try:
        content = json.loads((run_dir / "content.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError(f"Generated content is missing or invalid: {run_dir}") from None
    poster = run_dir / "poster.png"
    video = run_dir / "youtube-video.mp4"
    if not poster.is_file() or not video.is_file():
        raise RuntimeError("Generated poster or YouTube video is missing")
    image_url = _post_url(run_dir)
    actions = (
        ("Facebook", lambda: _publish_facebook(content, poster)),
        ("Instagram", lambda: _publish_instagram(content, image_url)),
        ("YouTube", lambda: _publish_youtube(content, video)),
        ("LinkedIn", lambda: _publish_linkedin(content)),
        ("Google", lambda: _publish_google(content, image_url)),
    )
    statuses = {}
    failures = 0
    for name, action in actions:
        try:
            status = action()
        except PlatformError as error:
            status = f"FAILED {error}"
            failures += 1
        except (OSError, ValueError, KeyError) as error:
            status = f"FAILED {type(error).__name__}"
            failures += 1
        statuses[name] = status
        print(f"{name}: {status}")
    (run_dir / "publish_status.json").write_text(
        json.dumps(statuses, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (run_dir / "publish_status.txt").write_text(
        "\n".join(f"{name}: {status}" for name, status in statuses.items()) + "\n",
        encoding="utf-8",
    )
    return 1 if failures else 0


def _run_dir_for_new_generation():
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_id = re.sub(r"[^A-Za-z0-9-]", "-", os.environ.get("GITHUB_RUN_ID", "local"))
    return OUTPUT / f"daily-{stamp}-{run_id}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate", help="Generate content and assets")
    generate_parser.add_argument("--topic", default=os.environ.get("TOPIC", ""))
    publish_parser = subparsers.add_parser("publish", help="Publish generated content")
    publish_parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "generate":
        generate(_run_dir_for_new_generation(), args.topic)
        return 0
    run_dir = args.run_dir if args.run_dir.is_absolute() else ROOT / args.run_dir
    return publish(run_dir)


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


OUT = Path("output/groups")
BACKGROUND = OUT / ".rs399-pollinations-background"
POSTER = OUT / "posters/rs399-test-poster.jpg"
PROMPT = (
    "Photorealistic luxury Indian community business district at golden hour, "
    "beautiful modern cream stone architecture with tasteful brass details, "
    "premium editorial real-estate photography, natural warm light, realistic "
    "camera photograph, portrait 4:5 composition, softly blurred darker open "
    "negative space through center for legible overlaid text, no signs, no letters, "
    "no writing, no logos, no illustration, no cartoon"
)


def fetch_background():
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(PROMPT, safe="")
        + "?width=1080&height=1350&model=flux&nologo=true"
    )
    request = urllib.request.Request(
        url,
        headers={"Accept": "image/*", "User-Agent": "Sandip-AI-Company-poster-test"},
    )
    try:
        with urllib.request.urlopen(request, timeout=150) as response:
            content_type = response.headers.get("Content-Type", "")
            data = response.read()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Pollinations returned HTTP {error.code}.") from None
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Pollinations request failed: {type(error.reason).__name__}."
        ) from None
    except TimeoutError:
        raise RuntimeError("Pollinations image generation timed out.") from None
    if not content_type.startswith("image/"):
        raise RuntimeError("Pollinations response was not an image.")
    if len(data) < 20_000:
        raise RuntimeError("Pollinations image response was unexpectedly small.")
    BACKGROUND.parent.mkdir(parents=True, exist_ok=True)
    BACKGROUND.write_bytes(data)


def compose_poster():
    text_dir = OUT / ".rs399-text"
    text_dir.mkdir(parents=True, exist_ok=True)
    lines = {
        "headline.txt": "MONTHLY POSTING SCHEME",
        "price.txt": "Rs. 399 Only",
        "daily.txt": "2 Posts Per Day",
        "weekend.txt": "Saturday-Sunday 5 Posts",
        "phone.txt": "Phone: 9870009060, 6357115355",
        "facebook.txt": "Facebook: nestwidsandy",
        "instagram.txt": "Instagram: @nestwidsandy",
        "youtube.txt": "YouTube: @nestwidsandy",
    }
    files = {}
    for filename, text in lines.items():
        files[filename] = text_dir / filename
        files[filename].write_text(text, encoding="utf-8")

    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    sans = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    vf = (
        "scale=1080:1350:force_original_aspect_ratio=increase,"
        "crop=1080:1350,"
        "drawbox=x=0:y=0:w=1080:h=1350:color=0x07121B@0.40:t=fill,"
        "drawbox=x=30:y=30:w=1020:h=1290:color=0xD6B45C:t=5,"
        "drawbox=x=48:y=48:w=984:h=1254:color=0xF5D98B@0.85:t=2,"
        f"drawtext=fontfile={serif}:textfile={files['headline.txt']}:"
        "fontcolor=0xFFF9E9:fontsize=49:borderw=2:bordercolor=0x1C1A16@0.8:"
        "shadowcolor=black@0.8:shadowx=2:shadowy=3:x=(w-text_w)/2:y=310,"
        f"drawtext=fontfile={serif}:textfile={files['price.txt']}:"
        "fontcolor=0xF5D98B:fontsize=82:borderw=2:bordercolor=0x1C1A16@0.8:"
        "shadowcolor=black@0.8:shadowx=2:shadowy=3:x=(w-text_w)/2:y=405,"
        "drawbox=x=260:y=530:w=560:h=3:color=0xF5D98B:t=fill,"
        f"drawtext=fontfile={sans}:textfile={files['daily.txt']}:"
        "fontcolor=white:fontsize=43:shadowcolor=black@0.9:shadowx=2:"
        "shadowy=3:x=(w-text_w)/2:y=585,"
        f"drawtext=fontfile={sans}:textfile={files['weekend.txt']}:"
        "fontcolor=white:fontsize=37:shadowcolor=black@0.9:shadowx=2:"
        "shadowy=3:x=(w-text_w)/2:y=655,"
        "drawbox=x=205:y=745:w=670:h=2:color=0xF5D98B@0.85:t=fill,"
        f"drawtext=fontfile={sans}:textfile={files['phone.txt']}:"
        "fontcolor=white:fontsize=24:shadowcolor=black@0.9:shadowx=1:"
        "shadowy=2:x=(w-text_w)/2:y=800,"
        f"drawtext=fontfile={sans}:textfile={files['facebook.txt']}:"
        "fontcolor=white:fontsize=23:shadowcolor=black@0.9:shadowx=1:"
        "shadowy=2:x=(w-text_w)/2:y=850,"
        f"drawtext=fontfile={sans}:textfile={files['instagram.txt']}:"
        "fontcolor=white:fontsize=23:shadowcolor=black@0.9:shadowx=1:"
        "shadowy=2:x=(w-text_w)/2:y=900,"
        f"drawtext=fontfile={sans}:textfile={files['youtube.txt']}:"
        "fontcolor=white:fontsize=23:shadowcolor=black@0.9:shadowx=1:"
        "shadowy=2:x=(w-text_w)/2:y=950"
    )
    POSTER.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(BACKGROUND),
                "-frames:v", "1", "-vf", vf, "-q:v", "2", str(POSTER),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError:
        raise RuntimeError("FFmpeg is missing from the workflow runner.") from None
    except subprocess.CalledProcessError:
        raise RuntimeError("FFmpeg could not compose the poster.") from None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        fetch_background()
        compose_poster()
        print(f"Poster created: {POSTER}")
        return 0
    except RuntimeError as error:
        print(f"Poster generation failed: {error}")
        return 1
    finally:
        BACKGROUND.unlink(missing_ok=True)
        text_dir = OUT / ".rs399-text"
        if text_dir.exists():
            for path in text_dir.iterdir():
                path.unlink(missing_ok=True)
            text_dir.rmdir()


if __name__ == "__main__":
    raise SystemExit(main())

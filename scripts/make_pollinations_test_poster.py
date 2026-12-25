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
    "Wide group portrait, premium commercial lifestyle DSLR photograph, portrait 4:5. "
    "Exactly four happy Indian family members standing close together in one row on "
    "the RIGHT side: one father, one mother, one school-age boy and one school-age "
    "girl. Show all FOUR complete faces and upper bodies, do not crop anyone. Both "
    "parents are holding one large shiny silver house key together in front of their "
    "chests; the key and keyring are prominently visible in the foreground. Bright "
    "daylight, joyful expressions, elegant modern Mumbai residential high-rise clearly "
    "behind them. Leave the LEFT half empty and light cream colored for text. Premium "
    "real-estate campaign photograph, clear natural colors, no text, no letters, no "
    "signs, no logos, no watermark, no cartoon, no illustration."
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
        "headline-one.txt": "Monthly Posting",
        "headline-two.txt": "Scheme",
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
    sans = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    vf = (
        "scale=1080:1350:force_original_aspect_ratio=increase,"
        "crop=1080:1350,"
        "crop=1080:1080:0:0,"
        "pad=1080:1350:0:0:color=0xFFF9EA,"
        "drawbox=x=0:y=0:w=590:h=1080:color=0xFFF9EA:t=fill,"
        f"drawtext=fontfile={serif}:textfile={files['headline-one.txt']}:"
        "fontcolor=0x8F1821:fontsize=48:shadowcolor=0xD1A947:shadowx=3:"
        "shadowy=4:x=42:y=150,"
        f"drawtext=fontfile={serif}:textfile={files['headline-two.txt']}:"
        "fontcolor=0x8F1821:fontsize=58:shadowcolor=0xD1A947:shadowx=3:"
        "shadowy=4:x=42:y=218,"
        "drawbox=x=40:y=370:w=510:h=126:color=0xB41424:t=fill,"
        "drawbox=x=40:y=370:w=510:h=126:color=0xD6B45C:t=4,"
        f"drawtext=fontfile={serif}:textfile={files['price.txt']}:"
        "fontcolor=white:fontsize=53:shadowcolor=black@0.45:shadowx=2:"
        "shadowy=3:x=(510-text_w)/2+40:y=407,"
        "drawbox=x=40:y=550:w=510:h=112:color=0xFFFDF6:t=fill,"
        "drawbox=x=40:y=550:w=510:h=112:color=0xD6B45C:t=3,"
        f"drawtext=fontfile={sans}:textfile={files['daily.txt']}:"
        "fontcolor=0x7F1720:fontsize=34:x=(510-text_w)/2+40:y=589,"
        "drawbox=x=40:y=690:w=510:h=130:color=0xFFFDF6:t=fill,"
        "drawbox=x=40:y=690:w=510:h=130:color=0xD6B45C:t=3,"
        f"drawtext=fontfile={sans}:textfile={files['weekend.txt']}:"
        "fontcolor=0x7F1720:fontsize=27:x=(510-text_w)/2+40:y=742,"
        "drawbox=x=0:y=1080:w=1080:h=270:color=0xA70F1D:t=fill,"
        "drawbox=x=0:y=1077:w=1080:h=6:color=0xD6B45C:t=fill,"
        f"drawtext=fontfile={sans}:textfile={files['phone.txt']}:"
        "fontcolor=white:fontsize=30:x=(w-text_w)/2:y=1101,"
        f"drawtext=fontfile={sans}:textfile={files['facebook.txt']}:"
        "fontcolor=white:fontsize=29:x=(w-text_w)/2:y=1153,"
        f"drawtext=fontfile={sans}:textfile={files['instagram.txt']}:"
        "fontcolor=white:fontsize=29:x=(w-text_w)/2:y=1205,"
        f"drawtext=fontfile={sans}:textfile={files['youtube.txt']}:"
        "fontcolor=white:fontsize=29:x=(w-text_w)/2:y=1257,"
        "drawbox=x=24:y=24:w=1032:h=1302:color=0xD6B45C:t=5"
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

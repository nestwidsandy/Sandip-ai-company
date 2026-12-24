#!/usr/bin/env python3
from pathlib import Path
import subprocess


STREAMS = {
    "sachhi-kahaniyan": ("sachhi-kahaniyan", "output/sachhi-kahaniyan"),
    "story-with-priyanka": ("story-with-priyanka", "output/story-with-priyanka"),
    "supreme-properties": ("supreme-properties", "output/real-estate/supreme-properties"),
}


def latest(directory, suffix):
    files = sorted(
        Path(directory).glob(suffix),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def main():
    for page, directory in STREAMS.items():
        poster = latest(directory[1], "*-poster.png")
        caption = latest(directory[1], "*-description.md")
        if not poster or not caption:
            print(f"SKIP: {page} has no generated poster and description")
            continue
        subprocess.run(
            [
                "python3",
                "scripts/facebook_publish.py",
                "--page",
                directory[0],
                "--image",
                str(poster),
                "--caption-file",
                str(caption),
                "--require-premium-approval",
            ],
            check=False,
        )


if __name__ == "__main__":
    main()

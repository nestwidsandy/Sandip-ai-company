#!/usr/bin/env python3
import argparse
import json
import os
import sys
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PAGE_SECRETS = {
    "sachhi-kahaniyan": ("SACHHI_FB_PAGE_ID", "SACHHI_FB_PAGE_TOKEN"),
    "story-with-priyanka": ("PRIYANKA_FB_PAGE_ID", "PRIYANKA_FB_PAGE_TOKEN"),
    "supreme-properties": ("SUPREME_FB_PAGE_ID", "SUPREME_FB_PAGE_TOKEN"),
}
GRAPH_API_VERSION = "v23.0"


def _multipart(fields, image_path):
    boundary = "----CopilotFacebook" + uuid.uuid4().hex
    chunks = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                value.encode(),
                b"\r\n",
            ]
        )
    chunks.extend(
        [
            f"--{boundary}\r\n".encode(),
            (
                'Content-Disposition: form-data; name="source"; '
                f'filename="{image_path.name}"\r\n'
            ).encode(),
            b"Content-Type: image/png\r\n\r\n",
            image_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    return boundary, b"".join(chunks)


def publish(page, image, caption_file, once_marker=None, require_premium_approval=False):
    marker = Path(once_marker) if once_marker else None
    if marker and marker.is_file():
        print(f"SKIP: already published (proof: {marker})")
        return "already-published"

    page_id_name, token_name = PAGE_SECRETS[page]
    missing = [name for name in (page_id_name, token_name) if not os.environ.get(name)]
    if missing:
        print("SKIP: missing secret(s): " + ", ".join(missing))
        return "missing-secrets"

    if require_premium_approval and os.environ.get("PREMIUM_POSTERS_APPROVED") != "true":
        print("SKIP: premium poster approval is not enabled; nothing was published")
        return "poster-not-approved"

    image_path = Path(image)
    caption_path = Path(caption_file)
    if not image_path.is_file():
        raise RuntimeError(f"Image file not found: {image_path}")
    if not caption_path.is_file():
        raise RuntimeError(f"Caption file not found: {caption_path}")

    page_id = os.environ[page_id_name]
    token = os.environ[token_name]
    caption = caption_path.read_text(encoding="utf-8")
    boundary, body = _multipart(
        {"access_token": token, "caption": caption},
        image_path,
    )
    request = Request(
        f"https://graph.facebook.com/{GRAPH_API_VERSION}/{page_id}/photos",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(f"Facebook Graph API request failed (HTTP {error.code}).") from None
    except URLError:
        raise RuntimeError("Could not reach the Facebook Graph API.") from None

    if result.get("error"):
        error_code = result["error"].get("code", "unknown")
        raise RuntimeError(f"Facebook Graph API rejected the photo post (code {error_code}).")

    post_id = result.get("post_id") or result.get("id")
    if not post_id:
        raise RuntimeError("Facebook Graph API response did not include a post ID.")

    if marker:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(f"{post_id}\n", encoding="utf-8")
    print(f"PUBLISHED: {post_id}")
    return post_id


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publish a PNG photo to its Facebook Page.")
    parser.add_argument("--page", required=True, choices=PAGE_SECRETS)
    parser.add_argument("--image", required=True)
    parser.add_argument("--caption-file", required=True)
    parser.add_argument("--once-marker")
    parser.add_argument("--require-premium-approval", action="store_true")
    args = parser.parse_args(argv)
    try:
        publish(
            args.page,
            args.image,
            args.caption_file,
            args.once_marker,
            args.require_premium_approval,
        )
    except RuntimeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

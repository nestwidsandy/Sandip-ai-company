#!/usr/bin/env python3
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


MODEL_LIST_URL = "https://generativelanguage.googleapis.com/v1beta/models"
OUTPUT = Path("output/groups/rs399-scheme-poster.png")
REPORT = Path("output/groups/poster-generation-status.json")
PROMPT = (
    "Create one premium, realistic English-only promotional poster, portrait format. "
    "Cream background, thin elegant gold border, refined professional typography, "
    "premium realistic photographic lighting and tasteful realistic business scene. "
    "Large clear exact heading: 'Monthly Posting Scheme'. Exact second line: "
    "'Rs. 399 Only'. Include exact lines '2 Posts Per Day' and "
    "'Saturday-Sunday 5 Posts'. Do not include area names, extra wording, logos, "
    "unintelligible glyphs, cartoon art, illustrations, or text-card styling. "
    "Use this exact footer: 'Phone: 9870009060, 6357115355', "
    "'Facebook: nestwidsandy', 'Instagram: @nestwidsandy', "
    "'YouTube: @nestwidsandy'."
)


def request_json(url, key, payload=None, timeout=30):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-goog-api-key": key,
        },
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def save_report(report):
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def main():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_IMAGE_MODEL", "").strip()
    free_confirmed = os.environ.get("GEMINI_IMAGE_FREE_CONFIRMED", "").lower() == "true"
    if not key:
        save_report({"status": "poster_pending", "reason": "GEMINI_API_KEY is missing."})
        return 0

    try:
        models = request_json(MODEL_LIST_URL, key).get("models", [])
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError) as error:
        save_report({
            "status": "poster_pending",
            "reason": "Gemini model-list request failed.",
            "error_type": type(error).__name__,
        })
        return 0

    available = {
        item.get("name"): item
        for item in models
        if "generateContent" in item.get("supportedGenerationMethods", [])
    }
    image_candidates = sorted(
        name for name in available
        if "image" in name.lower() or "imagen" in name.lower()
    )
    if model not in available or model not in image_candidates:
        save_report({
            "status": "poster_pending",
            "reason": "Configured Gemini image model is not listed as image-capable.",
            "configured_model": model or "GEMINI_IMAGE_MODEL is missing",
            "available_image_models": image_candidates,
        })
        return 0

    if not free_confirmed:
        save_report({
            "status": "poster_pending",
            "reason": "Free-tier eligibility is not confirmed; no image-generation request was made.",
            "configured_model": model,
            "available_image_models": image_candidates,
        })
        return 0

    model_path = urllib.parse.quote(model, safe="/")
    url = f"https://generativelanguage.googleapis.com/v1beta/{model_path}:generateContent"
    try:
        result = request_json(
            url,
            key,
            {
                "contents": [{"parts": [{"text": PROMPT}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            },
            timeout=90,
        )
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError) as error:
        save_report({
            "status": "poster_pending",
            "reason": "Gemini image-generation request failed.",
            "configured_model": model,
            "error_type": type(error).__name__,
        })
        return 0

    for candidate in result.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                OUTPUT.parent.mkdir(parents=True, exist_ok=True)
                OUTPUT.write_bytes(base64.b64decode(inline["data"]))
                save_report({
                    "status": "poster_generated_needs_visual_review",
                    "configured_model": model,
                    "poster": str(OUTPUT),
                })
                return 0

    save_report({
        "status": "poster_pending",
        "reason": "Gemini returned no image data.",
        "configured_model": model,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

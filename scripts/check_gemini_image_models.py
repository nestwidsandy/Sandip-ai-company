#!/usr/bin/env python3
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


LOG = Path("output/groups/gemini-image-model-check.json")
API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"


def main():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(
            json.dumps({"error": "GEMINI_API_KEY is missing from Actions secrets."}) + "\n",
            encoding="utf-8",
        )
        return 1

    url = f"{API_ROOT}?key={urllib.parse.quote(key, safe='')}"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            body = json.loads(error.read().decode("utf-8", errors="replace"))
            api_error = body.get("error", {})
            message = str(api_error.get("message", "Gemini rejected the model-list request"))
            message = message.replace(key, "[REDACTED]")
            message = re.sub(r"https?://\S+", "[URL REDACTED]", message)
            detail = {"http_status": error.code, "status": api_error.get("status"), "message": message}
        except (ValueError, UnicodeDecodeError):
            detail = {"http_status": error.code, "message": "Gemini returned an unreadable error."}
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(json.dumps(detail, indent=2) + "\n", encoding="utf-8")
        print(f"Gemini model listing failed (HTTP {error.code}); sanitized details saved to {LOG}.")
        return 1
    except (urllib.error.URLError, TimeoutError) as error:
        detail = {"error_type": type(error).__name__, "message": str(error).replace(key, "[REDACTED]")}
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(json.dumps(detail, indent=2) + "\n", encoding="utf-8")
        print(f"Gemini model listing failed ({type(error).__name__}); details saved to {LOG}.")
        return 1

    models = []
    for model in data.get("models", []):
        name = model.get("name", "")
        methods = model.get("supportedGenerationMethods", [])
        if "imagen" in name.lower() or (
            "generateContent" in methods
            and re.search(r"(^|[-_/])image([-_/.]|$)", name.lower())
        ):
            models.append(
                {
                    "name": name,
                    "supported_methods": methods,
                    "free_tier_eligibility": "not provided by model-list API",
                }
            )

    report = {
        "image_capable_models": models,
        "free_image_model_confirmed": False,
        "result": (
            "No free image model confirmed."
            if not models
            else "Image model candidates found, but free-tier eligibility is not exposed by this API; no generation request was made."
        ),
    }
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

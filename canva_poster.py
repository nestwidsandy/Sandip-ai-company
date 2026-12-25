#!/usr/bin/env python3
"""Report Canva template readiness without claiming setup or publishing."""

import json
import os
from pathlib import Path


STATUS_FILE = Path("output/groups/canva-poster-status.json")


def main():
    access_token = os.environ.get("CANVA_ACCESS_TOKEN", "").strip()
    template_id = os.environ.get("CANVA_BRAND_TEMPLATE_ID", "").strip()
    missing = [
        name
        for name, value in (
            ("CANVA_ACCESS_TOKEN", access_token),
            ("CANVA_BRAND_TEMPLATE_ID", template_id),
        )
        if not value
    ]

    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if missing:
        status = {
            "status": "pending",
            "reason": "Required Canva Actions secret(s) are missing.",
            "missing_secrets": missing,
            "poster_created": False,
            "live_posted": False,
        }
    else:
        status = {
            "status": "pending",
            "reason": (
                "Credentials are configured, but Canva template field mapping and "
                "export have not been verified. No poster was created."
            ),
            "missing_secrets": [],
            "poster_created": False,
            "live_posted": False,
        }

    STATUS_FILE.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

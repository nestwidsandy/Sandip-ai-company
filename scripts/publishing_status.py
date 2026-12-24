#!/usr/bin/env python3
import os


PLATFORM_SECRETS = {
    "Facebook": (
        "SACHHI_FB_PAGE_ID",
        "SACHHI_FB_PAGE_TOKEN",
        "PRIYANKA_FB_PAGE_ID",
        "PRIYANKA_FB_PAGE_TOKEN",
        "SUPREME_FB_PAGE_ID",
        "SUPREME_FB_PAGE_TOKEN",
    ),
    "Instagram": (
        "INSTAGRAM_BUSINESS_ACCOUNT_ID",
        "INSTAGRAM_ACCESS_TOKEN",
    ),
    "YouTube": (
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN",
    ),
    "LinkedIn": (
        "LINKEDIN_ACCESS_TOKEN",
        "LINKEDIN_ORGANIZATION_ID",
    ),
    "Google": (
        "GOOGLE_ACCESS_TOKEN",
        "GOOGLE_LOCATION_ID",
    ),
}


def main():
    for platform, names in PLATFORM_SECRETS.items():
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            print(f"{platform}: MISSING " + ", ".join(missing))
        else:
            print(f"{platform}: credentials present; live publishing is not claimed")


if __name__ == "__main__":
    main()

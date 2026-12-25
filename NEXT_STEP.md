# Next step

## Completed

- Saved `POSTER_RULES.md`, `GROUP_RULES.md`, and `SYSTEM_RULES.md`.
- Set the scheduled UTC cron to `30 0,3,6,9,12,15,18,21 * * *`.
- Replaced the old text-card renderer with runtime Gemini model discovery and an image-generation attempt. No premium image was produced in the test run; no new poster passed review.
- Generated distinct draft descriptions for the requested content streams and generated Hindi voice-video files for Sachhi Kahaniyan. Treat generated real-estate claims as unverified drafts.
- Added a group decline-message draft and blank member-tracking CSV. No group action was performed.
- Local Python test suite passed: 8 tests.
- Workflow run `51660773687` completed with conclusion `success` (green tick): https://github.com/nestwidsandy/Sandip-ai-company/actions/runs/51660773687
- Output inventory at handoff: 71 files under `output/`. Requested stream folder counts: Sachhi Kahaniyan 16, Story with Priyanka 12, nestwidsandy real estate 6, Google 6, Supreme Properties 6, LinkedIn 5, comments 5, groups 8.
- Latest stream draft files include `output/sachhi-kahaniyan/sachhi-kahaniyan-2026-12-25-1058-description.md`, `output/story-with-priyanka/story-with-priyanka-2026-12-25-1058-description.md`, `output/real-estate/nestwidsandy/nestwidsandy-real-estate-2026-12-25-1058-description.md`, `output/google/nestwidsandy/google-nestwidsandy-2026-12-25-1058-description.md`, `output/real-estate/supreme-properties/supreme-properties-2026-12-25-1058-description.md`, `output/linkedin/linkedin-2026-12-25-1058-description.md`, and `output/comments/comments-2026-12-25-1058-description.md`.
- Sachhi Kahaniyan voice-video artifacts: `output/sachhi-kahaniyan/sachhi-kahaniyan-2026-12-25-0152-voice-video.mp4` and `output/sachhi-kahaniyan/sachhi-kahaniyan-2026-12-25-0700-voice-video.mp4`.
- Group draft artifacts: `output/groups/decline-message.txt`, `output/groups/member-tracking.csv`, and generated group-scheme descriptions. No scheme poster image was generated.
- Private phone numbers were removed from public text files; no private numbers are intentionally stored in the repository.

## Pending

- Generate and visually review premium realistic English posters, including a Rs. 399 group poster. Image-generation reported `not-generated`; existing historical PNGs are not new approvals.
- Validate each real-estate claim and public source before any publication.
- Configure and implement supported publishing for every requested platform. Current run reported missing:
  - Facebook: `SACHHI_FB_PAGE_ID`, `SACHHI_FB_PAGE_TOKEN`, `PRIYANKA_FB_PAGE_ID`, `PRIYANKA_FB_PAGE_TOKEN`, `SUPREME_FB_PAGE_ID`, `SUPREME_FB_PAGE_TOKEN`
  - Instagram: `INSTAGRAM_BUSINESS_ACCOUNT_ID`, `INSTAGRAM_ACCESS_TOKEN`
  - YouTube: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`
  - LinkedIn: `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_ORGANIZATION_ID`
  - Google Business Profile: `GOOGLE_ACCESS_TOKEN`, `GOOGLE_LOCATION_ID`
- No live posts were made and no Facebook groups were accessed or moderated.
- Keep personal phone numbers and private member data out of this public repository.
- Workflow success means the draft batch completed; it does not mean generated posters passed quality review or content was published.

## Exact continuation

1. In GitHub, add platform credentials under **Repository → Settings → Secrets and variables → Actions → New repository secret**. Use only credentials the account owner authorizes; do not put them in chat or commit them.
2. Verify a free image model is available for the existing Gemini key. Generate and visually inspect every poster; do not publish drafts with missing or rejected posters.
3. Check all real-estate facts against the cited source and configure an authorized publishing integration for each platform.
4. Run `Sandip AI Company` manually with `part=all`; confirm output inventory, credential report, image quality, and any post IDs before calling anything live.

# Sandip-ai-company
Sandip ai company

## Facebook photo publishing

Add these as repository Actions secrets under **Settings → Secrets and variables → Actions**:

- `SACHHI_FB_PAGE_ID` and `SACHHI_FB_PAGE_TOKEN` for Sachhi Kahaniyan
- `PRIYANKA_FB_PAGE_ID` and `PRIYANKA_FB_PAGE_TOKEN` for Story with Priyanka
- `SUPREME_FB_PAGE_ID` and `SUPREME_FB_PAGE_TOKEN` for Supreme Properties

Use each Page's own Page ID and Page access token with permission to publish Page posts. The workflow schedule is `30 0,3,6,9,12,15,18,21 * * *` UTC. If a Page's ID or token secret is missing, its publishing step skips and names the missing secret in the Actions log; it does not print secret values.

Facebook publishing is deliberately gated by the repository Actions variable `PREMIUM_POSTERS_APPROVED=true`. Leave it unset until the poster-generation method has been tested and its results visually approved; the current simple text-card renderer does not meet the premium-realistic poster requirements. Until then, scheduled Facebook publication skips without failing.

The current workflow only has a Facebook Page photo publisher. Instagram, YouTube, LinkedIn, Google Business Profile, and Facebook Group moderation are not connected yet. Cross-platform delivery also cannot be guaranteed to become visible at exactly the same instant; external services can respond at different times.

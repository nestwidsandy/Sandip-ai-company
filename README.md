# Sandip-ai-company
Sandip ai company

## Facebook photo publishing

Add these as repository Actions secrets under **Settings → Secrets and variables → Actions**:

- `SACHHI_FB_PAGE_ID` and `SACHHI_FB_PAGE_TOKEN` for Sachhi Kahaniyan
- `PRIYANKA_FB_PAGE_ID` and `PRIYANKA_FB_PAGE_TOKEN` for Story with Priyanka
- `SUPREME_FB_PAGE_ID` and `SUPREME_FB_PAGE_TOKEN` for Supreme Properties

Use each Page's own Page ID and Page access token with permission to publish Page posts. The scheduled workflow runs every three hours and generates and publishes one photo post to each of those Pages. If a Page's ID or token secret is missing, its publishing step skips and names the missing secret in the Actions log; it does not print secret values.

To publish the saved Christmas poster immediately, run **Sandip AI Company** from the Actions tab and choose `facebook-christmas`. Until its one-time Facebook post ID is recorded in `output/christmas/facebook-post-id.txt`, the scheduled workflow also checks for and publishes that pending post.

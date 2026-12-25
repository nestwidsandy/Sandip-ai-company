# Sandip AI Company system rules

These are repository operating requirements, not credentials or permission to bypass platform rules.

## Permanent operating command

- The canonical repository is `nestwidsandy/Sandip-ai-company`.
- The workflow name is `Sandip AI Company`.
- The existing `GEMINI_API_KEY` Actions secret is the only required AI credential.
- Never ask for a password, OTP, access token, card, or paid-plan details in chat.
- Never print a secret or commit secret values.
- Use free-tier-eligible APIs only. Paid models and card-based upgrades are prohibited.
- Gemini model names must be discovered at runtime. Do not pin an obsolete model name.

## Safety and cost

- Never ask for a password, OTP, or access token in chat. Never print or commit secret values. Read credentials only from GitHub Actions secrets.
- Use the existing `GEMINI_API_KEY`; do not ask for a replacement. Discover available model names at runtime rather than pinning an obsolete model name.
- Do not assume a model/API is free. Do not use a paid plan, payment card, or paid model. If free eligibility cannot be verified, skip the call and report that it was not tested.
- Sanitize API errors so URLs, request bodies, tokens, and secret values never appear in logs.
- Never claim a post is live without a successful platform response and a post ID/link.

## Schedule

- Use exactly `30 0,3,6,9,12,15,18,21 * * *` UTC: eight scheduled runs daily, at the times requested by the repository owner.
- Do not add a separate 5:30 AM India-time post.
- Build each scheduled batch in one workflow run. Start supported platform submissions together after all content and assets are ready. Platform APIs cannot guarantee that posts become visible at precisely the same instant; report partial success and each confirmed post ID instead of claiming atomic delivery.
- Keep each page's topic, poster, description, and output path separate. Do not reuse the same copy across brands or pages.

## Page and output map

| Page/content stream | Daily target | Platforms requested | Output path |
| --- | ---: | --- | --- |
| Sachhi Kahaniyan Official | 8 | Facebook, Instagram, YouTube | `output/sachhi-kahaniyan` |
| Story with Priyanka | 8 | Facebook, Instagram, YouTube | `output/story-with-priyanka` |
| nestwidsandy real estate | 8 | Facebook, Instagram, YouTube, Google | `output/real-estate/nestwidsandy` |
| nestwidsandy Google version | 8 | Google | `output/google/nestwidsandy` |
| Supreme Properties | 8 | Facebook, Instagram, YouTube, LinkedIn, Google | `output/real-estate/supreme-properties` |
| Supreme Properties LinkedIn | 8 | LinkedIn | `output/linkedin` |
| Comment drafts | 8 | Drafts only; no automatic likes/comments | `output/comments` |

### Content requirements

- **Sachhi Kahaniyan Official:** Hindi emotional stories, third person (never first-person "main/maine"), hook in the first line, twist in the middle, long story in Part 1 and Part 2, ending question, moral, 30 hashtags, and "like aur follow jarur kare". Rotate maa-beti, baap-beti, pati-patni, saas-bahu, dhokha palatwaar, papa ka karz, and adhuri mohabbat.
- **Story with Priyanka:** Distinct poster and description; alternate four tantric-belief information posts and four household-remedy information posts daily. No vashikaran, black magic, or harmful tantric instructions. Household remedies must include a doctor-advice line and must not claim to cure serious disease.
- **Real estate:** Use a fresh, free, verifiable source and include its link. Focus on the listed Mumbai neighborhoods and topics. No fabricated prices, projects, or claims. Write professional English with a hook, comment question, and 15-20 hashtags.
- **Google versions:** Adapt the relevant nestwidsandy topic into a short Google post, with 3-5 hashtags and a call/message line.
- **Supreme Properties LinkedIn:** Professional English, distinct from other platform copy, with 5-8 hashtags.
- **Comment drafts:** Prepare useful drafts only. Never automatically like or comment.

## Integration status

- The page/path matrix above is the target specification, not a claim that every stream is already implemented. The current scheduled generator only iterates Sachhi Kahaniyan, Story with Priyanka, and Supreme Properties; the requested real-estate, Google, LinkedIn, and comment output paths are not wired into that schedule yet.
- The current workflow has a Facebook Page photo-post helper only. Instagram, YouTube, LinkedIn, Google Business Profile, and Facebook Group moderation are not implemented or configured yet.
- Facebook Page secret names currently defined in the workflow are `SACHHI_FB_PAGE_ID`/`SACHHI_FB_PAGE_TOKEN`, `PRIYANKA_FB_PAGE_ID`/`PRIYANKA_FB_PAGE_TOKEN`, and `SUPREME_FB_PAGE_ID`/`SUPREME_FB_PAGE_TOKEN`.
- The Facebook photo publisher skips missing secrets and reports their names without printing values. Premium poster approval is a separate repository Actions variable and must remain unset until poster quality is tested.
- Do not enable publication of a flat/simple poster. If a required platform, free model, credential, or quality gate is unavailable, save a draft and clearly report the limitation.
- Generated real-estate claims must be treated as unverified drafts until the linked source is reviewed; never publish an unsupported price, project, or contact detail.

Machine-readable pools for daily automations.

## Liked tweets (archive 2026-11-20)
- **397** liked tweet IDs from Twitter data archive `data/like.js`
- Load order: `liked_ids_part_00.json` … `liked_ids_part_07.json` (concatenate `ids` arrays)
- Manifest: `liked_ids_manifest.json`
- Local full export (this chat workspace): `/home/workdir/artifacts/liked_tweets.json` (includes fullText)

Daily experiment automation should prefer local `liked_tweets.json` if present, else fetch these parts from this repo.

# GameClipForge site

Public site for [gameclipforge.com](https://gameclipforge.com).

## Alpha-test results

The homepage section reads `data/alpha-test-view-gains.json`. Update that file to change the numbers. Do not invent values.

The Dec 22, 2026 baseline includes overall and per-platform view gains and views, plus subscriber or follower counts and gains. `sampleSize.testers` is 1. `sampleSize.clips` stays `null` until the clip count behind the period view totals is known. `clipsPosted` is 2, from the known published posts. `suggestedClipsKeptShare` stays `null` until that share is recorded. `clipsPublished` and `averageViewsPerVideo` stay `null` until those period values are known.

### Automatic refresh

`scripts/refresh_alpha_test_views.py` reads public clip pages listed in `data/alpha-test-sources.json` and writes latest public clip views into the data file. It needs no API keys.

`.github/workflows/refresh-alpha-test-views.yml` runs that script daily and on demand, then commits the data file when the public counts change.

### Still manual

Period analytics cannot be refreshed from public pages without a platform login or API key:

- view gains and views for a date range
- daily views
- subscriber or follower gains, losses, and net change
- clips published in a period
- average views per video for a period
- sample-size clip counts for the period totals
- share of suggested clips kept

If a public page blocks the refresh, the previous data stays in place.

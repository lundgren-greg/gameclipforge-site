# GameClipForge site

Public site for [gameclipforge.com](https://gameclipforge.com).

## Alpha-test results

The homepage section reads `data/alpha-test-view-gains.json`. Update that file to change the numbers. Do not invent values.

The Dec 22, 2026 baseline records views per platform with each platform's own date range: YouTube 2,556 for Dec 18-21, 2026, and TikTok 572 for Dec 15-21, 2026. Those figures are period views, not view gains. View gain stays unknown until there is an earlier baseline to compare against.

Average views per video and clips posted use the recorded public-video counts: YouTube 17.04 across 201 public videos and Shorts, and TikTok 32.61 across 100 public videos. YouTube streams are not included.

`sampleSize.testers` is 1. `suggestedClipsKeptShare` stays `null` until that share is recorded.

### Manual refresh

`scripts/refresh_alpha_test_views.py` reads source URLs from the `ALPHA_TEST_SOURCES` environment variable. That value is not stored in this repository. If the variable is absent, the script skips and leaves the data file unchanged.

`.github/workflows/refresh-alpha-test-views.yml` can run that script on demand. It does not run on a schedule.

### Still manual

These values cannot be refreshed from public pages without a platform login or API key:

- views for a date range
- view gain, once an earlier baseline exists
- daily views
- subscriber or follower gains, losses, and net change
- clips posted
- average views per video
- share of suggested clips kept

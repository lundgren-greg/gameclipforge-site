# GameClipForge site

Public site for [gameclipforge.com](https://gameclipforge.com).

## Keep website features up to date

Whenever GameClipForge app features land on the app's main branch (`lundgren-greg/gameclipforge`), update the website features to match. List only features that are actually on that main branch. Do not advertise unmerged drafts. Keep the public wording abstract: describe what a player gets, not how GameClipForge works.

## Alpha-test results

The homepage `#alpha-test` section and the header **Alpha test** link are behind the `SHOW_ALPHA_TEST` feature flag in `flags.js`. The flag defaults to `false`, so visitors do not see the section or the nav link. The section HTML, CSS, `data/` files, and `alpha-test.js` stay in the repo.

To show the section on the public site, set `SHOW_ALPHA_TEST` to `true` in `flags.js`, then commit and deploy.

To preview the section without changing the default, open the homepage with `?alpha_test=1` (also accepts `true` or `yes`), for example `https://gameclipforge.com/?alpha_test=1`.

The homepage section reads `data/alpha-test-view-gains.json`. Update that file to change the numbers. Do not invent values.

The current results count only public posts made for GameClipForge and published Dec 18-22, 2026. They are lifetime public view counts of those posts, checked Dec 23, 2026. They are not channel-wide dashboard totals and not view gains.

- YouTube: 7 posts, 2,677 views, average views per video 382.43
- TikTok: 6 posts, 627 views, average views per video 104.50

View gain stays unknown until there is an earlier baseline to compare against. `suggestedClipsKeptShare` stays `null` until that share is recorded.

### Manual refresh

`scripts/refresh_alpha_test_views.py` reads source URLs from the `ALPHA_TEST_SOURCES` environment variable. That value is not stored in this repository. If the variable is absent, the script skips and leaves the data file unchanged. A successful refresh updates the displayed fields: views, clips posted, and average views per video. A platform is updated only when every listed post for that platform is fetched. If any post fails, that platform keeps its previous numbers. YouTube counts are taken from the player response for the requested video when that response is present. A fallback count is used only when it can be tied to that same video. If the extracted counts disagree, that post fails instead of recording a number. Failed fetches are retried before the post is marked failed.

`.github/workflows/refresh-alpha-test-views.yml` can run that script on demand. It does not run on a schedule.

### Still manual

These values cannot be refreshed from public pages without a source list and, for some metrics, a platform login or API key:

- views on the GameClipForge posts
- view gain, once an earlier baseline exists
- clips posted
- average views per video
- share of suggested clips kept

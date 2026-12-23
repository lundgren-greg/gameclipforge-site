#!/usr/bin/env python3
"""Refresh public alpha-test clip views into the local data file.

Uses public pages only. No API keys. Period analytics stay manual.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "alpha-test-view-gains.json"
SOURCES_PATH = ROOT / "data" / "alpha-test-sources.json"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    digits = re.sub(r"[^\d]", "", value)
    if not digits:
        return None
    return int(digits)


def youtube_video_id(url: str) -> str | None:
    match = re.search(r"(?:v=|/shorts/|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None


def fetch_youtube_clip_views(url: str) -> tuple[int | None, int | None]:
    video_id = youtube_video_id(url)
    if not video_id:
        raise ValueError(f"Could not read a YouTube video id from {url}")
    html = fetch(f"https://www.youtube.com/watch?v={video_id}")
    views = None
    for pattern in (
        r'"originalViewCount":"(\d+)"',
        r'"videoViewCountRenderer":\{"viewCount":\{"simpleText":"([^"]+)"',
        r'"viewCount":\{"simpleText":"([^"]+)"\}',
    ):
        match = re.search(pattern, html)
        if match:
            views = parse_int(match.group(1))
            if views is not None:
                break
    subscribers = None
    sub_match = re.search(
        r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([^"]+)"',
        html,
    )
    if sub_match:
        subscribers = parse_int(sub_match.group(1))
    return views, subscribers


def fetch_tiktok_clip_views(url: str) -> tuple[int | None, int | None]:
    html = fetch(url)
    match = re.search(
        r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">(.*?)</script>',
        html,
    )
    if not match:
        raise ValueError("TikTok page did not include public video data")
    payload = json.loads(match.group(1))
    detail = payload.get("__DEFAULT_SCOPE__", {}).get("webapp.video-detail", {})
    item = (detail.get("itemInfo") or {}).get("itemStruct") or {}
    stats = item.get("stats") or {}
    author_stats = item.get("authorStats") or {}
    views = parse_int(str(stats.get("playCount"))) if stats.get("playCount") is not None else None
    followers = (
        parse_int(str(author_stats.get("followerCount")))
        if author_stats.get("followerCount") is not None
        else None
    )
    video_id_match = re.search(r"/video/(\d+)", url)
    if video_id_match and item.get("id") and str(item.get("id")) != video_id_match.group(1):
        raise ValueError("TikTok page returned a different video than requested")
    return views, followers


def platform_index(data: dict) -> dict[str, dict]:
    return {platform["id"]: platform for platform in data.get("platforms", [])}


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    platforms = platform_index(data)
    today = datetime.now(timezone.utc).date().isoformat()
    successes = 0
    failures = 0

    grouped: dict[str, list[str]] = {}
    for post in sources.get("posts", []):
        grouped.setdefault(post["platform"], []).append(post["url"])

    for platform_id, urls in grouped.items():
        platform = platforms.get(platform_id)
        if platform is None:
            print(f"skip unknown platform {platform_id}", file=sys.stderr)
            failures += 1
            continue

        clip_views: list[int] = []
        audience_subscribers = None
        audience_followers = None
        for url in urls:
            try:
                if platform_id == "youtube":
                    views, subscribers = fetch_youtube_clip_views(url)
                    if subscribers is not None:
                        audience_subscribers = subscribers
                elif platform_id == "tiktok":
                    views, followers = fetch_tiktok_clip_views(url)
                    if followers is not None:
                        audience_followers = followers
                else:
                    raise ValueError(f"No public fetcher for {platform_id}")
                if views is None:
                    raise ValueError("public view count was missing")
                clip_views.append(views)
                print(f"{platform_id}: {views} public views")
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as error:
                failures += 1
                print(f"{platform_id}: refresh failed ({error})", file=sys.stderr)

        if clip_views:
            total = sum(clip_views)
            counted = len(clip_views)
            platform["latestPublicClipViews"] = {
                "asOf": today,
                "views": total,
                "clipsCounted": counted,
                "averageViewsPerVideo": round(total / counted, 2),
            }
            successes += 1

        latest_audience = platform.setdefault(
            "latestPublicAudience",
            {"asOf": None, "subscribers": None, "followers": None},
        )
        if audience_subscribers is not None or audience_followers is not None:
            latest_audience["asOf"] = today
            if audience_subscribers is not None:
                latest_audience["subscribers"] = audience_subscribers
            if audience_followers is not None:
                latest_audience["followers"] = audience_followers

    if successes:
        data["updatedOn"] = today
        DATA_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"updated {DATA_PATH.relative_to(ROOT)}")
    else:
        print("no public view counts were refreshed; data file left unchanged", file=sys.stderr)

    if failures and not successes:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

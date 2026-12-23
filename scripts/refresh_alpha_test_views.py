#!/usr/bin/env python3
"""Refresh public alpha-test clip views into the local data file.

Source URLs come from the ALPHA_TEST_SOURCES environment variable.
If that value is absent, the script exits without changing the data file.
A platform is updated only when every listed post for that platform is fetched.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "alpha-test-view-gains.json"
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


def fetch_youtube_clip_views(url: str) -> int | None:
    video_id = youtube_video_id(url)
    if not video_id:
        raise ValueError("Could not read a YouTube video id from a source URL")
    html = fetch(f"https://www.youtube.com/watch?v={video_id}")
    for pattern in (
        r'"originalViewCount":"(\d+)"',
        r'"videoViewCountRenderer":\{"viewCount":\{"simpleText":"([^"]+)"',
        r'"viewCount":\{"simpleText":"([^"]+)"\}',
    ):
        match = re.search(pattern, html)
        if match:
            views = parse_int(match.group(1))
            if views is not None:
                return views
    return None


def fetch_tiktok_clip_views(url: str) -> int | None:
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
    views = parse_int(str(stats.get("playCount"))) if stats.get("playCount") is not None else None
    video_id_match = re.search(r"/video/(\d+)", url)
    if video_id_match and item.get("id") and str(item.get("id")) != video_id_match.group(1):
        raise ValueError("TikTok page returned a different video than requested")
    return views


def fetch_platform_views(platform_id: str, url: str) -> int | None:
    if platform_id == "youtube":
        return fetch_youtube_clip_views(url)
    if platform_id == "tiktok":
        return fetch_tiktok_clip_views(url)
    raise ValueError(f"No public fetcher for {platform_id}")


def load_sources() -> dict | None:
    raw = os.environ.get("ALPHA_TEST_SOURCES", "").strip()
    if not raw:
        return None
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("ALPHA_TEST_SOURCES must be a JSON object")
    return payload


def platform_index(data: dict) -> dict[str, dict]:
    return {platform["id"]: platform for platform in data.get("platforms", [])}


def apply_platform_totals(platform: dict, clip_views: list[int]) -> None:
    total = sum(clip_views)
    counted = len(clip_views)
    views = platform.setdefault("views", {})
    views["value"] = total
    platform["clipsPosted"] = counted
    platform["averageViewsPerVideo"] = round(total / counted, 2)
    platform.pop("latestPublicClipViews", None)


def stamp_refresh(data: dict, now: datetime) -> None:
    data["recordedOn"] = now.date().isoformat()
    data["updatedOn"] = now.date().isoformat()
    data["checkedAt"] = now.replace(microsecond=0).isoformat()
    clips = 0
    found = False
    for platform in data.get("platforms", []):
        if platform.get("clipsPosted") is not None:
            clips += int(platform["clipsPosted"])
            found = True
        platform.pop("latestPublicClipViews", None)
    if found:
        data.setdefault("sampleSize", {})["clips"] = clips


def main() -> int:
    try:
        sources = load_sources()
    except (ValueError, json.JSONDecodeError):
        print("ALPHA_TEST_SOURCES is not valid JSON; data file left unchanged", file=sys.stderr)
        return 1

    if sources is None:
        print("ALPHA_TEST_SOURCES is not set; skipping public clip refresh")
        return 0

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    platforms = platform_index(data)
    successes = 0
    failures = 0

    grouped: dict[str, list[str]] = {}
    for post in sources.get("posts", []):
        platform_id = post.get("platform")
        url = post.get("url")
        if platform_id and url:
            grouped.setdefault(platform_id, []).append(url)

    for platform_id, urls in grouped.items():
        platform = platforms.get(platform_id)
        if platform is None:
            print(f"skip unknown platform {platform_id}", file=sys.stderr)
            failures += 1
            continue

        clip_views: list[int] = []
        platform_failed = False
        for url in urls:
            try:
                views = fetch_platform_views(platform_id, url)
                if views is None:
                    raise ValueError("public view count was missing")
                clip_views.append(views)
                print(f"{platform_id}: refreshed one public clip view count")
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
                platform_failed = True
                failures += 1
                print(f"{platform_id}: refresh failed", file=sys.stderr)

        if platform_failed or len(clip_views) != len(urls):
            print(f"{platform_id}: leaving previous numbers unchanged", file=sys.stderr)
            continue

        apply_platform_totals(platform, clip_views)
        successes += 1

    if successes:
        stamp_refresh(data, datetime.now(timezone.utc))
        DATA_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        try:
            shown = DATA_PATH.relative_to(ROOT)
        except ValueError:
            shown = DATA_PATH
        print(f"updated {shown}")
        return 0

    print("no public view counts were refreshed; data file left unchanged", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

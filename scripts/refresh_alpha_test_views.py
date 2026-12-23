#!/usr/bin/env python3
"""Refresh public alpha-test clip views into the local data file.

Source URLs come from the ALPHA_TEST_SOURCES environment variable.
If that value is absent, the script exits without changing the data file.
A platform is updated only when every listed post for that platform is fetched.
YouTube counts are taken only when they belong to the requested video.
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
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
FETCH_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 1.0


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


def fetch_with_retries(url: str) -> str:
    last_error: Exception | None = None
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        try:
            return fetch(url)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt < FETCH_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
    raise urllib.error.URLError(f"fetch failed after {FETCH_ATTEMPTS} attempts") from last_error


def parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    digits = re.sub(r"[^\d]", "", str(value))
    if not digits:
        return None
    return int(digits)


def youtube_video_id(url: str) -> str | None:
    match = re.search(r"(?:v=|/shorts/|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None


def extract_json_object(html: str, marker: str) -> dict | None:
    start_marker = html.find(marker)
    if start_marker < 0:
        return None
    start = html.find("{", start_marker)
    if start < 0:
        return None
    depth = 0
    in_string = False
    escape = False
    for index, char in enumerate(html[start:], start):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    payload = json.loads(html[start : index + 1])
                except json.JSONDecodeError:
                    return None
                return payload if isinstance(payload, dict) else None
    return None


def entity_key_matches(key: str, video_id: str) -> bool:
    padded = key + "=" * ((4 - len(key) % 4) % 4)
    try:
        raw = base64.b64decode(padded)
    except (ValueError, TypeError):
        return False
    return video_id.encode("ascii") in raw


def confirmed_youtube_views(html: str, video_id: str) -> set[int]:
    counts: set[int] = set()
    payload = extract_json_object(html, "ytInitialPlayerResponse") or {}
    details = payload.get("videoDetails") or {}
    if details.get("videoId") == video_id:
        views = parse_int(details.get("viewCount"))
        if views is not None:
            counts.add(views)
    microformat = ((payload.get("microformat") or {}).get("playerMicroformatRenderer") or {})
    if microformat.get("externalVideoId") == video_id:
        views = parse_int(microformat.get("viewCount"))
        if views is not None:
            counts.add(views)

    for match in re.finditer(
        r'"key":"([^"]+)","viewCount":\{"simpleText":"([^"]+)"',
        html,
    ):
        if entity_key_matches(match.group(1), video_id):
            views = parse_int(match.group(2))
            if views is not None:
                counts.add(views)

    for match in re.finditer(r'"originalViewCount":"(\d+)"', html):
        window = html[max(0, match.start() - 240) : match.end() + 80]
        keys = re.findall(r'"entityKey":"([^"]+)"', window) + re.findall(r'"key":"([^"]+)"', window)
        if any(entity_key_matches(key, video_id) for key in keys):
            counts.add(int(match.group(1)))
    return counts


def choose_youtube_views(counts: set[int]) -> int:
    if len(counts) == 1:
        return next(iter(counts))
    if len(counts) > 1:
        raise ValueError("YouTube view count was inconsistent for the requested video")
    raise ValueError("YouTube view count was missing for the requested video")


def fetch_youtube_clip_views(url: str) -> int:
    video_id = youtube_video_id(url)
    if not video_id:
        raise ValueError("Could not read a YouTube video id from a source URL")

    counts: set[int] = set()
    last_error: Exception | None = None
    pages = (
        f"https://www.youtube.com/watch?v={video_id}",
        f"https://www.youtube.com/shorts/{video_id}",
    )
    for page in pages:
        try:
            html = fetch_with_retries(page)
            counts.update(confirmed_youtube_views(html, video_id))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as error:
            last_error = error

    if counts:
        return choose_youtube_views(counts)
    if isinstance(last_error, ValueError):
        raise last_error
    raise ValueError("YouTube fetch failed after retries") from last_error


def fetch_tiktok_clip_views(url: str) -> int | None:
    html = fetch_with_retries(url)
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
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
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

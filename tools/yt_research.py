#!/usr/bin/env python3
"""YouTube Data API v3 research helper using Windows DPAPI encrypted YOUTUBE_API_KEY."""
from __future__ import annotations
import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_secrets import load_keys

BASE = "https://www.googleapis.com/youtube/v3"


def yt_get(endpoint: str, params: dict) -> dict:
    keys = load_keys()
    api_key = keys.get("YOUTUBE_API_KEY")
    if not api_key:
        raise RuntimeError("YOUTUBE_API_KEY not found in DPAPI secret store.")
    q = dict(params)
    q["key"] = api_key
    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def search_jp(query: str, max_results: int = 10, order: str = "viewCount", published_after: str | None = None) -> list[dict]:
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "regionCode": "JP",
        "relevanceLanguage": "ja",
        "order": order,
        "maxResults": max_results,
    }
    if published_after:
        params["publishedAfter"] = published_after
    res = yt_get("search", params)
    ids = [item["id"]["videoId"] for item in res.get("items", []) if item.get("id", {}).get("videoId")]
    if not ids:
        return []
    stats = yt_get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)})
    out = []
    for v in stats.get("items", []):
        sn = v.get("snippet", {})
        st = v.get("statistics", {})
        out.append({
            "videoId": v["id"],
            "title": sn.get("title"),
            "channelTitle": sn.get("channelTitle"),
            "channelId": sn.get("channelId"),
            "publishedAt": sn.get("publishedAt"),
            "duration": v.get("contentDetails", {}).get("duration"),
            "views": int(st.get("viewCount", 0)),
            "likes": int(st.get("likeCount", 0)),
            "comments": int(st.get("commentCount", 0)),
        })
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="YouTube Data API v3 JP research CLI")
    p.add_argument("--query", required=True, help="Search query (Japanese or English)")
    p.add_argument("--max", type=int, default=10)
    p.add_argument("--order", default="viewCount", choices=["viewCount", "relevance", "date"])
    p.add_argument("--after", default=None, help="RFC3339 publishedAfter e.g. 2026-08-01T00:00:00Z")
    args = p.parse_args()
    rows = search_jp(args.query, args.max, args.order, args.after)
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

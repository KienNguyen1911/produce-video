"""Collect channel analytics and report observations against configured targets."""
from __future__ import annotations

import argparse
import concurrent.futures
import io
import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from browser_profiles import (
    QUEUE_PATH,
    TRACKED_PATH,
    AuthRequiredError,
    ChannelMismatchError,
    StudioSession,
    load_config,
)

VN_TZ = timezone(timedelta(hours=7))
API_BASE = "https://www.googleapis.com/youtube/v3"

def _load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _get_youtube_api_key() -> str:
    try:
        from video_secrets import load_keys
        return (load_keys().get("YOUTUBE_API_KEY") or "").strip()
    except Exception:
        return ""


def _yt_api_get(endpoint: str, params: dict[str, str], api_key: str) -> dict[str, Any]:
    q = dict(params)
    q["key"] = api_key
    url = f"{API_BASE}/{endpoint}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_iso_duration_sec(iso: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mi * 60 + s


def _fmt_sec(sec: int) -> str:
    if sec <= 0:
        return "0:00"
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _duration_str_to_sec(fmt: str) -> int:
    if not fmt:
        return 0
    parts = [int(p) for p in fmt.strip().split(":") if p.isdigit()]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return 0


def _parse_number_text(raw: str) -> float | None:
    s = (raw or "").replace("\u00a0", " ").replace("\u202f", " ").strip()
    s = s.replace("—", "").replace("–", "").strip()
    if not s:
        return None
    m = re.search(r"([+-]?[\d.,]+)\s*(Tr|K|M|B|N|%)?", s, flags=re.IGNORECASE)
    if not m:
        return None
    num_s = m.group(1)
    if "," in num_s and "." not in num_s:
        parts = num_s.split(",")
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            num_s = parts[0] + "." + parts[1]
        else:
            num_s = num_s.replace(",", "")
    elif "." in num_s and "," in num_s:
        if num_s.rfind(",") > num_s.rfind("."):
            num_s = num_s.replace(".", "").replace(",", ".")
        else:
            num_s = num_s.replace(",", "")
    elif "." in num_s:
        parts = num_s.split(".")
        if len(parts) >= 2 and all(len(p) == 3 for p in parts[1:]):
            num_s = "".join(parts)
    try:
        val = float(num_s)
    except ValueError:
        return None
    suf = (m.group(2) or "").upper()
    if suf in ("K", "N"):
        val *= 1_000
    elif suf in ("M", "TR"):
        val *= 1_000_000
    elif suf == "B":
        val *= 1_000_000_000
    return val


def fetch_api_channel_and_videos(
    channel_id: str, tracked_ids: list[str], api_key: str
) -> dict[str, Any]:
    """Fetch public channel stats + discover recent uploads + fetch video statistics & metadata."""
    if not api_key or not channel_id:
        return {"channel_stats": {}, "videos": {}}

    out: dict[str, Any] = {"channel_stats": {}, "videos": {}}
    ch_res = _yt_api_get(
        "channels",
        {"part": "snippet,statistics,contentDetails", "id": channel_id},
        api_key,
    )
    items = ch_res.get("items") or []
    uploads_pl = ""
    if items:
        it = items[0]
        st = it.get("statistics") or {}
        out["channel_stats"] = {
            "title": (it.get("snippet") or {}).get("title", ""),
            "subscribers": int(st.get("subscriberCount", 0)),
            "total_views": int(st.get("viewCount", 0)),
            "video_count": int(st.get("videoCount", 0)),
        }
        uploads_pl = (
            ((it.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads", "")
        )

    all_ids = list(dict.fromkeys([vid for vid in tracked_ids if vid]))
    if uploads_pl:
        try:
            pl_res = _yt_api_get(
                "playlistItems",
                {"part": "contentDetails", "playlistId": uploads_pl, "maxResults": "15"},
                api_key,
            )
            for item in pl_res.get("items") or []:
                vid = (item.get("contentDetails") or {}).get("videoId")
                if vid and vid not in all_ids:
                    all_ids.append(vid)
        except Exception:
            pass

    if not all_ids:
        return out

    for i in range(0, len(all_ids), 50):
        batch = all_ids[i : i + 50]
        v_res = _yt_api_get(
            "videos",
            {"part": "snippet,statistics,contentDetails,status", "id": ",".join(batch)},
            api_key,
        )
        now_utc = datetime.now(timezone.utc)
        for v in v_res.get("items") or []:
            vid = v["id"]
            sn = v.get("snippet") or {}
            st = v.get("statistics") or {}
            cd = v.get("contentDetails") or {}
            status = v.get("status") or {}
            pub_iso = sn.get("publishedAt", "")
            age_hours = None
            pub_vn = ""
            if pub_iso:
                try:
                    dt_utc = datetime.fromisoformat(pub_iso.replace("Z", "+00:00"))
                    age_hours = round((now_utc - dt_utc).total_seconds() / 3600.0, 1)
                    pub_vn = dt_utc.astimezone(VN_TZ).strftime("%Y-%m-%d %H:%M")
                except Exception:
                    pass
            dur_s = _parse_iso_duration_sec(cd.get("duration", ""))
            out["videos"][vid] = {
                "video_id": vid,
                "video_url": f"https://youtu.be/{vid}",
                "studio_analytics_url": f"https://studio.youtube.com/video/{vid}/analytics/hub_overview",
                "title": sn.get("title", ""),
                "tags": sn.get("tags") or [],
                "category_id": sn.get("categoryId", ""),
                "published_at_vn": pub_vn,
                "age_hours": age_hours,
                "eligible_48h": (age_hours is not None and age_hours >= 48.0),
                "duration_sec": dur_s,
                "duration_fmt": _fmt_sec(dur_s),
                "privacy": status.get("privacyStatus", ""),
                "views": int(st.get("viewCount", 0)),
                "likes": int(st.get("likeCount", 0)),
                "comments": int(st.get("commentCount", 0)),
            }
    return out


def _extract_body_text(page) -> str:
    try:
        return page.evaluate("() => (document.body && document.body.innerText) ? document.body.innerText : ''") or ""
    except Exception:
        return ""


def _clean_lines(body_text: str) -> list[str]:
    text = (body_text or "").replace("\u00a0", " ").replace("\u202f", " ").replace("\u200e", "").replace("\u2068", "").replace("\u2069", "")
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def _value_after(lines: list[str], labels: list[str], skip_sublabels: set[str] | None = None) -> str:
    skip = skip_sublabels or {
        "từ khi xuất bản", "since published", "48 giờ", "48 hours",
        "last 28 days", "28 ngày", "7 ngày", "last 7 days",
    }
    for i, ln in enumerate(lines):
        low = ln.lower()
        if any(low == lb or low.startswith(lb) for lb in labels):
            for j in range(i + 1, min(i + 5, len(lines))):
                cand = lines[j]
                if cand.lower() in skip:
                    continue
                if re.search(r"\d", cand):
                    return cand
    return ""


def _parse_hub_overview_text(body_text: str, duration_sec: int) -> dict[str, Any]:
    """Parse Tab 1: hub_overview."""
    lines = _clean_lines(body_text)
    res: dict[str, Any] = {
        "studio_views": None,
        "watch_time_hours": None,
        "subs_gained": None,
        "views_48h": None,
        "impressions": None,
        "ctr_pct": None,
        "avd_fmt": "",
        "avd_pct": None,
        "browse_pct": None,
        "suggested_pct": None,
        "search_pct": None,
        "japan_pct": None,
    }

    v_raw = _value_after(lines, ["lượt xem", "views"])
    if v_raw:
        n = _parse_number_text(v_raw)
        if n is not None:
            res["studio_views"] = int(round(n))

    wt_raw = _value_after(lines, ["thời gian xem (giờ)", "watch time (hours)"])
    if wt_raw:
        n = _parse_number_text(wt_raw)
        if n is not None:
            res["watch_time_hours"] = round(n, 2)

    sub_raw = _value_after(lines, ["người đăng ký", "subscribers"])
    if sub_raw:
        m = re.search(r"([+-]?\d+)", sub_raw.replace(",", "").replace(".", ""))
        if m:
            res["subs_gained"] = int(m.group(1))

    v48_raw = _value_after(lines, ["số lượt xem trong 48 giờ", "views • 48 hours", "realtime"])
    if v48_raw:
        n = _parse_number_text(v48_raw)
        if n is not None:
            res["views_48h"] = int(round(n))

    imp_raw = _value_after(lines, ["số lượt hiển thị", "impressions"])
    if imp_raw:
        n = _parse_number_text(imp_raw)
        if n is not None:
            res["impressions"] = int(round(n))

    ctr_raw = _value_after(lines, ["tỷ lệ nhấp", "impressions click-through rate", "click-through rate"])
    if ctr_raw:
        n = _parse_number_text(ctr_raw)
        if n is not None:
            res["ctr_pct"] = round(n, 2)

    avd_raw = _value_after(lines, ["thời lượng xem trung bình", "average view duration"])
    if avd_raw:
        m_avd = re.search(r"(\d+:\d{2}(?::\d{2})?)", avd_raw)
        if m_avd:
            res["avd_fmt"] = m_avd.group(1)
        m_pct = re.search(r"\(([\d.,]+)%\)", avd_raw)
        if m_pct:
            n = _parse_number_text(m_pct.group(1))
            if n is not None:
                res["avd_pct"] = round(n, 1)

    if res["avd_pct"] is None and res["avd_fmt"] and duration_sec > 0:
        avd_sec = _duration_str_to_sec(res["avd_fmt"])
        if avd_sec > 0:
            res["avd_pct"] = round(avd_sec * 100.0 / duration_sec, 1)

    jp_raw = _value_after(lines, ["nhật bản", "japan"])
    if jp_raw and "%" in jp_raw:
        n = _parse_number_text(jp_raw)
        if n is not None:
            res["japan_pct"] = round(n, 1)

    # Parse Traffic source counts on hub_overview ("Từ khi xuất bản") as fallback %
    src_counts: dict[str, float] = {}
    in_traffic = False
    for i, ln in enumerate(lines):
        low = ln.lower()
        if "cách người xem tìm thấy video này" in low or "how viewers find this video" in low:
            # Prefer the 'Từ khi xuất bản' / 'Since published' block over the 48h block
            block_header = " ".join(lines[i : min(i + 3, len(lines))]).lower()
            if "48" in block_header and res.get("browse_pct") is not None:
                continue
            in_traffic = True
            src_counts = {}
            continue
        if in_traffic:
            if any(stop in low for stop in ["số lượt hiển thị", "impressions", "phạm vi tiếp cận", "reach", "mức độ tương tác"]):
                total_src = sum(src_counts.values())
                if total_src > 0:
                    if "browse" in src_counts:
                        res["browse_pct"] = round(src_counts["browse"] * 100.0 / total_src, 1)
                    if "suggested" in src_counts:
                        res["suggested_pct"] = round(src_counts["suggested"] * 100.0 / total_src, 1)
                    if "search" in src_counts:
                        res["search_pct"] = round(src_counts["search"] * 100.0 / total_src, 1)
                in_traffic = False
                continue
            if i + 1 < len(lines) and re.match(r"^[\d.,]+%?$", lines[i + 1]):
                val = _parse_number_text(lines[i + 1])
                if val is not None:
                    if "duyệt xem" in low or "browse" in low:
                        src_counts["browse"] = val
                    elif "đề xuất" in low or "suggested" in low:
                        src_counts["suggested"] = val
                    elif "tìm kiếm" in low or "search" in low:
                        src_counts["search"] = val
                    else:
                        src_counts[f"other_{i}"] = val

    return res


def _parse_hub_reach_text(body_text: str) -> dict[str, Any]:
    """Parse Tab 2: hub_reach (Unique viewers, Funnel, Traffic sources %, Suggested titles, Search terms)."""
    lines = _clean_lines(body_text)
    res: dict[str, Any] = {
        "unique_viewers": None,
        "funnel_impressions": None,
        "funnel_ctr_pct": None,
        "funnel_views": None,
        "funnel_avd_fmt": "",
        "funnel_watch_time_hours": None,
        "browse_pct": None,
        "suggested_pct": None,
        "search_pct": None,
        "playlist_pct": None,
        "suggested_titles": [],
        "search_terms": [],
    }

    uv_raw = _value_after(lines, ["số người xem riêng biệt", "unique viewers"])
    if uv_raw:
        n = _parse_number_text(uv_raw)
        if n is not None:
            res["unique_viewers"] = int(round(n))

    fv_raw = _value_after(lines, ["lượt xem có chủ đích từ lượt hiển thị", "views from impressions"])
    if fv_raw:
        n = _parse_number_text(fv_raw)
        if n is not None:
            res["funnel_views"] = int(round(n))

    favd_raw = _value_after(lines, ["thời lượng xem trung bình", "average view duration"])
    if favd_raw:
        m_avd = re.search(r"(\d+:\d{2}(?::\d{2})?)", favd_raw)
        if m_avd:
            res["funnel_avd_fmt"] = m_avd.group(1)

    fwt_raw = _value_after(lines, ["thời gian xem từ số lượt hiển thị (giờ)", "watch time from impressions (hours)"])
    if fwt_raw:
        n = _parse_number_text(fwt_raw)
        if n is not None:
            res["funnel_watch_time_hours"] = round(n, 2)

    # Traffic source percentages
    for i, ln in enumerate(lines):
        low = ln.lower()
        if i + 1 < len(lines) and "%" in lines[i + 1]:
            val = _parse_number_text(lines[i + 1])
            if val is None:
                continue
            if "tính năng duyệt xem" in low or "browse features" in low:
                res["browse_pct"] = round(val, 1)
            elif "video đề xuất" in low or "suggested videos" in low:
                res["suggested_pct"] = round(val, 1)
            elif "tìm kiếm trên youtube" in low or "youtube search" in low:
                res["search_pct"] = round(val, 1)
            elif "danh sách phát" in low or "playlists" in low:
                res["playlist_pct"] = round(val, 1)

    # Top Suggested Videos ("Nội dung giúp người xem tìm thấy video này" / "Content suggesting this video")
    for idx, ln in enumerate(lines):
        low = ln.lower()
        if "nội dung giúp người xem tìm thấy video này" in low or "content suggesting this video" in low:
            sug_list: list[str] = []
            j = idx + 1
            while j < min(idx + 25, len(lines)):
                cur = lines[j]
                clow = cur.lower()
                if any(stop in clow for stop in ["thông báo gửi", "notifications", "danh sách phát", "trang web"]):
                    break
                if clow in {
                    "lượt xem • từ khi xuất bản", "views • since published",
                    "tổng tỷ lệ lưu lượng truy cập", "proportion of your total traffic",
                    "không đủ dữ liệu", "not enough data",
                }:
                    j += 1
                    continue
                if re.match(r"^[\d.,]+%$", cur):
                    j += 1
                    continue
                pct_next = lines[j + 1] if (j + 1 < len(lines) and re.match(r"^[\d.,]+%$", lines[j + 1])) else ""
                item_s = f"{cur} ({pct_next})" if pct_next else cur
                sug_list.append(item_s)
                j += 2 if pct_next else 1
                if len(sug_list) >= 8:
                    break
            res["suggested_titles"] = sug_list
            break

    return res


def _parse_hub_engagement_text(body_text: str, duration_sec: int) -> dict[str, Any]:
    """Parse Tab 3: hub_engagement (Key Moments true retention AVD & %, 0:30 retention)."""
    lines = _clean_lines(body_text)
    res: dict[str, Any] = {
        "retention_avd_fmt": "",
        "retention_avd_pct": None,
        "ret30_pct": None,
        "shares": None,
    }

    sh_raw = _value_after(lines, ["lượt chia sẻ", "shares"])
    if sh_raw:
        n = _parse_number_text(sh_raw)
        if n is not None:
            res["shares"] = int(round(n))

    for i, ln in enumerate(lines):
        low = ln.lower()
        if "những khoảnh khắc giữ chân người xem hiệu quả nhất" in low or "key moments for audience retention" in low:
            window = lines[i + 1 : min(i + 12, len(lines))]
            for w in window:
                if not res["retention_avd_fmt"] and re.match(r"^\d+:\d{2}(?::\d{2})?$", w):
                    res["retention_avd_fmt"] = w
                elif res["retention_avd_pct"] is None and re.match(r"^[\d.,]+%$", w):
                    val = _parse_number_text(w)
                    if val is not None and val <= 100.0:
                        res["retention_avd_pct"] = round(val, 1)
            break

    for pat in [
        r"(?:still watching at 0:30|at 0:30|vẫn đang xem ở phút 0:30|ở mốc 0:30)[^\d]{0,25}([\d.,]+)%",
        r"([\d.,]+)%\s*(?:of viewers are still watching at 0:30|still watching at 0:30|người xem vẫn đang xem)",
    ]:
        m_r = re.search(pat, body_text, flags=re.IGNORECASE)
        if m_r:
            n = _parse_number_text(m_r.group(1))
            if n is not None:
                res["ret30_pct"] = round(n, 1)
                break

    return res


def _parse_hub_audience_text(body_text: str) -> dict[str, Any]:
    """Parse Tab 4: hub_audience (Device %, Subtitles %, Geography %)."""
    lines = _clean_lines(body_text)
    res: dict[str, Any] = {
        "mobile_pct": None,
        "desktop_pct": None,
        "tablet_pct": None,
        "tv_pct": None,
        "cc_none_pct": None,
        "cc_jp_pct": None,
        "japan_pct": None,
    }

    for i, ln in enumerate(lines):
        low = ln.lower()
        if i + 1 < len(lines) and "%" in lines[i + 1]:
            val = _parse_number_text(lines[i + 1])
            if val is None:
                continue
            if low in ("điện thoại di động", "mobile"):
                res["mobile_pct"] = round(val, 1)
            elif low in ("máy tính", "computer"):
                res["desktop_pct"] = round(val, 1)
            elif low in ("máy tính bảng", "tablet"):
                res["tablet_pct"] = round(val, 1)
            elif low in ("tv", "màn hình tv"):
                res["tv_pct"] = round(val, 1)
            elif low in ("không có phụ đề", "no subtitles"):
                res["cc_none_pct"] = round(val, 1)
            elif low in ("tiếng nhật", "japanese"):
                res["cc_jp_pct"] = round(val, 1)
            elif low in ("nhật bản", "japan"):
                res["japan_pct"] = round(val, 1)

    return res


def _goto_studio_tab(page, url: str, expected_keywords: list[str]) -> str:
    """Navigate to a YouTube Studio analytics tab and wait until #main renders real metrics."""
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    deadline = time.time() + 25.0
    while time.time() < deadline:
        try:
            txt = page.evaluate(
                "() => { const m = document.querySelector('#main'); return m ? (m.innerText || '') : ''; }"
            ) or ""
            low = txt.lower()
            if len(txt.strip()) > 180 and any(k in low for k in expected_keywords):
                time.sleep(1.5)
                return _extract_body_text(page)
        except Exception:
            pass
        time.sleep(0.8)
    time.sleep(2.0)
    return _extract_body_text(page)


def _capture_tab_with_scroll(page, tab_name: str, dest_dirs: list[Path], prefix: str) -> dict[str, str]:
    """Capture top and scrolled-bottom screenshots of a YouTube Studio tab (#main scroller)."""
    saved: dict[str, str] = {}
    try:
        page.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
        time.sleep(0.4)
        top_name = f"{prefix}_{tab_name}_top.png"
        primary_top = dest_dirs[0] / top_name
        page.screenshot(path=str(primary_top))
        for d in dest_dirs[1:]:
            shutil.copy2(primary_top, d / top_name)
        saved[f"{tab_name}_top_screenshot"] = primary_top.as_posix()

        scrolled = page.evaluate(
            "() => { const m = document.querySelector('#main'); if (!m || m.scrollHeight <= m.clientHeight + 80) return 0; m.scrollTop = m.scrollHeight; return m.scrollTop; }"
        )
        if scrolled and float(scrolled) > 40:
            time.sleep(0.5)
            bot_name = f"{prefix}_{tab_name}_bottom.png"
            primary_bot = dest_dirs[0] / bot_name
            page.screenshot(path=str(primary_bot))
            for d in dest_dirs[1:]:
                shutil.copy2(primary_bot, d / bot_name)
            saved[f"{tab_name}_bottom_screenshot"] = primary_bot.as_posix()
    except Exception as exc:
        print(f"      [WARN] Screenshot capture failed on {tab_name}: {exc}")
    return saved


def scrape_studio_analytics_for_channel(
    ch_key: str,
    video_items: list[dict[str, Any]],
    screenshots_dir: Path,
    date_tag: str,
    tracked_lookup: dict[str, dict[str, Any]],
    *,
    headless: bool = False,
) -> tuple[str, dict[str, dict[str, Any]]]:
    """Visit all 4 Studio Analytics tabs for each video in a channel and archive evidence."""
    if not video_items:
        return ("no_videos", {})

    collected: dict[str, dict[str, Any]] = {}
    try:
        with StudioSession(ch_key, headless=headless) as sess:
            sess.verify_studio_channel(allow_unbound=False)
            page = sess.page
            for v in video_items:
                vid = v["video_id"]
                dur_sec = int(v.get("duration_sec") or 0)
                print(f"    [{ch_key.upper()} Studio] Scraping 4 tabs for {vid}...")

                dest_dirs = [screenshots_dir]
                t_meta = tracked_lookup.get(vid) or {}
                ep_dir_str = t_meta.get("episode_dir") or ""
                if ep_dir_str:
                    ep_ev_dir = Path(ep_dir_str) / "evidence" / date_tag
                    ep_ev_dir.mkdir(parents=True, exist_ok=True)
                    dest_dirs.insert(0, ep_ev_dir)

                prefix = f"{date_tag}_{ch_key}_{vid}"
                metrics: dict[str, Any] = {}

                # Tab 1: Overview
                ov_text = _goto_studio_tab(
                    page,
                    f"https://studio.youtube.com/video/{vid}/analytics/hub_overview",
                    ["lượt xem", "views", "impressions", "số lượt hiển thị"],
                )
                metrics.update(_parse_hub_overview_text(ov_text, dur_sec))
                metrics.update(_capture_tab_with_scroll(page, "overview", dest_dirs, prefix))

                # Tab 2: Reach
                reach_text = _goto_studio_tab(
                    page,
                    f"https://studio.youtube.com/video/{vid}/analytics/hub_reach",
                    ["hiển thị hình thu nhỏ", "impressions", "duyệt xem", "browse"],
                )
                reach_data = _parse_hub_reach_text(reach_text)
                for k, val in reach_data.items():
                    if val not in (None, "", []):
                        metrics[k] = val
                metrics.update(_capture_tab_with_scroll(page, "reach", dest_dirs, prefix))

                # Tab 3: Engagement
                eng_text = _goto_studio_tab(
                    page,
                    f"https://studio.youtube.com/video/{vid}/analytics/hub_engagement",
                    ["thời gian xem", "watch time", "giữ chân", "retention"],
                )
                eng_data = _parse_hub_engagement_text(eng_text, dur_sec)
                for k, val in eng_data.items():
                    if val not in (None, "", []):
                        metrics[k] = val
                metrics.update(_capture_tab_with_scroll(page, "engagement", dest_dirs, prefix))

                # Tab 4: Audience
                aud_text = _goto_studio_tab(
                    page,
                    f"https://studio.youtube.com/video/{vid}/analytics/hub_audience",
                    ["địa lý", "geographies", "thiết bị", "device"],
                )
                aud_data = _parse_hub_audience_text(aud_text)
                for k, val in aud_data.items():
                    if val not in (None, "", []):
                        metrics[k] = val
                metrics.update(_capture_tab_with_scroll(page, "audience", dest_dirs, prefix))

                if metrics.get("studio_views") is not None and metrics["studio_views"] > int(v.get("views") or 0):
                    metrics["views"] = metrics["studio_views"]

                collected[vid] = metrics
        return ("ok", collected)
    except AuthRequiredError as exc:
        print(f"  [NEEDS LOGIN] {ch_key}: {exc}")
        return ("needs_login", collected)
    except ChannelMismatchError as exc:
        print(f"  [MISMATCH] {ch_key}: {exc}")
        return ("mismatch", collected)
    except Exception as exc:
        print(f"  [STUDIO ERROR] {ch_key}: {exc}")
        return (f"error: {exc}", collected)


def evaluate_video_diagnosis(v: dict[str, Any], targets: dict[str, float], t_meta: dict[str, Any]) -> dict[str, Any]:
    """Describe the video and compare available metrics with configured channel targets."""
    avd_ret = v.get("retention_avd_pct")
    avd_overview = v.get("avd_pct")
    effective_avd = avd_ret if avd_ret is not None else avd_overview

    flags: list[str] = []
    insights: list[str] = []
    actions: list[str] = []

    if t_meta.get("pinned_comment_text") and not t_meta.get("pinned_comment_posted"):
        flags.append("Chưa ghi nhận đã ghim bình luận trong dữ liệu theo dõi.")
    if v.get("category_id"):
        insights.append(f"Danh mục hiện tại có ID `{v['category_id']}`.")
    if avd_ret is not None and avd_overview is not None:
        insights.append(f"AVD từ biểu đồ retention {avd_ret}% và AVD tổng quan {avd_overview}%.")
    if v.get("funnel_views") is not None and v.get("funnel_avd_fmt"):
        insights.append(f"Phễu hiển thị ghi nhận {v['funnel_views']} lượt xem, trung bình {v['funnel_avd_fmt']}.")
    if v.get("mobile_pct") is not None:
        insights.append(f"Thiết bị di động chiếm {v['mobile_pct']}%.")
    if v.get("japan_pct") is not None:
        insights.append(f"Người xem tại Nhật Bản chiếm {v['japan_pct']}%.")

    metrics = (
        ("ctr_min_pct", "CTR", v.get("ctr_pct")),
        ("avd_min_pct", "AVD", effective_avd),
        ("ret30_min_pct", "Retention 0:30", v.get("ret30_pct")),
        ("browse_min_pct", "Browse", v.get("browse_pct")),
    )
    comparisons = [
        (key, label, value, targets[key])
        for key, label, value in metrics
        if value is not None and targets.get(key) is not None
    ]
    below_target = {key for key, _, value, target in comparisons if value < target}
    for key, label, value, target in comparisons:
        if key in below_target:
            flags.append(f"{label} {value}% dưới mốc theo dõi của kênh ({target}%).")

    if "ctr_min_pct" in below_target:
        actions.append("Xem CTR theo nguồn và cỡ mẫu, rồi đối chiếu title và thumbnail với lời hứa của video.")
    if below_target & {"avd_min_pct", "ret30_min_pct"}:
        actions.append("Đối chiếu điểm rơi retention với lời dẫn và bản dựng của chính video.")

    if not comparisons:
        growth_status = "Chưa có số liệu và mốc cấu hình để đối chiếu"
    elif below_target:
        growth_status = "Có chỉ số dưới mốc theo dõi của kênh"
    else:
        growth_status = "Các chỉ số đối chiếu đạt mốc theo dõi của kênh"

    return {
        "growth_status": growth_status,
        "red_flags": flags,
        "insights": insights,
        "actions": actions,
    }


def _load_previous_video_snapshots(jsonl_path: Path) -> dict[str, dict[str, Any]]:
    prev: dict[str, dict[str, Any]] = {}
    if not jsonl_path.exists():
        return prev
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            snap = json.loads(line)
            for ch_data in (snap.get("channels") or {}).values():
                for v in ch_data.get("videos") or []:
                    if v.get("video_id"):
                        prev[v["video_id"]] = v
        except Exception:
            continue
    return prev


def _track_single_channel(
    ch_key: str,
    ch: dict[str, Any],
    tracked_raw: list[dict[str, Any]],
    tracked_lookup: dict[str, dict[str, Any]],
    api_key: str,
    cfg: dict[str, Any],
    screenshots_dir: Path,
    date_tag: str,
    *,
    prev_videos: dict[str, dict[str, Any]] | None = None,
    api_only: bool,
    headless: bool,
) -> tuple[str, dict[str, Any]]:
    cid = (ch.get("channel_id") or "").strip()
    ch_tracked = [v["video_id"] for v in tracked_raw if v.get("channel") == ch_key and v.get("video_id")]

    print(f"\n=== Tracking {ch_key.upper()} ({ch['label']}) ===")
    api_res = fetch_api_channel_and_videos(cid, ch_tracked, api_key) if cid else {"channel_stats": {}, "videos": {}}
    min_pub_date = cfg.get("track_published_after", "2026-11-01")
    ignore_ids = set(cfg.get("ignore_video_ids") or [])
    tracked_set = set(ch_tracked)
    video_list = [
        v for v in api_res["videos"].values()
        if v["video_id"] not in ignore_ids
        and (
            v["video_id"] in tracked_set
            or (v.get("published_at_vn") or "")[:10] >= min_pub_date
        )
    ]

    # Fallback to tracked_videos.json when YOUTUBE_API_KEY is unavailable so 4-Tab Studio scraping still runs.
    if not video_list and ch_tracked:
        now_vn = datetime.now(VN_TZ)
        pv_map = prev_videos or {}
        for t in tracked_raw:
            vid = t.get("video_id")
            if t.get("channel") != ch_key or not vid or vid in ignore_ids:
                continue
            pub_vn = (t.get("publish_at_vn") or "").strip()
            age_hours = None
            if pub_vn:
                try:
                    dt_vn = datetime.strptime(pub_vn[:16], "%Y-%m-%d %H:%M").replace(tzinfo=VN_TZ)
                    age_hours = round((now_vn - dt_vn).total_seconds() / 3600.0, 1)
                except Exception:
                    pass
            if age_hours is not None and age_hours < 0:
                continue
            pv = pv_map.get(vid) or {}
            video_list.append({
                "video_id": vid,
                "video_url": t.get("video_url") or f"https://youtu.be/{vid}",
                "studio_analytics_url": f"https://studio.youtube.com/video/{vid}/analytics/hub_overview",
                "title": pv.get("title") or t.get("title", ""),
                "tags": pv.get("tags") or [],
                "category_id": pv.get("category_id") or "",
                "published_at_vn": pub_vn,
                "age_hours": age_hours,
                "eligible_48h": (age_hours is not None and age_hours >= 48.0),
                "duration_sec": int(pv.get("duration_sec") or 0),
                "duration_fmt": pv.get("duration_fmt") or _fmt_sec(int(pv.get("duration_sec") or 0)),
                "privacy": "public",
                "views": None,
                "likes": pv.get("likes", 0),
                "comments": pv.get("comments", 0),
            })
        if video_list:
            print(f"  [FALLBACK] Loaded {len(video_list)} tracked videos for {ch_key} (API key missing; using Studio 4-Tab).")

    video_list.sort(key=lambda x: x.get("published_at_vn") or "", reverse=True)

    studio_status = "skipped"
    studio_map: dict[str, dict[str, Any]] = {}
    if not api_only:
        if not cid:
            studio_status = "unbound_channel"
            print(f"  [SKIP] {ch_key} has no channel_id yet.")
        elif not video_list:
            studio_status = "no_videos"
            print(f"  [INFO] No published videos found yet for {ch_key}.")
        else:
            studio_status, studio_map = scrape_studio_analytics_for_channel(
                ch_key, video_list[:10], screenshots_dir, date_tag, tracked_lookup, headless=headless
            )

    merged_videos = []
    for v in video_list:
        vid = v["video_id"]
        st = studio_map.get(vid) or {}
        t_meta = tracked_lookup.get(vid) or {}
        merged = {
            **v,
            **st,
            "episode_slug": t_meta.get("episode_slug", ""),
            "episode_dir": t_meta.get("episode_dir", ""),
            "evidence_dir": t_meta.get("evidence_dir", ""),
        }
        if merged.get("views") is None:
            merged["views"] = st.get("studio_views") if st.get("studio_views") is not None else 0
        diag = evaluate_video_diagnosis(merged, ch.get("targets") or {}, t_meta)
        merged.update(diag)
        merged_videos.append(merged)

        # Save per-episode latest_analysis.json inside episode_dir if linked
        if t_meta.get("episode_dir"):
            try:
                ep_path = Path(t_meta["episode_dir"])
                _save_json(ep_path / "video_tracking.json", {**t_meta, "latest_snapshot": merged})
            except Exception:
                pass

    return (
        ch_key,
        {
            "label": ch["label"],
            "channel_id": cid,
            "channel_name": ch.get("channel_name", ""),
            "channel_stats": api_res["channel_stats"],
            "studio_status": studio_status,
            "videos": merged_videos,
        },
    )


def render_daily_markdown(
    snapshot: dict[str, Any],
    prev_videos: dict[str, dict[str, Any]],
    queue_items: list[dict[str, Any]],
    tracked_raw: list[dict[str, Any]],
) -> str:
    now_vn = datetime.fromisoformat(snapshot["generated_at_vn"])
    is_sunday = now_vn.weekday() == 6
    lines: list[str] = []
    lines.append(f"# Báo Cáo Theo Dõi & Phân Tích 3 Kênh YouTube — {now_vn.strftime('%Y-%m-%d (%H:%M VN)')}")
    lines.append("")
    if is_sunday:
        lines.append("> **📅 HÔM NAY LÀ CHỦ NHẬT:** Báo cáo bao gồm mục **Tổng Kết Chủ Nhật (Luật Cứng `≥ 48 giờ`)** ở cuối trang.")
        lines.append("")

    # 1. Channel Overview
    lines.append("## 1. Tổng Quan 3 Kênh")
    lines.append("")
    lines.append("| Kênh | Tên kênh / Channel ID | Subs | Tổng Views | Số Video | Trạng thái Studio Profile |")
    lines.append("| :--- | :--- | :-: | :-: | :-: | :---: |")
    for ch_key, ch_data in snapshot["channels"].items():
        cs = ch_data.get("channel_stats") or {}
        cid = ch_data.get("channel_id") or "*(chưa gắn)*"
        cname = cs.get("title") or ch_data.get("channel_name") or "*(chưa đặt)*"
        st = ch_data.get("studio_status", "skipped")
        st_badge = "✅ Đã kết nối (4-Tab)" if st == "ok" else (f"⚠️ `{st}`" if st != "skipped" else "API-only")
        lines.append(
            f"| **{ch_key.upper()}** ({ch_data['label']}) | `{cname}` / `{cid}` | {cs.get('subscribers', '—')} | "
            f"{cs.get('total_views', '—')} | {cs.get('video_count', '—')} | {st_badge} |"
        )
    lines.append("")

    # 2. Per-Video Metrics & Delta
    lines.append("## 2. Bảng Chỉ Số 4-Tab, Đánh Giá Phát Triển & Biến Động Trong Ngày")
    lines.append("")
    lines.append("| Kênh | Video / Tập | Tuổi | Imp (Δ) | CTR | Views (Δ) / Unique | AVD (Tổng / Retention) | Browse / Sug % | Mobile / JP % | Đánh giá phát triển | Cờ Đỏ / Ghi chú |")
    lines.append("| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- | :--- |")

    sunday_eligible: list[tuple[str, dict[str, Any]]] = []
    for ch_key, ch_data in snapshot["channels"].items():
        for v in ch_data.get("videos") or []:
            vid = v["video_id"]
            pv = prev_videos.get(vid) or {}
            views = v.get("views", 0)
            dv = (views - pv["views"]) if "views" in pv and pv["views"] is not None else None
            views_s = f"**{views}**" + (f" (`+{dv}`)" if dv is not None and dv >= 0 else (f" (`{dv}`)" if dv is not None else ""))
            if v.get("unique_viewers") is not None:
                views_s += f" / `{v['unique_viewers']}u`"

            imp = v.get("impressions")
            p_imp = pv.get("impressions")
            if imp is not None:
                di = (imp - p_imp) if p_imp is not None else None
                imp_s = f"{imp}" + (f" (`+{di}`)" if di is not None and di >= 0 else "")
            else:
                imp_s = "—"

            ctr_s = f"**{v['ctr_pct']}%**" if v.get("ctr_pct") is not None else "—"
            avd_ov = f"{v['avd_fmt']} ({v['avd_pct']}%)" if v.get("avd_fmt") and v.get("avd_pct") is not None else "—"
            avd_ret = f"**{v['retention_avd_fmt']} ({v['retention_avd_pct']}%)**" if v.get("retention_avd_fmt") and v.get("retention_avd_pct") is not None else "—"
            avd_s = f"{avd_ov} / {avd_ret}" if avd_ret != "—" else avd_ov

            br_s = f"{v.get('browse_pct', '—')}% / {v.get('suggested_pct', '—')}%"
            mob_jp_s = f"{v.get('mobile_pct', '—')}% / {v.get('japan_pct', '—')}%"
            age_s = f"{v['age_hours']}h" if v.get("age_hours") is not None else "—"
            slug_or_title = v.get("episode_slug") or (v.get("title") or vid)[:28]
            growth_str = v.get("growth_status") or "—"
            flags_str = "<br>".join(v.get("red_flags") or [])
            lines.append(
                f"| **{ch_key.upper()}** | [{slug_or_title}](https://youtu.be/{vid}) (`{vid}`) | {age_s} | "
                f"{imp_s} | {ctr_s} | {views_s} | {avd_s} | {br_s} | {mob_jp_s} | {growth_str} | {flags_str} |"
            )
            if v.get("eligible_48h"):
                sunday_eligible.append((ch_key, v))
    lines.append("")

    # 3. Deep Analysis & Action Items per Video
    lines.append("## 3. Phân Tích Chuyên Sâu & Hành Động Từng Video")
    lines.append("")
    for ch_key, ch_data in snapshot["channels"].items():
        videos = ch_data.get("videos") or []
        if not videos:
            continue
        lines.append(f"### {ch_key.upper()} — {ch_data['label']}")
        for v in videos:
            vid = v["video_id"]
            lines.append(f"#### `{vid}` · {v.get('title')} (`{v.get('age_hours')}h`)")
            lines.append(f"- **Đánh giá phát triển:** {v.get('growth_status', '—')}")
            lines.append(f"- **Link Video:** https://youtu.be/{vid} · **Studio Analytics:** https://studio.youtube.com/video/{vid}/analytics/hub_overview")
            if v.get("evidence_dir"):
                lines.append(f"- **Thư mục bằng chứng (8 ảnh 4-Tab):** `{v['evidence_dir']}/{snapshot['date_vn']}/`")
            if v.get("insights"):
                lines.append("- **Ý nghĩa số liệu (Insights):**")
                for ins in v["insights"]:
                    lines.append(f"  - {ins}")
            if v.get("suggested_titles"):
                lines.append(f"- **Top nguồn Video đề xuất:** {', '.join(v['suggested_titles'][:5])}")
            if v.get("actions"):
                lines.append("- **Đề xuất kiểm tra cho video:**")
                for act in v["actions"]:
                    lines.append(f"  - [ ] {act}")
            lines.append("")

    # 4. Upload Queue & Pinned Comments Status
    lines.append("## 4. Kiểm Tra Hàng Đợi Upload & Pinned Comment")
    lines.append("")
    queued = [q for q in queue_items if q.get("status") == "queued"]
    scheduled = [q for q in queue_items if q.get("status") == "scheduled"]
    unpinned = [
        t for t in tracked_raw
        if not t.get("pinned_comment_posted") and (t.get("pinned_comment_text") or "").strip()
    ]
    lines.append(f"- **Đang chờ upload (`upload_queue.json`):** {len(queued)} video")
    for q in queued:
        lines.append(f"  - `{q['channel'].upper()}` · `{q['episode_slug']}` · Lịch: `{q['publish_at_vn']} VN`")
    lines.append(f"- **Đã lên lịch trên YouTube Studio:** {len(scheduled)} video")
    for q in scheduled:
        lines.append(f"  - `{q['channel'].upper()}` · `{q['episode_slug']}` · `{q.get('video_id','')}` · Lịch: `{q['publish_at_vn']} VN`")
    lines.append(f"- **Video chưa ghim Pinned Comment:** {len(unpinned)} video")
    for u in unpinned:
        lines.append(f"  - `{u['channel'].upper()}` · `{u['video_id']}` (`{u.get('episode_slug','')}`)")
    lines.append("")

    # 5. Sunday Review Section
    if is_sunday:
        lines.append("## 5. Tổng kết Chủ nhật cho nhóm video đã đăng ít nhất 48 giờ")
        lines.append("")
        if not sunday_eligible:
            lines.append("*(Chưa có video nào đạt đủ ≥ 48 giờ tính đến thời điểm báo cáo.)*")
        else:
            for ch_key, v in sunday_eligible:
                lines.append(f"### {ch_key.upper()} — `{v['video_id']}` ({v.get('age_hours')}h)")
                lines.append(f"- **Tiêu đề:** {v.get('title')}")
                lines.append(
                    f"- **Số liệu:** Imp `{v.get('impressions', '—')}` · CTR `{v.get('ctr_pct', '—')}%` · "
                    f"Views `{v.get('views', 0)}` · AVD `{v.get('retention_avd_fmt') or v.get('avd_fmt', '—')} "
                    f"({v.get('retention_avd_pct') or v.get('avd_pct', '—')}%)` · "
                    f"Browse `{v.get('browse_pct', '—')}%` · JP `{v.get('japan_pct', '—')}%`"
                )
                for act in v.get("actions") or []:
                    lines.append(f"- **Action Tuần Tới:** {act}")
                lines.append("")

    return "\n".join(lines).strip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily 3-channel YouTube performance tracker v2 (4-Tab + Parallel).")
    parser.add_argument("--channel", default="all", choices=["all", "ch01", "ch02", "ch03"])
    parser.add_argument("--api-only", action="store_true", help="Skip YouTube Studio browser scrape; use YouTube Data API v3 only.")
    parser.add_argument("--headless", action="store_true", help="Run Chrome headless during Studio scrape.")
    parser.add_argument("--sequential", action="store_true", help="Run channels sequentially instead of 3-channel parallel.")
    args = parser.parse_args()

    cfg = load_config()
    api_key = _get_youtube_api_key()
    if not api_key:
        print("[WARN] YOUTUBE_API_KEY not found in Windows DPAPI; public API stats will be skipped.")

    reports_dir = Path(cfg["reports_dir"])
    screenshots_dir = reports_dir / "screenshots"
    reports_dir.mkdir(parents=True, exist_ok=True)
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = reports_dir / "daily_snapshots.jsonl"

    prev_videos = _load_previous_video_snapshots(jsonl_path)
    tracked_data = _load_json(TRACKED_PATH, {"videos": []})
    tracked_raw = tracked_data.get("videos") or []
    tracked_lookup = {v["video_id"]: v for v in tracked_raw if v.get("video_id")}
    queue_data = _load_json(QUEUE_PATH, {"queue": []})
    queue_items = queue_data.get("queue") or []

    now_vn = datetime.now(VN_TZ)
    date_tag = now_vn.strftime("%Y-%m-%d")

    target_keys = list(cfg["channels"].keys()) if args.channel == "all" else [args.channel]
    snapshot: dict[str, Any] = {
        "date_vn": date_tag,
        "generated_at_vn": now_vn.isoformat(),
        "channels": {},
    }

    use_parallel = (len(target_keys) > 1) and (not args.sequential) and (not args.api_only)
    if use_parallel:
        print(f"[PARALLEL] Running {len(target_keys)} channels concurrently across dedicated CDP ports (9221/9222/9223)...")
        results_map: dict[str, dict[str, Any]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(target_keys)) as pool:
            futs = {
                pool.submit(
                    _track_single_channel,
                    ch_key,
                    cfg["channels"][ch_key],
                    tracked_raw,
                    tracked_lookup,
                    api_key,
                    cfg,
                    screenshots_dir,
                    date_tag,
                    prev_videos=prev_videos,
                    api_only=args.api_only,
                    headless=args.headless,
                ): ch_key
                for ch_key in target_keys
            }
            for fut in concurrent.futures.as_completed(futs):
                k, ch_res = fut.result()
                results_map[k] = ch_res
        for k in target_keys:
            snapshot["channels"][k] = results_map[k]
    else:
        for ch_key in target_keys:
            k, ch_res = _track_single_channel(
                ch_key,
                cfg["channels"][ch_key],
                tracked_raw,
                tracked_lookup,
                api_key,
                cfg,
                screenshots_dir,
                date_tag,
                prev_videos=prev_videos,
                api_only=args.api_only,
                headless=args.headless,
            )
            snapshot["channels"][k] = ch_res

    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(snapshot, ensure_ascii=False) + "\n")

    report_md = render_daily_markdown(snapshot, prev_videos, queue_items, tracked_raw)
    report_path = reports_dir / f"daily-{date_tag}.md"
    report_path.write_text(report_md, encoding="utf-8")

    print(f"\n[DONE] Snapshot appended -> {jsonl_path}")
    print(f"[DONE] Daily report saved -> {report_path}")


if __name__ == "__main__":
    main()

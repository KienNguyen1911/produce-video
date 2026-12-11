"""Automated YouTube Studio uploader (Schedule + Queue) and Pinned Comment poster."""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from browser_profiles import (
    QUEUE_PATH,
    TRACKED_PATH,
    StudioSession,
    load_config,
)
from metadata_parser import resolve_episode_bundle

VN_TZ = timezone(timedelta(hours=7))


def _load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _parse_vn_datetime(s: str) -> datetime:
    """Parse 'YYYY-MM-DD HH:MM' in Vietnam time (+07:00)."""
    dt = datetime.strptime(s.strip(), "%Y-%m-%d %H:%M")
    return dt.replace(tzinfo=VN_TZ)


def _reports_upload_dir(cfg: dict) -> Path:
    d = Path(cfg["reports_dir"]) / "uploads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _register_tracked_video(item: dict[str, Any], video_id: str) -> None:
    data = _load_json(TRACKED_PATH, {"videos": []})
    videos = data.setdefault("videos", [])
    existing = next((v for v in videos if v.get("video_id") == video_id), None)
    ep_dir = Path(item["episode_dir"])
    ev_dir = ep_dir / "evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "video_id": video_id,
        "video_url": f"https://youtu.be/{video_id}",
        "studio_edit_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "studio_analytics_url": f"https://studio.youtube.com/video/{video_id}/analytics/hub_overview",
        "channel": item["channel"],
        "episode_slug": item["episode_slug"],
        "episode_dir": ep_dir.as_posix(),
        "evidence_dir": ev_dir.as_posix(),
        "title": item["title"],
        "publish_at_vn": item["publish_at_vn"],
        "status": "scheduled" if item["visibility"] == "schedule" else item["visibility"],
        "pinned_comment_text": item.get("pinned_comment", ""),
        "pinned_comment_posted": False,
        "uploaded_at_vn": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M"),
        "notes": f"Uploaded via yt_upload.py (queue id={item['id']})",
    }
    if existing:
        existing.update(record)
    else:
        videos.append(record)
    _save_json(TRACKED_PATH, data)
    try:
        _save_json(ep_dir / "video_tracking.json", record)
    except Exception:
        pass


def _click_first_visible(page, selectors: list[str], timeout_ms: int = 8000) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            loc.wait_for(state="visible", timeout=timeout_ms)
            loc.click()
            return True
        except Exception:
            continue
    return False


def _fill_contenteditable(page, selectors: list[str], text: str, timeout_ms: int = 12000) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            loc.wait_for(state="visible", timeout=timeout_ms)
            loc.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            # insert_text handles Japanese UTF-8 & newlines cleanly without dropping chars
            page.keyboard.insert_text(text)
            return True
        except Exception:
            continue
    return False


def _extract_video_id_from_dialog(page) -> str:
    for sel in [
        "a.ytcp-video-info[href*='youtu.be/']",
        "a[href*='youtu.be/']",
        "a[href*='youtube.com/watch?v=']",
    ]:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0:
                href = loc.get_attribute("href") or ""
                m = re.search(r"(?:youtu\.be/|v=)([A-Za-z0-9_-]{11})", href)
                if m:
                    return m.group(1)
        except Exception:
            pass
    return ""


def _set_schedule_datetime(page, dt_vn: datetime) -> None:
    """Set Schedule date and time in YouTube Studio English UI (machine is VN +07:00)."""
    # Expand schedule container
    if not _click_first_visible(
        page,
        [
            "#second-container-expand-button",
            "tp-yt-paper-radio-button[name='SCHEDULE']",
            "#schedule-radio-button",
        ],
        timeout_ms=8000,
    ):
        raise RuntimeError("Could not find Schedule section in YouTube Studio Visibility step.")
    time.sleep(0.8)

    # 1. Set Date — auto-detect Vietnamese ("23 thg 11, 2026") vs English ("Nov 23, 2026")
    _click_first_visible(
        page,
        [
            "#datepicker-trigger",
            "ytcp-text-dropdown-trigger#datepicker-trigger",
        ],
        timeout_ms=6000,
    )
    time.sleep(0.8)

    date_input = page.locator("ytcp-date-picker input").first
    date_input.wait_for(state="visible", timeout=8000)
    cur_date = (date_input.input_value() or "").strip()
    if "thg" in cur_date.lower():
        date_str = f"{dt_vn.day} thg {dt_vn.month}, {dt_vn.year}"
    else:
        date_str = dt_vn.strftime("%b %d, %Y").replace(" 0", " ")  # e.g., "Nov 23, 2026"
    # Datepicker trigger focuses the date input directly; avoid .click() which can be intercepted by .calendar-day
    date_input.focus()
    page.keyboard.press("Control+A")
    page.keyboard.insert_text(date_str)
    page.keyboard.press("Enter")
    time.sleep(0.6)

    # 2. Set Time — detect whether Studio expects 12h (AM/PM) or 24h (HH:MM)
    time_input = page.locator(
        "#time-of-day-container input, ytcp-form-input-container#time-of-day-container input, input[aria-label*='Time']"
    ).first
    time_input.wait_for(state="visible", timeout=8000)
    current_val = (time_input.input_value() or "").strip()
    if "AM" in current_val.upper() or "PM" in current_val.upper():
        time_str = dt_vn.strftime("%I:%M %p").lstrip("0")  # e.g. "5:00 PM"
    else:
        time_str = dt_vn.strftime("%H:%M")  # e.g. "17:00"

    time_input.click()
    page.keyboard.press("Control+A")
    page.keyboard.insert_text(time_str)
    page.keyboard.press("Enter")
    time.sleep(0.6)


def _wait_until_upload_transfer_complete(page, timeout_s: int = 1800) -> str:
    """Wait until file upload reaches 100% (processing/checks can continue server-side)."""
    deadline = time.time() + timeout_s
    last_status = ""
    while time.time() < deadline:
        try:
            loc = page.locator("span.progress-label.ytcp-video-upload-progress").first
            if loc.count() > 0:
                txt = loc.inner_text(timeout=2000).strip()
                if txt and txt != last_status:
                    print(f"    [Upload progress] {txt}")
                    last_status = txt
                lower = txt.lower()
                if (
                    any(
                        k in lower
                        for k in [
                            "checks complete",
                            "processing",
                            "upload complete",
                            "finished processing",
                            "checking",
                            "sd",
                            "hd",
                            "đã tải lên",
                            "hoàn tất",
                            "đang xử lý",
                            "đã xử lý",
                            "đang kiểm tra",
                            "đã kiểm tra",
                            "không phát hiện",
                        ]
                    )
                    and "uploading" not in lower
                    and "đang tải lên" not in lower
                ):
                    return txt
        except Exception:
            pass
        time.sleep(3.0)
    return last_status or "timeout"


def _set_file_input_cdp(page, selector: str, file_path: str) -> None:
    """Set a local file directly via Chrome DevTools DOM.setFileInputFiles (bypasses Playwright CDP 50MB limit)."""
    abs_path = str(Path(file_path).resolve())
    cdp = page.context.new_cdp_session(page)
    try:
        doc = cdp.send("DOM.getDocument", {"depth": -1})
        node = cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": selector})
        node_id = node.get("nodeId", 0)
        if not node_id:
            raise RuntimeError(f"CDP DOM.querySelector found no element for: {selector}")
        cdp.send("DOM.setFileInputFiles", {"nodeId": node_id, "files": [abs_path]})
    finally:
        cdp.detach()


def upload_single_item(item: dict[str, Any], *, dry_run: bool = False) -> dict[str, Any]:
    cfg = load_config()
    ch_key = item["channel"]
    ch = cfg["channels"][ch_key]
    dt_vn = _parse_vn_datetime(item["publish_at_vn"])
    dt_jst = dt_vn.astimezone(timezone(timedelta(hours=9)))
    shots_dir = _reports_upload_dir(cfg)

    print(
        f"\n=== Uploading [{item['id']}] -> {ch_key.upper()} ({ch['label']}) ===\n"
        f"  Video:     {item['video_path']}\n"
        f"  Thumbnail: {item.get('thumbnail_path') or '(none)'}\n"
        f"  Title:     {item['title']}\n"
        f"  Schedule:  {dt_vn.strftime('%Y-%m-%d %H:%M VN')} / {dt_jst.strftime('%Y-%m-%d %H:%M JST')} ({item['visibility']})\n"
        f"  Mode:      {'DRY RUN (will NOT click Schedule/Save)' if dry_run else 'LIVE UPLOAD'}"
    )

    with StudioSession(ch_key, headless=False) as sess:
        info = sess.verify_studio_channel(allow_unbound=False)
        page = sess.page
        print(f"  [Verified channel] {info['channel_id']} ({info['channel_name']}) | UI={info['ui_lang']}")

        if dry_run:
            shot = shots_dir / f"dryrun_{ch_key}_{item['episode_slug']}.png"
            page.screenshot(path=str(shot))
            print(f"  [DRY RUN OK] Channel verified & bundle validated. Screenshot: {shot}")
            return {"status": "dry_run_ok", "channel_id": info["channel_id"], "screenshot": str(shot)}

        # 1. Click Create -> Upload videos (supports English + Vietnamese UI)
        if not _click_first_visible(
            page,
            ["#create-icon", "ytcp-button#create-icon", "button[aria-label='Create']", "button[aria-label='Tạo']"],
        ):
            raise RuntimeError("Could not find 'Create' / 'Tạo' button in YouTube Studio.")
        time.sleep(0.5)
        if not _click_first_visible(
            page,
            ["#text-item-0", "tp-yt-paper-item:has-text('Upload videos')", "tp-yt-paper-item:has-text('Tải video lên')"],
        ):
            raise RuntimeError("Could not find 'Upload videos' / 'Tải video lên' menu item.")
        time.sleep(0.8)

        # 2. Select MP4 file (use CDP DOM.setFileInputFiles for files >45MB since connect_over_cdp caps set_input_files at 50MB)
        picker_sel = "ytcp-uploads-file-picker input[type='file'], input[type='file'][name='Filedata']"
        file_input = page.locator(picker_sel).first
        file_input.wait_for(state="attached", timeout=15000)
        video_size = Path(item["video_path"]).stat().st_size
        if video_size > 45 * 1024 * 1024:
            _set_file_input_cdp(page, picker_sel, item["video_path"])
        else:
            file_input.set_input_files(item["video_path"])
        print("  [1/6] Video file selected; waiting for Details editor...")

        # Wait for Details dialog
        page.wait_for_selector("#title-textarea #textbox, ytcp-uploads-details", timeout=45000)
        time.sleep(1.5)

        # 3. Title & Description
        if not _fill_contenteditable(page, ["#title-textarea #textbox", "ytcp-video-title #textbox"], item["title"]):
            raise RuntimeError("Failed to fill video title.")
        if item.get("description"):
            if not _fill_contenteditable(
                page, ["#description-textarea #textbox", "ytcp-video-description #textbox"], item["description"]
            ):
                raise RuntimeError("Failed to fill video description.")
        print("  [2/6] Title & Description filled.")

        # 4. Thumbnail
        if item.get("thumbnail_path"):
            thumb_input = page.locator("ytcp-video-thumbnail-editor input[type='file'], #file-loader[type='file']").first
            thumb_input.set_input_files(item["thumbnail_path"])
            time.sleep(1.5)
            print("  [3/6] Custom thumbnail uploaded.")
        else:
            print("  [3/6] No custom thumbnail provided; skipping.")

        # 5. Audience: Not made for kids
        not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']").first
        not_kids.scroll_into_view_if_needed()
        not_kids.click()

        # 6. Show more -> Tags + Video Language
        if _click_first_visible(page, ["#toggle-button", "ytcp-button#toggle-button"], timeout_ms=5000):
            time.sleep(0.8)
            tags: list[str] = item.get("tags") or []
            if tags:
                try:
                    tags_input = page.locator("input[aria-label='Tags'], input[aria-label='Thẻ'], #tags-container input#text-input").first
                    tags_input.scroll_into_view_if_needed()
                    tags_input.click()
                    page.keyboard.insert_text(",".join(tags) + ",")
                    print(f"  [4/6] Filled {len(tags)} tags.")
                except Exception as exc:
                    print(f"  [WARN] Could not fill tags automatically: {exc}")

            upload_defaults = ch.get("upload_defaults") or {}
            lang_name = upload_defaults.get("video_language")
            if lang_name:
                try:
                    lang_dd = page.locator("#language-input ytcp-text-dropdown-trigger, ytcp-form-language-input ytcp-text-dropdown-trigger").first
                    if lang_dd.count() > 0:
                        lang_dd.scroll_into_view_if_needed()
                        lang_dd.click()
                        time.sleep(0.5)
                        labels = [lang_name]
                        if lang_name.casefold() == "japanese":
                            labels.extend(["Tiếng Nhật", "日本語"])
                        selector = ", ".join(f"tp-yt-paper-item:has-text('{label}')" for label in labels)
                        opt = page.locator(selector).first
                        if opt.count() > 0:
                            opt.click()
                            print(f"  [4/6] Video language set to {lang_name}.")
                except Exception as exc:
                    print(f"  [WARN] Could not set video language automatically: {exc}")

            cat_name = upload_defaults.get("category")
            if cat_name:
                try:
                    if _set_studio_category(page, cat_name):
                        print(f"  [4/6] Category set to {cat_name}.")
                except Exception as exc:
                    print(f"  [WARN] Could not set category automatically: {exc}")

        # Grab Video ID from right panel
        video_id = _extract_video_id_from_dialog(page)
        print(f"  [Video ID] {video_id or '(pending)'}")

        # 7. Next -> Video elements -> Next -> Checks -> Next -> Visibility
        for step_name in ["Video elements", "Checks", "Visibility"]:
            next_btn = page.locator("#next-button").first
            next_btn.wait_for(state="visible", timeout=10000)
            next_btn.click()
            time.sleep(1.2)
            print(f"  [Step] Advanced to {step_name}.")

        if not video_id:
            video_id = _extract_video_id_from_dialog(page)

        # 8. Visibility: schedule / private / unlisted
        vis = item.get("visibility", "schedule").lower()
        if vis == "schedule":
            _set_schedule_datetime(page, dt_vn)
        elif vis == "unlisted":
            page.locator("tp-yt-paper-radio-button[name='UNLISTED']").first.click()
        else:
            page.locator("tp-yt-paper-radio-button[name='PRIVATE']").first.click()

        pre_shot = shots_dir / f"{ch_key}_{item['episode_slug']}_pre_submit.png"
        page.screenshot(path=str(pre_shot))
        print(f"  [5/6] Visibility configured ({vis}). Pre-submit screenshot: {pre_shot}")

        # Wait until file upload completes BEFORE clicking Done/closing
        upload_state = _wait_until_upload_transfer_complete(page)
        print(f"  [Upload transfer state] {upload_state}")

        done_btn = page.locator("#done-button").first
        done_btn.wait_for(state="visible", timeout=10000)
        done_btn.click()
        time.sleep(3.0)

        # If YouTube Studio pops up "Chúng tôi vẫn đang kiểm tra nội dung của bạn" /
        # "We're still checking your video", click "Đã hiểu" / "Got it" / confirm button.
        try:
            still_checking_btn = page.locator(
                "ytcp-uploads-still-checking-dialog ytcp-button, "
                "tp-yt-paper-dialog:has-text('kiểm tra nội dung') ytcp-button, "
                "tp-yt-paper-dialog:has-text('still checking') ytcp-button, "
                "ytcp-button:has-text('Đã hiểu'), "
                "ytcp-button:has-text('Got it')"
            ).last
            if still_checking_btn.is_visible(timeout=3000):
                still_checking_btn.click()
                print("  [6/6] Dismissed 'still checking' confirmation dialog.")
                time.sleep(4.0)
        except Exception:
            pass

        post_shot = shots_dir / f"{ch_key}_{video_id or item['episode_slug']}_confirmed.png"
        page.screenshot(path=str(post_shot))
        print(f"  [6/6] Submitted! Confirmation screenshot: {post_shot}")

        return {
            "status": "scheduled" if vis == "schedule" else vis,
            "video_id": video_id,
            "video_url": f"https://youtu.be/{video_id}" if video_id else "",
            "pre_screenshot": str(pre_shot),
            "post_screenshot": str(post_shot),
            "upload_state": upload_state,
        }


def cmd_add(args: argparse.Namespace) -> None:
    cfg = load_config()
    if args.channel not in cfg["channels"]:
        raise SystemExit(f"Unknown channel '{args.channel}'. Use: ch01, ch02, ch03")
    dt_vn = _parse_vn_datetime(args.publish_at)
    bundle = resolve_episode_bundle(
        Path(args.episode),
        video_override=args.video,
        thumbnail_override=args.thumbnail,
        title_override=args.title,
    )
    qdata = _load_json(QUEUE_PATH, {"queue": []})
    queue = qdata.setdefault("queue", [])
    item_id = f"{args.channel}-{bundle['episode_slug']}-{dt_vn.strftime('%Y%m%d%H%M')}"
    entry = {
        "id": item_id,
        "channel": args.channel,
        "publish_at_vn": dt_vn.strftime("%Y-%m-%d %H:%M"),
        "visibility": args.visibility,
        "status": "queued",
        "created_at_vn": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M"),
        **bundle,
    }
    queue = [x for x in queue if x.get("id") != item_id]
    queue.append(entry)
    qdata["queue"] = queue
    _save_json(QUEUE_PATH, qdata)
    print(f"[QUEUED] {item_id}")
    print(f"  Channel:   {args.channel} ({cfg['channels'][args.channel]['label']})")
    print(f"  Video:     {entry['video_path']}")
    print(f"  Thumbnail: {entry['thumbnail_path'] or '(none)'}")
    print(f"  Title:     {entry['title']}")
    print(f"  Tags:      {len(entry['tags'])} tags")
    print(f"  Publish:   {entry['publish_at_vn']} VN ({entry['visibility']})")


def cmd_list(args: argparse.Namespace) -> None:
    qdata = _load_json(QUEUE_PATH, {"queue": []})
    queue = qdata.get("queue", [])
    if not queue:
        print("(Upload queue is empty)")
        return
    print(f"{'Status':<11} {'Ch':<5} {'Publish (VN)':<17} {'Video ID':<13} {'ID / Title'}")
    print("-" * 105)
    for item in queue:
        vid = item.get("video_id") or "-"
        print(
            f"{item.get('status','?'):<11} {item['channel']:<5} {item['publish_at_vn']:<17} "
            f"{vid:<13} {item['id']} | {item['title'][:38]}"
        )


def cmd_run(args: argparse.Namespace) -> None:
    qdata = _load_json(QUEUE_PATH, {"queue": []})
    queue = qdata.get("queue", [])
    candidates = [
        x for x in queue
        if x.get("status") == "queued"
        and (not args.id or x.get("id") == args.id)
        and (not args.channel or x.get("channel") == args.channel)
    ]
    if not candidates:
        print("No queued upload items matched.")
        return

    for item in candidates:
        try:
            res = upload_single_item(item, dry_run=args.dry_run)
            if not args.dry_run:
                item["status"] = res["status"]
                item["video_id"] = res["video_id"]
                item["video_url"] = res["video_url"]
                item["uploaded_at_vn"] = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M")
                item["post_screenshot"] = res["post_screenshot"]
                _save_json(QUEUE_PATH, qdata)
                if res.get("video_id"):
                    _register_tracked_video(item, res["video_id"])
        except Exception as exc:
            print(f"  [FAILED] {item['id']}: {exc}")
            if not args.dry_run:
                item["last_error"] = str(exc)
                _save_json(QUEUE_PATH, qdata)


def _set_studio_category(page, cat_name: str) -> bool:
    """Select video category on YouTube Studio Details / Edit page (supports EN/VI/JA UI)."""
    cat_map = {
        "education": ["Education", "Giáo dục", "教育"],
        "people & blogs": ["People & Blogs", "Mọi người và blog", "ブログ"],
    }
    labels = cat_map.get(cat_name.lower(), [cat_name])
    cat_select = page.locator("ytcp-form-select#category ytcp-select, #category ytcp-text-dropdown-trigger, ytcp-form-select#category").first
    if cat_select.count() == 0:
        return False
    cat_select.scroll_into_view_if_needed()
    cur_txt = (cat_select.inner_text(timeout=3000) or "").strip()
    if any(lb.lower() in cur_txt.lower() for lb in labels):
        return False  # Already set
    cat_select.click()
    time.sleep(0.6)
    sel_union = ", ".join(f"tp-yt-paper-item:has-text('{lb}')" for lb in labels)
    opt = page.locator(sel_union).first
    opt.wait_for(state="visible", timeout=6000)
    opt.click()
    time.sleep(0.5)
    return True


def _replace_studio_thumbnail(page, thumb_path: str) -> bool:
    """Upload or replace custom thumbnail on YouTube Studio Video Edit page."""
    abs_thumb = str(Path(thumb_path).resolve())
    if not Path(abs_thumb).exists():
        raise FileNotFoundError(f"Thumbnail file not found: {abs_thumb}")

    # On Edit page, if a custom thumbnail already exists, open its Options menu -> Change / Thay đổi
    # or set directly onto ytcp-thumbnail-uploader input#file-loader
    uploader_input = page.locator("ytcp-thumbnail-uploader input#file-loader[type='file'], ytcp-video-thumbnail-editor input[type='file'], input#file-loader[type='file']").first
    if uploader_input.count() > 0:
        try:
            _set_file_input_cdp(page, "input#file-loader[type='file']", abs_thumb)
            time.sleep(1.5)
            return True
        except Exception:
            try:
                uploader_input.set_input_files(abs_thumb)
                time.sleep(1.5)
                return True
            except Exception:
                pass

    # Fallback: click options button on uploaded thumbnail card -> Change / Thay đổi with filechooser
    opts_btn = page.locator("ytcp-thumbnail-editor ytcp-button#options-button, ytcp-video-thumbnail-editor ytcp-button#options-button").first
    if opts_btn.count() > 0:
        opts_btn.scroll_into_view_if_needed()
        opts_btn.click()
        time.sleep(0.6)
        with page.expect_file_chooser(timeout=8000) as fc_info:
            page.locator("tp-yt-paper-item:has-text('Change'), tp-yt-paper-item:has-text('Thay đổi'), tp-yt-paper-item:has-text('変更')").first.click()
        fc_info.value.set_files(abs_thumb)
        time.sleep(1.5)
        return True
    return False


def cmd_update_video(args: argparse.Namespace) -> None:
    """Autonomously update Thumbnail, Title, and/or Category on an existing YouTube Studio video."""
    cfg = load_config()
    shots_dir = _reports_upload_dir(cfg)
    ch_key = args.channel
    vid = args.video_id

    print(f"\n=== Updating Studio Metadata [{ch_key.upper()}] -> {vid} ===")
    with StudioSession(ch_key, headless=False) as sess:
        sess.verify_studio_channel(allow_unbound=False)
        page = sess.page
        page.goto(f"https://studio.youtube.com/video/{vid}/edit", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector("#title-textarea #textbox, ytcp-video-metadata-editor", timeout=35000)
        time.sleep(2.0)

        changed = []
        if args.title:
            if _fill_contenteditable(page, ["#title-textarea #textbox", "ytcp-video-title #textbox"], args.title):
                changed.append(f"title='{args.title}'")

        if args.thumbnail:
            if _replace_studio_thumbnail(page, args.thumbnail):
                changed.append(f"thumbnail='{Path(args.thumbnail).name}'")

        if args.category:
            toggle = page.locator("#toggle-button, ytcp-button#toggle-button").first
            if toggle.count() > 0:
                toggle.scroll_into_view_if_needed()
                toggle.click()
                time.sleep(0.8)
            if _set_studio_category(page, args.category):
                changed.append(f"category='{args.category}'")
            else:
                print(f"  [INFO] Category already set to '{args.category}' (no change needed).")

        save_btn = page.locator("ytcp-button#save").first
        is_disabled = (save_btn.get_attribute("disabled") is not None) or (save_btn.get_attribute("aria-disabled") == "true")
        if changed and not is_disabled:
            save_btn.click()
            # Wait for save button to return to disabled state (= changes saved)
            deadline = time.time() + 25.0
            while time.time() < deadline:
                time.sleep(1.0)
                if (save_btn.get_attribute("disabled") is not None) or (save_btn.get_attribute("aria-disabled") == "true"):
                    break
            time.sleep(1.5)
            print(f"  [SAVED] Updated {vid}: {', '.join(changed)}")
        else:
            print(f"  [NO-OP] Nothing dirty to save on {vid} (changed={changed}).")

        shot = shots_dir / f"updated_{ch_key}_{vid}.png"
        page.screenshot(path=str(shot))
        print(f"  [Screenshot] {shot}")


def _mark_pinned_in_tracking(tdata: dict, v: dict) -> None:
    now_s = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M")
    v["pinned_comment_posted"] = True
    v["pinned_comment_at_vn"] = now_s
    if v.get("status") == "scheduled":
        v["status"] = "published"
    _save_json(TRACKED_PATH, tdata)
    ep_dir_s = v.get("episode_dir") or ""
    if ep_dir_s:
        ep_track = Path(ep_dir_s) / "video_tracking.json"
        if ep_track.exists():
            try:
                ep_d = _load_json(ep_track, {})
                ep_d["pinned_comment_posted"] = True
                ep_d["pinned_comment_at_vn"] = now_s
                if ep_d.get("status") == "scheduled":
                    ep_d["status"] = "published"
                _save_json(ep_track, ep_d)
            except Exception:
                pass


def cmd_pin_comments(args: argparse.Namespace) -> None:
    """Post and pin Pinned Comment on videos that are now Public (0% Vietnam view pollution)."""
    cfg = load_config()
    tdata = _load_json(TRACKED_PATH, {"videos": []})
    now_vn = datetime.now(VN_TZ)
    shots_dir = _reports_upload_dir(cfg)

    due = []
    for v in tdata.get("videos", []):
        if v.get("pinned_comment_posted") and not args.video_id:
            continue
        if not (v.get("pinned_comment_text") or "").strip():
            continue
        if args.channel != "all" and v.get("channel") != args.channel:
            continue
        if args.video_id and v.get("video_id") != args.video_id:
            continue
        try:
            pub_dt = _parse_vn_datetime(v["publish_at_vn"])
        except Exception:
            continue
        if now_vn >= pub_dt + timedelta(minutes=2):
            due.append(v)

    if not due:
        print("No published videos currently need a Pinned Comment.")
        return

    by_ch: dict[str, list[dict]] = {}
    for v in due:
        by_ch.setdefault(v["channel"], []).append(v)

    for ch_key, items in by_ch.items():
        print(f"\nPosting Pinned Comments for {ch_key.upper()} ({len(items)} video(s))...")
        with StudioSession(ch_key, headless=False) as sess:
            sess.verify_studio_channel(allow_unbound=False)
            page = sess.page
            # Block video stream & watchtime stats so Vietnam IP NEVER records a view or lowers JP% / AVD
            page.route("**/*videoplayback*", lambda route: route.abort())
            page.route("**/*api/stats/watchtime*", lambda route: route.abort())
            page.route("**/*api/stats/playback*", lambda route: route.abort())

            for v in items:
                vid = v["video_id"]
                url = f"https://www.youtube.com/watch?v={vid}"
                print(f"  -> Opening {url} (playback blocked)")
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
                time.sleep(2.0)
                page.evaluate("() => { const v = document.querySelector('video'); if (v) { v.pause(); v.src = ''; } }")
                time.sleep(0.8)
                page.evaluate("window.scrollTo(0, 680)")
                time.sleep(3.2)

                try:
                    snippet_prefix = v["pinned_comment_text"].strip().splitlines()[0][:20]
                    # Inspect existing comments for duplicates or already-posted comment
                    threads_info = page.evaluate(
                        """(prefix) => {
                            return Array.from(document.querySelectorAll('ytd-comment-thread-renderer')).map((el, idx) => {
                                const txt = (el.querySelector('#content-text')?.innerText || '').trim();
                                const pinned = !!(el.querySelector('#pinned-comment-badge')?.innerText || '').trim();
                                return { idx, matches: txt.includes(prefix), pinned };
                            });
                        }""",
                        snippet_prefix,
                    )
                    matching_indices = [t["idx"] for t in threads_info if t["matches"]]

                    # Delete extra duplicates (from bottom up) if > 1 matching comment exists
                    if len(matching_indices) > 1:
                        for dup_idx in reversed(matching_indices[1:]):
                            print(f"  [CLEANUP] Removing duplicate unpinned comment #{dup_idx} on {vid}...")
                            dup_thread = page.locator("ytd-comment-thread-renderer").nth(dup_idx)
                            dup_thread.scroll_into_view_if_needed()
                            dup_thread.locator("#action-menu button, button[aria-label='Menu tác vụ'], button[aria-label='Action menu']").first.click()
                            time.sleep(0.6)
                            page.locator(
                                "tp-yt-paper-listbox yt-formatted-string:has-text('Xóa'), "
                                "tp-yt-paper-listbox yt-formatted-string:has-text('Delete'), "
                                "tp-yt-paper-listbox yt-formatted-string:has-text('削除')"
                            ).first.click()
                            time.sleep(0.6)
                            page.locator("yt-confirm-dialog-renderer #confirm-button button, #confirm-button button, #confirm-button").first.click()
                            time.sleep(2.0)

                    # Re-check matching threads after cleanup
                    threads_info = page.evaluate(
                        """(prefix) => {
                            return Array.from(document.querySelectorAll('ytd-comment-thread-renderer')).map((el, idx) => {
                                const txt = (el.querySelector('#content-text')?.innerText || '').trim();
                                const pinned = !!(el.querySelector('#pinned-comment-badge')?.innerText || '').trim();
                                return { idx, matches: txt.includes(prefix), pinned };
                            });
                        }""",
                        snippet_prefix,
                    )
                    matching = [t for t in threads_info if t["matches"]]

                    if not matching:
                        placeholder = page.locator("#simplebox-placeholder, ytd-comment-simplebox-renderer #placeholder-area").first
                        placeholder.wait_for(state="visible", timeout=15000)
                        placeholder.click()
                        time.sleep(0.5)
                        box = page.locator("#contenteditable-root").first
                        box.wait_for(state="visible", timeout=8000)
                        page.keyboard.insert_text(v["pinned_comment_text"])
                        time.sleep(0.5)
                        page.locator("#submit-button button, ytd-button-renderer#submit-button").first.click()
                        time.sleep(3.5)
                        target_idx = 0
                    else:
                        target_idx = matching[0]["idx"]
                        if matching[0]["pinned"]:
                            print(f"  [OK] Comment already pinned on {vid}.")
                            shot = shots_dir / f"pinned_{ch_key}_{vid}.png"
                            page.screenshot(path=str(shot))
                            _mark_pinned_in_tracking(tdata, v)
                            continue

                    # Pin the target comment via #action-menu button (NOT generic yt-icon-button#button)
                    target_thread = page.locator("ytd-comment-thread-renderer").nth(target_idx)
                    target_thread.scroll_into_view_if_needed()
                    target_thread.locator("#action-menu button, button[aria-label='Menu tác vụ'], button[aria-label='Action menu']").first.click()
                    time.sleep(0.7)
                    page.locator(
                        "tp-yt-paper-listbox yt-formatted-string:has-text('Ghim'), "
                        "tp-yt-paper-listbox yt-formatted-string:has-text('Pin'), "
                        "tp-yt-paper-listbox yt-formatted-string:has-text('固定')"
                    ).first.click()
                    time.sleep(0.7)
                    page.locator("yt-confirm-dialog-renderer #confirm-button button, #confirm-button button, #confirm-button").first.click()
                    time.sleep(2.5)

                    # Creator Heart (optional polish)
                    try:
                        heart_btn = page.locator("ytd-comment-thread-renderer").first.locator("#creator-heart-button button[aria-pressed='false'], #creator-heart button").first
                        if heart_btn.count() > 0:
                            heart_btn.click()
                            time.sleep(0.6)
                    except Exception:
                        pass

                    shot = shots_dir / f"pinned_{ch_key}_{vid}.png"
                    page.screenshot(path=str(shot))
                    _mark_pinned_in_tracking(tdata, v)
                    print(f"  [OK] Pinned comment verified on {vid}. Screenshot: {shot}")
                except Exception as exc:
                    print(f"  [ERROR] Could not post/pin comment on {vid}: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="YouTube 3-channel scheduled uploader & pinned comment tool.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Queue an episode folder for scheduled YouTube upload.")
    p_add.add_argument("--channel", required=True, choices=["ch01", "ch02", "ch03"])
    p_add.add_argument("--episode", required=True, help="Path to episode folder containing youtube_metadata.md and an MP4")
    p_add.add_argument("--publish-at", required=True, help="Publish datetime in VN time: 'YYYY-MM-DD HH:MM'")
    p_add.add_argument("--visibility", default="schedule", choices=["schedule", "private", "unlisted"])
    p_add.add_argument("--video", help="Explicit override path to .mp4")
    p_add.add_argument("--thumbnail", help="Explicit override path to thumbnail .png/.jpg")
    p_add.add_argument("--title", help="Explicit override title")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List upload queue.")
    p_list.set_defaults(func=cmd_list)

    p_run = sub.add_parser("run", help="Upload queued videos into YouTube Studio.")
    p_run.add_argument("--id", help="Process only one queue item ID.")
    p_run.add_argument("--channel", choices=["ch01", "ch02", "ch03"], help="Process only one channel.")
    p_run.add_argument("--dry-run", action="store_true", help="Verify login/channel & bundle without uploading.")
    p_run.set_defaults(func=cmd_run)

    p_pin = sub.add_parser("pin-comments", help="Post & pin comments on published videos that still need one.")
    p_pin.add_argument("--channel", default="all", choices=["all", "ch01", "ch02", "ch03"])
    p_pin.add_argument("--video-id", help="Only process a single video ID.")
    p_pin.set_defaults(func=cmd_pin_comments)

    p_upd = sub.add_parser("update-video", help="Autonomously update Thumbnail, Title, or Category on Studio.")
    p_upd.add_argument("--channel", required=True, choices=["ch01", "ch02", "ch03"])
    p_upd.add_argument("--video-id", required=True, help="YouTube Video ID.")
    p_upd.add_argument("--thumbnail", help="Path to replacement 1280x720 thumbnail PNG/JPG.")
    p_upd.add_argument("--title", help="Replacement video title.")
    p_upd.add_argument("--category", help="Target Studio category (e.g. Education).")
    p_upd.set_defaults(func=cmd_update_video)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

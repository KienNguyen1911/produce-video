"""Upload CH04 Shorts through the signed-in YouTube Studio Chrome profile."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit, parse_qs

from browser_profiles import STUDIO_URL, StudioSession, load_config
from ch04_shorts_upload import (CHANNEL_ID, STATE_DIR, VIDEO_ID, UploadError, load_episode,
                               read_json, save_json, upload_lock)


SHORTS = f"{STUDIO_URL}/channel/{CHANNEL_ID}/videos/short"
VISIBILITY = {
    "public": re.compile(r"^(Public|Công khai|公開)$", re.I | re.M),
    "unlisted": re.compile(r"^(Unlisted|Không công khai|限定公開)$", re.I | re.M),
    "private": re.compile(r"^(Private|Riêng tư|非公開)$", re.I | re.M),
    "draft": re.compile(r"^(Draft|Bản nháp|下書き)$", re.I | re.M),
}
CHECKS_CLEAR = re.compile(r"No issues found|Không phát hiện (vấn đề|lỗi) nào|問題は検出されませんでした", re.I)


def studio_video_id(href: str) -> str | None:
    url = urlsplit(href)
    if url.scheme != "https":
        return None
    if url.netloc == "youtu.be":
        value = url.path.strip("/")
    elif url.netloc in ("www.youtube.com", "youtube.com") and url.path.startswith("/shorts/"):
        value = url.path.removeprefix("/shorts/")
    elif url.netloc in ("www.youtube.com", "youtube.com") and url.path == "/watch":
        value = parse_qs(url.query).get("v", [""])[0]
    else:
        return None
    return value if re.fullmatch(VIDEO_ID, value) else None


def open_inventory(page) -> None:
    page.goto(SHORTS, wait_until="domcontentloaded", timeout=45_000)
    if not page.url.startswith(SHORTS):
        raise UploadError("Studio did not open the configured channel's Shorts list.")
    page.locator("ytcp-video-section-content, ytcp-video-row, ytcp-empty-state").first.wait_for(state="attached")


def video_row(page, video_id):
    return page.locator("ytcp-video-row").filter(has=page.locator(f'a[href*="/video/{video_id}/"]'))


def observed_visibility(row, title):
    row.wait_for(state="visible", timeout=15_000)
    row.get_by_text(title, exact=True).first.wait_for(state="visible", timeout=10_000)
    # Never infer visibility from the title, description or a Publish button.
    cell = row.locator("ytcp-video-visibility-cell, .tablecell-visibility").first
    text = cell.inner_text(timeout=10_000).strip()
    for status, pattern in VISIBILITY.items():
        if pattern.search(text):
            return status
    raise UploadError(f"Unrecognized Shorts visibility: {text!r}.")


def file_input(page, picker, path: Path) -> None:
    picker.wait_for(state="attached", timeout=15_000)
    # Use the exact input found by Playwright and avoid opening a native chooser.
    if path.stat().st_size <= 5 * 1024 * 1024:
        picker.set_input_files(str(path))
        return
    session = page.context.new_cdp_session(page)
    try:
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        candidates = session.send("DOM.querySelectorAll", {"nodeId": root, "selector":
                                  "ytcp-uploads-file-picker input[type=file]"})["nodeIds"]
        if len(candidates) != 1:
            raise UploadError("Studio did not expose exactly one video picker.")
        session.send("DOM.setFileInputFiles", {"nodeId": candidates[0], "files": [str(path)]})
    finally:
        session.detach()


def dialog_id(dialog) -> str:
    candidates = dialog.locator('a[href*="youtu.be/"], a[href*="/shorts/"], a[href*="/watch?v="]')
    candidates.first.wait_for(state="attached", timeout=60_000)
    ids = {video_id for href in candidates.evaluate_all("links => links.map(a => a.href)")
           if (video_id := studio_video_id(href))}
    if len(ids) != 1:
        raise UploadError("Could not verify a unique video ID in the upload dialog.")
    return ids.pop()


def new_draft(page, episode, video, record_pending):
    for name in (episode["title"], video.stem):
        if page.locator("ytcp-video-row").get_by_text(name, exact=True).count():
            raise UploadError("A matching Shorts row already exists. Verify its ID before proceeding.")
    page.get_by_role("button", name=re.compile(r"^(Create|Tạo|作成)$", re.I)).click()
    page.get_by_text(re.compile(r"^(Upload videos|Tải video lên|動画をアップロード)$", re.I), exact=True).filter(visible=True).click()
    dialog = page.locator("ytcp-uploads-dialog")
    dialog.locator("tp-yt-paper-dialog").filter(visible=True).wait_for(state="visible", timeout=15_000)
    picker = dialog.locator("ytcp-uploads-file-picker input[type=file]")
    picker.wait_for(state="attached", timeout=15_000)
    record_pending()  # A timeout after handing off the file must never trigger a new upload.
    file_input(page, picker, video)
    return dialog, dialog_id(dialog)


def resume_draft(row, page, video_id):
    row.get_by_text(re.compile(r"^(Edit draft|Chỉnh sửa bản nháp|下書きを編集)$", re.I)).first.click()
    dialog = page.locator("ytcp-uploads-dialog")
    dialog.locator("tp-yt-paper-dialog").filter(visible=True).wait_for(state="visible", timeout=15_000)
    if dialog_id(dialog) != video_id:
        raise UploadError("The draft dialog does not match the recorded video ID.")
    return dialog


def complete_draft(page, dialog, episode, video_id, wait_seconds):
    title = dialog.locator('#title-textarea #textbox, [contenteditable=true][aria-label^="Thêm tiêu đề"]').filter(visible=True)
    desc = dialog.locator('#description-textarea #textbox, [contenteditable=true][aria-label^="Giới thiệu về video"]').filter(visible=True)
    title.fill(episode["title"])
    desc.fill(episode["description"])
    dialog.locator('[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]').click()
    if "contains_synthetic_media" in episode:
        radio = dialog.locator('[name="VIDEO_HAS_ALTERED_CONTENT_%s"]' %
                               ("YES" if episode["contains_synthetic_media"] else "NO"))
        if not radio.is_visible():
            dialog.get_by_text(re.compile(r"^(Show more|Hiện thêm|すべて表示)$", re.I), exact=True).filter(visible=True).click()
        radio.click()
        if radio.get_attribute("aria-checked") != "true":
            raise UploadError("Studio did not select the requested altered-content declaration.")
    if "thumbnail" in episode:
        file_input(page, dialog.locator('ytcp-video-thumbnail-editor input[type=file]'), episode["thumbnail"])
        # The file selection is not a guarantee of the thumbnail shown on Shorts.
    next_button = dialog.locator("#next-button")
    for _ in range(3):
        next_button.click()
    choice = dialog.locator(f'[name="{episode["visibility"].upper()}"]')
    choice.click()
    checks = dialog.get_by_text(CHECKS_CLEAR).filter(visible=True).first
    checks.wait_for(state="visible", timeout=wait_seconds * 1000)
    if choice.get_attribute("aria-checked") != "true" or dialog_id(dialog) != video_id:
        raise UploadError("Video ID or visibility changed before submit.")
    if page.url.split("?", 1)[0] != SHORTS and page.url.split("?", 1)[0] != f"{STUDIO_URL}/video/{video_id}/edit":
        raise UploadError("Unexpected Studio page before submit.")
    dialog.locator("#done-button").click()
    dialog.locator("tp-yt-paper-dialog").wait_for(state="hidden", timeout=30_000)


def upload_short(episode, video, directory, wait_seconds, resume_id=None):
    cfg = load_config()
    profile = cfg["shorts_channels"]["ch04"]
    if profile["channel_id"] != CHANNEL_ID:
        raise UploadError("CH04 Shorts profile is not bound to the expected channel.")
    cfg = {**cfg, "channels": {"ch04": profile}}
    ledger_path = directory / "uploads.json"  # Shared with the OAuth backend for deduplication.
    key = episode["episode_id"]
    with upload_lock(directory), video.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
        ledger = read_json(ledger_path) if ledger_path.exists() else {}
        entry = ledger.get(key, {})
        if entry and entry.get("sha256") != digest:
            raise UploadError(f"{key} already refers to a different MP4.")
        if any(other_key != key and other.get("sha256") == digest for other_key, other in ledger.items()):
            raise UploadError("This MP4 is already recorded under another episode ID.")
        existing_id = episode.get("existing_video_id")
        video_id = entry.get("video_id") or existing_id or resume_id
        if len({value for value in (entry.get("video_id"), existing_id, resume_id) if value}) > 1:
            raise UploadError("The supplied video ID conflicts with local state.")
        if video_id and (not re.fullmatch(VIDEO_ID, video_id) or any(
            other_key != key and other.get("video_id") == video_id for other_key, other in ledger.items()
        )):
            raise UploadError("Invalid or already-registered video ID.")
        if entry.get("session_url"):
            raise UploadError("An API upload is in progress. Resume it with ch04_shorts_upload.py.")
        if resume_id and (not entry.get("studio_pending") or existing_id):
            raise UploadError("--resume-video-id is only for an interrupted upload of the same manifest.")
        if entry.get("studio_pending") and not video_id:
            raise UploadError("Upload may already exist. Find the draft in Studio, then use --resume-video-id ID.")
        with StudioSession("ch04", config=cfg) as studio:
            studio.verify_studio_channel(allow_unbound=False)
            page = studio.page
            open_inventory(page)
            remote = None
            if video_id:
                row = video_row(page, video_id)
                if entry.get("studio_pending") and not existing_id:
                    row.wait_for(state="visible", timeout=15_000)
                    # An interrupted draft may still have the original filename as its title.
                    title = next((name for name in (episode["title"], video.stem)
                                  if row.get_by_text(name, exact=True).count()), episode["title"])
                else:
                    title = episode["title"]
                remote = observed_visibility(row, title)
                if remote == "draft" and entry.get("studio_pending") and not existing_id:
                    dialog = resume_draft(row, page, video_id)
                elif remote != episode["visibility"] or title != episode["title"]:
                    raise UploadError(f"{video_id}: Studio reports {remote}; no changes were made.")
                else:
                    dialog = None  # Already verified; do not edit or upload again.
            else:
                def pending():
                    ledger[key] = {"sha256": digest, "studio_pending": True}
                    save_json(ledger_path, ledger)

                dialog, video_id = new_draft(page, episode, video, pending)
            if dialog is not None:
                ledger[key] = {"sha256": digest, "video_id": video_id, "studio_pending": True}
                save_json(ledger_path, ledger)
                print(f"Studio draft: {video_id}", file=sys.stderr)
                complete_draft(page, dialog, episode, video_id, wait_seconds)
                open_inventory(page)
                remote = observed_visibility(video_row(page, video_id), episode["title"])
                if remote != episode["visibility"]:
                    raise UploadError(f"{video_id}: Studio did not confirm {episode['visibility']}.")
            ledger[key] = {**entry, "sha256": digest, "video_id": video_id}
            ledger[key].pop("studio_pending", None)
            save_json(ledger_path, ledger)
            return {"episode_id": key, "video_id": video_id, "visibility": remote,
                    "url": f"https://www.youtube.com/shorts/{video_id}"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=STATE_DIR)
    actions = parser.add_subparsers(dest="action", required=True)
    upload = actions.add_parser("upload", help="Upload an episode from upload.json")
    upload.add_argument("manifest", type=Path)
    upload.add_argument("--dry-run", action="store_true", help="Validate the bundle without opening Chrome")
    upload.add_argument("--wait-seconds", type=int, default=300, help="Wait for Studio checks")
    upload.add_argument("--resume-video-id", help="Recover the exact Studio draft after an interrupted upload")
    upload.add_argument("--confirm-public", action="store_true", help="Allow publishing this manifest publicly")
    args = parser.parse_args()
    try:
        episode, video, duration = load_episode(args.manifest.resolve())
        if "publish_at" in episode:
            raise UploadError("For scheduled publication, use ch04_shorts_upload.py with OAuth.")
        if args.wait_seconds < 1 or (args.resume_video_id and not re.fullmatch(VIDEO_ID, args.resume_video_id)):
            raise UploadError("Provide a positive --wait-seconds and a valid video ID if resuming.")
        if args.dry_run:
            print(json.dumps({"dry_run": True, "channel_id": CHANNEL_ID,
                              "episode_id": episode["episode_id"], "video": video.name,
                              "duration_seconds": duration, "visibility": episode["visibility"],
                              "existing_video_id": episode.get("existing_video_id")}))
            return 0
        if episode["visibility"] == "public" and not episode.get("existing_video_id") and not args.confirm_public:
            raise UploadError("Publishing a public Short requires --confirm-public.")
        from playwright.sync_api import Error as PlaywrightError

        try:
            result = upload_short(episode, video, args.state_dir.resolve(), args.wait_seconds, args.resume_video_id)
        except PlaywrightError as exc:
            raise UploadError(f"Studio interaction stopped: {str(exc).splitlines()[0]}. Check the Shorts list before retrying.") from exc
        print(json.dumps(result))
        return 0
    except (UploadError, RuntimeError, OSError, ValueError, KeyError, ImportError, subprocess.TimeoutExpired) as exc:
        print(f"Shorts upload: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

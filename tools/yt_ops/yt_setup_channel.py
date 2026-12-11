"""Automate creating/configuring a YouTube Brand Channel in Studio (name, handle, description, avatar, banner, country, not-for-kids)."""
from __future__ import annotations

import argparse
import io
import re
import sys
import time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from browser_profiles import (
    StudioSession,
    load_config,
    save_config,
)


def _click_any(page, selectors: list[str], timeout_ms: int = 8000) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            loc.wait_for(state="visible", timeout=timeout_ms)
            loc.click()
            return True
        except Exception:
            continue
    return False


def _select_channel_from_switcher(page, channel_name: str, handle: str, shots_dir: Path) -> str:
    """Ensure channel_name exists under this Google account, explicitly switch into it, and verify Studio active channel."""
    page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=45000)
    time.sleep(4.0)

    def _find_channel_item():
        for sel in [
            f"ytd-account-item-renderer:has-text('{channel_name}')",
            f"a:has-text('{channel_name}')",
            f"yt-formatted-string:has-text('{channel_name}')",
        ]:
            loc = page.locator(sel).first
            if loc.count() > 0:
                return loc
        return None

    item = _find_channel_item()
    if item is None:
        print(f"  [CREATE] Creating new Brand Channel '{channel_name}'...")
        if not _click_any(
            page,
            [
                "a:has-text('Create a channel')",
                "a:has-text('Tạo kênh')",
                "ytd-button-renderer:has-text('Create a channel')",
                "ytd-button-renderer:has-text('Tạo kênh')",
            ],
            timeout_ms=10000,
        ):
            page.goto("https://www.youtube.com/create_channel", wait_until="domcontentloaded", timeout=45000)
        time.sleep(3.0)

        name_input = page.locator(
            "input[aria-label*='Name'], input[aria-label*='Tên'], input[placeholder*='Add channel name'], "
            "input[placeholder*='Thêm tên kênh'], input[placeholder*='Tên'], ytd-channel-creation-dialog-renderer input"
        ).first
        name_input.wait_for(state="visible", timeout=15000)
        name_input.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(channel_name)
        time.sleep(0.8)

        cb = page.locator("tp-yt-paper-checkbox, input[type='checkbox']").first
        if cb.count() > 0:
            try:
                cb.click()
                time.sleep(0.5)
            except Exception:
                pass

        _click_any(
            page,
            [
                "#create-channel-button button",
                "button:has-text('Create channel')",
                "button:has-text('Tạo kênh')",
                "button:has-text('Create')",
                "button:has-text('Tạo')",
            ],
            timeout_ms=10000,
        )
        print("  [WAIT] Waiting 15s for YouTube Brand Channel provisioning...")
        time.sleep(15.0)
        page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=45000)
        time.sleep(4.0)
        item = _find_channel_item()
        if item is None:
            raise RuntimeError(f"Channel '{channel_name}' still not visible on channel_switcher.")

    print(f"  [SWITCH] Selecting '{channel_name}' on channel_switcher...")
    item.click()
    time.sleep(6.0)

    # Enter YouTube Studio and verify active channel name matches channel_name!
    page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=60000)
    deadline = time.time() + 45.0
    cid = ""
    while time.time() < deadline:
        # Dismiss welcome modal on new channels
        try:
            cont = page.locator("ytcp-button:has-text('Continue'), ytcp-button:has-text('Tiếp tục'), #dismiss-button").first
            if cont.count() > 0 and cont.is_visible():
                cont.click()
                time.sleep(1.5)
        except Exception:
            pass
        m = re.search(r"studio\.youtube\.com/channel/(UC[A-Za-z0-9_-]{20,})", page.url)
        if m:
            cid = m.group(1)
            break
        time.sleep(0.8)

    if not cid:
        raise RuntimeError(f"Could not enter YouTube Studio for '{channel_name}' (URL={page.url})")

    time.sleep(3.5)
    # Verify entity name in left navigation drawer
    active_name = ""
    for sel in ["#entity-name", "ytcp-navigation-drawer #entity-name", ".entity-name"]:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0:
                txt = loc.inner_text(timeout=3000).strip()
                if txt:
                    active_name = txt
                    break
        except Exception:
            pass

    if active_name and channel_name not in active_name:
        raise RuntimeError(
            f"SAFETY ABORT: Expected active Studio channel '{channel_name}', but Studio opened '{active_name}' ({cid})!"
        )

    print(f"  [VERIFIED STUDIO] Active Channel = '{active_name or channel_name}' ({cid})")
    return cid


def _configure_customization(
    page,
    cid: str,
    handle: str,
    description: str,
    avatar_path: Path | None,
    banner_path: Path | None,
    shots_dir: Path,
) -> None:
    """Upload Banner & Avatar, update Handle & Description on Studio Customization -> Profile."""
    url = f"https://studio.youtube.com/channel/{cid}/editing/profile"
    print(f"  [STEP] Opening Studio Customization: {url}")
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    time.sleep(5.0)

    _click_any(page, ["ytcp-button:has-text('Continue')", "ytcp-button:has-text('Tiếp tục')"], timeout_ms=2000)

    # On Studio /editing/profile, file inputs appear in order: [0]=Banner, [1]=Avatar (Profile picture), [2]=Watermark
    file_inputs = page.locator("input[type='file']")
    count = file_inputs.count()
    print(f"  [INFO] Found {count} file upload input(s) on Customization page.")

    # 1. Banner (index 0)
    if banner_path and banner_path.exists() and count >= 1:
        try:
            file_inputs.nth(0).set_input_files(str(banner_path))
            time.sleep(3.0)
            _click_any(page, ["ytcp-button#done-button", "button:has-text('Done')", "button:has-text('Xong')"], timeout_ms=8000)
            time.sleep(1.5)
            print("  [OK] Banner uploaded.")
        except Exception as exc:
            print(f"  [WARN] Banner upload failed: {exc}")

    # 2. Avatar (index 1)
    if avatar_path and avatar_path.exists() and count >= 2:
        try:
            file_inputs.nth(1).set_input_files(str(avatar_path))
            time.sleep(3.0)
            _click_any(page, ["ytcp-button#done-button", "button:has-text('Done')", "button:has-text('Xong')"], timeout_ms=8000)
            time.sleep(1.5)
            print("  [OK] Avatar uploaded.")
        except Exception as exc:
            print(f"  [WARN] Avatar upload failed: {exc}")

    # 3. Handle (@suujinoyohaku)
    if handle:
        try:
            handle_inp = page.locator("ytcp-channel-handle-input input, input[aria-label*='Handle'], input[aria-label*='Tên người dùng']").first
            if handle_inp.count() > 0:
                handle_inp.scroll_into_view_if_needed()
                handle_inp.click()
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                page.keyboard.insert_text(handle.lstrip("@"))
                time.sleep(1.8)
                print(f"  [OK] Handle set to @{handle.lstrip('@')}.")
        except Exception as exc:
            print(f"  [WARN] Handle update failed: {exc}")

    # 4. Description — inspect all textareas / contenteditable textboxes on page
    if description:
        filled = False
        for sel in [
            "#description-container textarea",
            "ytcp-channel-description-input textarea",
            "ytcp-form-input-container#description-container textarea",
            "textarea",
            "#description-container #textbox",
            "div[contenteditable='true']#textbox",
        ]:
            try:
                loc = page.locator(sel).first
                if loc.count() > 0:
                    loc.scroll_into_view_if_needed()
                    loc.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    page.keyboard.insert_text(description)
                    time.sleep(1.0)
                    filled = True
                    print(f"  [OK] Channel description filled via '{sel}'.")
                    break
            except Exception:
                continue
        if not filled:
            print("  [WARN] Could not locate Description field on Customization page.")

    page.screenshot(path=str(shots_dir / "ch02_customization_top.png"))

    # Scroll down to capture description screenshot too
    try:
        page.evaluate("() => { const el = document.querySelector('#main-container, ytcp-app, main'); if (el) el.scrollTop = 700; window.scrollTo(0, 700); }")
        time.sleep(1.0)
    except Exception:
        pass
    page.screenshot(path=str(shots_dir / "ch02_customization_desc.png"))

    # Publish changes
    if _click_any(
        page,
        ["#publish-button", "ytcp-button#publish-button", "button:has-text('Publish')", "button:has-text('Xuất bản')"],
        timeout_ms=8000,
    ):
        time.sleep(5.0)
        print("  [OK] Customization published!")
    else:
        print("  [WARN] Publish button not clickable.")


def _configure_channel_settings(
    page, cid: str, country_names: list[str], keywords: list[str], shots_dir: Path
) -> None:
    """Open Studio Settings -> Channel -> Basic info (Country + Keywords) & Advanced (Not made for kids)."""
    print("  [STEP] Opening Studio Settings...")
    if not _click_any(
        page,
        ["#settings-item", "tp-yt-paper-icon-item:has-text('Settings')", "tp-yt-paper-icon-item:has-text('Cài đặt')"],
        timeout_ms=10000,
    ):
        page.goto(f"https://studio.youtube.com/channel/{cid}", wait_until="domcontentloaded", timeout=45000)
        time.sleep(4.0)
        _click_any(
            page,
            ["#settings-item", "tp-yt-paper-icon-item:has-text('Settings')", "tp-yt-paper-icon-item:has-text('Cài đặt')"],
            timeout_ms=10000,
        )
    time.sleep(2.5)

    # Channel tab
    _click_any(
        page,
        [
            "ytcp-settings-dialog tp-yt-paper-item:has-text('Channel')",
            "ytcp-settings-dialog tp-yt-paper-item:has-text('Kênh')",
            "li:has-text('Channel')",
            "li:has-text('Kênh')",
        ],
        timeout_ms=8000,
    )
    time.sleep(1.5)

    # Country -> Japan / Nhật Bản
    try:
        country_dd = page.locator(
            "ytcp-channel-settings ytcp-text-dropdown-trigger, ytcp-settings-dialog ytcp-form-select ytcp-text-dropdown-trigger"
        ).first
        country_dd.wait_for(state="visible", timeout=8000)
        country_dd.click()
        time.sleep(0.8)
        for cname in country_names:
            opt = page.locator(f"tp-yt-paper-item:has-text('{cname}')").first
            if opt.count() > 0:
                opt.scroll_into_view_if_needed()
                opt.click()
                print(f"  [OK] Country of residence set to: {cname}")
                break
    except Exception as exc:
        print(f"  [WARN] Country setting failed: {exc}")

    # Channel keywords (insert each + Enter so YouTube converts them cleanly into chips)
    if keywords:
        try:
            kw_inp = page.locator(
                "ytcp-channel-settings ytcp-chip-bar input, ytcp-settings-dialog #tags-container input, "
                "ytcp-settings-dialog input[placeholder*='keyword'], ytcp-settings-dialog input[placeholder*='từ khóa']"
            ).first
            if kw_inp.count() > 0:
                kw_inp.click()
                for kw in keywords:
                    page.keyboard.insert_text(kw)
                    page.keyboard.press("Enter")
                    time.sleep(0.15)
                print(f"  [OK] Added {len(keywords)} channel keyword chips.")
        except Exception as exc:
            print(f"  [WARN] Channel keywords step failed: {exc}")

    page.screenshot(path=str(shots_dir / "ch02_settings_basic.png"))

    # Advanced settings -> Not made for kids
    if _click_any(
        page,
        [
            "ytcp-settings-dialog tp-yt-paper-tab:has-text('Advanced settings')",
            "ytcp-settings-dialog tp-yt-paper-tab:has-text('Cài đặt nâng cao')",
        ],
        timeout_ms=8000,
    ):
        time.sleep(1.5)
        try:
            not_kids = page.locator(
                "tp-yt-paper-radio-button[name='MFK_NONE'], tp-yt-paper-radio-button[name='NOT_MADE_FOR_KIDS'], "
                "tp-yt-paper-radio-button:has-text('not made for kids'), tp-yt-paper-radio-button:has-text('không dành cho trẻ em')"
            ).first
            not_kids.scroll_into_view_if_needed()
            not_kids.click()
            time.sleep(0.8)
            print("  [OK] Audience set to: NOT made for kids.")
        except Exception as exc:
            print(f"  [WARN] Audience not-for-kids step failed: {exc}")

    page.screenshot(path=str(shots_dir / "ch02_settings_audience.png"))

    # Save
    if _click_any(
        page,
        [
            "ytcp-settings-dialog #save-button",
            "ytcp-button#save-button",
            "ytcp-settings-dialog button:has-text('Save')",
            "ytcp-settings-dialog button:has-text('Lưu')",
        ],
        timeout_ms=8000,
    ):
        time.sleep(3.5)
        print("  [OK] Channel settings saved!")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create & configure a YouTube Brand Channel cleanly.")
    parser.add_argument("--channel", required=True, choices=["ch01", "ch02", "ch03"])
    parser.add_argument("--name", required=True)
    parser.add_argument("--handle", default="")
    parser.add_argument("--description-file", required=True)
    parser.add_argument("--avatar", default="")
    parser.add_argument("--banner", default="")
    parser.add_argument("--keywords", default="")
    args = parser.parse_args()

    cfg = load_config()
    shots_dir = Path(cfg["reports_dir"]) / "setup"
    shots_dir.mkdir(parents=True, exist_ok=True)

    raw = Path(args.description_file).read_text(encoding="utf-8")
    m = re.search(r"```text\r?\n(.*?)```", raw, flags=re.DOTALL)
    description = m.group(1).strip() if m else raw.strip()

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    avatar_p = Path(args.avatar) if args.avatar else None
    banner_p = Path(args.banner) if args.banner else None

    with StudioSession(args.channel, headless=False) as sess:
        page = sess.page
        cid = _select_channel_from_switcher(page, args.name, args.handle, shots_dir)
        _configure_customization(page, cid, args.handle, description, avatar_p, banner_p, shots_dir)
        _configure_channel_settings(page, cid, ["Japan", "Nhật Bản"], keywords, shots_dir)

    cfg["channels"][args.channel]["channel_id"] = cid
    cfg["channels"][args.channel]["channel_name"] = args.name
    save_config(cfg)
    print(f"\n[COMPLETE] Bound {args.channel} -> {args.name} ({cid}) in channels_config.json!")


if __name__ == "__main__":
    main()

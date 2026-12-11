"""Shared Chrome profile & Playwright CDP session manager for 3 YouTube channels."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OPS_DIR = Path(__file__).resolve().parent
CONFIG_PATH = OPS_DIR / "channels_config.json"
TRACKED_PATH = OPS_DIR / "tracked_videos.json"
QUEUE_PATH = OPS_DIR / "upload_queue.json"

STUDIO_URL = "https://studio.youtube.com"


class AuthRequiredError(RuntimeError):
    """Raised when a Chrome profile is not logged into Google / YouTube Studio."""


class ChannelMismatchError(RuntimeError):
    """Raised when the logged-in YouTube channel does not match channels_config.json."""


def load_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def get_profile_dir(cfg: dict[str, Any], channel_key: str) -> Path:
    root = Path(os.path.expandvars(cfg["profiles_root"]))
    sub = cfg["channels"][channel_key]["profile_subdir"]
    path = root / sub
    path.mkdir(parents=True, exist_ok=True)
    return path


def find_chrome_executable() -> Path:
    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
        / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "Google Chrome not found. Please install Chrome or verify its path."
    )


def _cdp_ws_url(port: int, timeout_s: float = 1.0) -> str | None:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(
            f"http://127.0.0.1:{port}/json/version", timeout=timeout_s
        ) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("webSocketDebuggerUrl")
    except Exception:
        return None


def _cdp_ready(port: int, timeout_s: float = 1.0) -> bool:
    return _cdp_ws_url(port, timeout_s=timeout_s) is not None


def _visible_startupinfo():
    if os.name != "nt":
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 1  # SW_SHOWNORMAL — override SW_HIDE inherited from headless shell runners
    return si


def launch_clean_chrome_for_login(channel_key: str, *, wait: bool = False) -> dict[str, Any]:
    """Open normal Google Chrome (NO automation flags) so user can sign in safely."""
    cfg = load_config()
    if channel_key not in cfg["channels"]:
        raise ValueError(f"Unknown channel key: {channel_key}")
    ch = cfg["channels"][channel_key]
    chrome = find_chrome_executable()
    profile_dir = get_profile_dir(cfg, channel_key)

    cmd = [
        str(chrome),
        f"--user-data-dir={profile_dir}",
        "--lang=en-US",
        "--no-first-run",
        "--no-default-browser-check",
        "--new-window",
        STUDIO_URL,
    ]
    proc = subprocess.Popen(cmd, startupinfo=_visible_startupinfo())
    if wait:
        proc.wait()
    return {
        "channel": channel_key,
        "label": ch["label"],
        "profile_dir": str(profile_dir),
        "pid": proc.pid,
    }


class StudioSession:
    """Launch real Chrome with a channel's persistent profile and attach Playwright via CDP."""

    def __init__(self, channel_key: str, *, headless: bool = False, config: dict | None = None):
        self.cfg = load_config() if config is None else config
        if channel_key not in self.cfg["channels"]:
            raise ValueError(f"Unknown channel key: {channel_key}")
        self.channel_key = channel_key
        self.channel = self.cfg["channels"][channel_key]
        self.profile_dir = get_profile_dir(self.cfg, channel_key)
        self.port = int(self.channel["debug_port"])
        self.headless = headless
        self._proc: subprocess.Popen | None = None
        self._owns_chrome = False
        self._pw = None
        self._browser = None
        self.context = None
        self.page = None

    def __enter__(self) -> "StudioSession":
        from playwright.sync_api import sync_playwright

        if not _cdp_ready(self.port):
            chrome = find_chrome_executable()
            cmd = [
                str(chrome),
                f"--user-data-dir={self.profile_dir}",
                f"--remote-debugging-port={self.port}",
                "--lang=en-US",
                "--no-first-run",
                "--no-default-browser-check",
                "--window-size=1440,960",
            ]
            if self.headless:
                cmd.append("--headless=new")
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                startupinfo=None if self.headless else _visible_startupinfo(),
            )
            self._owns_chrome = True

            deadline = time.time() + 25.0
            while time.time() < deadline:
                if _cdp_ready(self.port, timeout_s=1.0):
                    break
                if self._proc.poll() is not None:
                    raise RuntimeError(
                        f"Chrome for {self.channel_key} exited early (code {self._proc.returncode}). "
                        f"Close any open Chrome window using profile {self.profile_dir} and retry."
                    )
                time.sleep(0.5)
            else:
                raise TimeoutError(
                    f"Timed out waiting for Chrome CDP port {self.port} ({self.channel_key}). "
                    f"If this profile is already open in Chrome without debugging, close that window first."
                )

        ws_url = _cdp_ws_url(self.port, timeout_s=2.0) or f"http://127.0.0.1:{self.port}"
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.connect_over_cdp(ws_url)
        self.context = (
            self._browser.contexts[0]
            if self._browser.contexts
            else self._browser.new_context(viewport={"width": 1440, "height": 960})
        )
        self.page = self.context.new_page()
        self.page.set_default_timeout(20000)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if self.page and not self.page.is_closed():
                self.page.close()
        except Exception:
            pass
        try:
            if self._browser:
                self._browser.close()
        except Exception:
            pass
        try:
            if self._pw:
                self._pw.stop()
        except Exception:
            pass
        if self._owns_chrome and self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=6)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass

    def verify_studio_channel(self, *, allow_unbound: bool = False) -> dict[str, str]:
        """Navigate to studio.youtube.com, ensure logged in, and verify Channel ID."""
        assert self.page is not None
        page = self.page
        page.goto(STUDIO_URL, wait_until="domcontentloaded", timeout=60000)

        # Wait for redirect either to studio.youtube.com/channel/UC... or accounts.google.com
        deadline = time.time() + 45.0
        detected_id = ""
        while time.time() < deadline:
            url = page.url
            if "accounts.google.com" in url or "ServiceLogin" in url:
                raise AuthRequiredError(
                    f"Profile '{self.channel_key}' is not logged in (redirected to Google Sign-In). "
                    f"Run: python tools/yt_ops/yt_profiles.py login {self.channel_key}"
                )
            m = re.search(r"studio\.youtube\.com/channel/(UC[A-Za-z0-9_-]{20,})", url)
            if m:
                detected_id = m.group(1)
                break
            try:
                cid = page.evaluate(
                    "() => (window.ytcfg && window.ytcfg.get && (window.ytcfg.get('CHANNEL_ID') || '')) || ''"
                )
                if cid and cid.startswith("UC"):
                    detected_id = cid
                    break
            except Exception:
                pass
            time.sleep(0.8)

        if not detected_id:
            try:
                html_snippet = page.content()[:120000]
                m = re.search(r'"channelId"\s*:\s*"(UC[A-Za-z0-9_-]{20,})"', html_snippet)
                if m:
                    detected_id = m.group(1)
            except Exception:
                pass

        if not detected_id:
            raise AuthRequiredError(
                f"Could not detect YouTube Studio channel for '{self.channel_key}' (current URL: {page.url}). "
                f"Please sign in manually via: python tools/yt_ops/yt_profiles.py login {self.channel_key}"
            )

        # Wait briefly for Studio shell to load so we can read channel name & UI language
        try:
            page.wait_for_selector("ytcp-navigation-drawer, #entity-name", timeout=12000)
        except Exception:
            pass

        channel_name = ""
        for sel in ["#entity-name", "ytcp-navigation-drawer #entity-name", ".entity-name"]:
            try:
                loc = page.locator(sel).first
                if loc.count() > 0:
                    txt = loc.inner_text(timeout=3000).strip()
                    if txt:
                        channel_name = txt
                        break
            except Exception:
                pass

        html_lang = ""
        try:
            html_lang = (page.locator("html").get_attribute("lang") or "").strip()
        except Exception:
            pass

        expected_id = (self.channel.get("channel_id") or "").strip()
        if expected_id and detected_id != expected_id:
            raise ChannelMismatchError(
                f"SAFETY BLOCK for '{self.channel_key}': expected channel_id={expected_id}, "
                f"but browser profile is logged into {detected_id} ({channel_name}). "
                f"Refusing to operate to prevent cross-channel mistakes!"
            )
        if not expected_id and not allow_unbound:
            raise ChannelMismatchError(
                f"Channel '{self.channel_key}' has no channel_id bound in channels_config.json yet. "
                f"Detected {detected_id} ({channel_name}). Run:\n"
                f"  python tools/yt_ops/yt_profiles.py verify {self.channel_key} --bind"
            )

        return {
            "channel_key": self.channel_key,
            "channel_id": detected_id,
            "channel_name": channel_name,
            "ui_lang": html_lang or "unknown",
            "url": page.url,
        }

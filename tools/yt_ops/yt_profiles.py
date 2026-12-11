"""CLI to manage the 3 Chrome browser profiles for CH01 / CH02 / CH03 YouTube Studio."""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from browser_profiles import (
    AuthRequiredError,
    ChannelMismatchError,
    StudioSession,
    get_profile_dir,
    launch_clean_chrome_for_login,
    load_config,
    save_config,
)


def resolve_targets(cfg: dict, target: str) -> list[str]:
    if target == "all":
        return list(cfg["channels"].keys())
    if target not in cfg["channels"]:
        raise SystemExit(f"Unknown channel '{target}'. Choose from: {', '.join(cfg['channels'])}, all")
    return [target]


def cmd_init(args: argparse.Namespace) -> None:
    cfg = load_config()
    for key in cfg["channels"]:
        p = get_profile_dir(cfg, key)
        print(f"[OK] {key} ({cfg['channels'][key]['label']}): {p}")
    print("\nNext step: open each profile to sign into YouTube Studio (English UI):")
    print("  python tools/yt_ops/yt_profiles.py login ch01")
    print("  python tools/yt_ops/yt_profiles.py login ch02")
    print("  python tools/yt_ops/yt_profiles.py login ch03")


def cmd_login(args: argparse.Namespace) -> None:
    cfg = load_config()
    targets = resolve_targets(cfg, args.channel)
    for key in targets:
        print(
            f"[LAUNCHING] {key} ({cfg['channels'][key]['label']})...\n"
            f"           1) Sign into the exact Google/YouTube account for {key.upper()}.\n"
            f"           2) Confirm YouTube Studio UI is in English (Profile icon -> Language -> English).\n"
            f"           3) Close that Chrome window when finished, then run:\n"
            f"              python tools/yt_ops/yt_profiles.py verify {key} --bind\n",
            flush=True,
        )
        info = launch_clean_chrome_for_login(key, wait=args.wait)
        print(f"[DONE] Chrome PID {info['pid']} ({info['profile_dir']})", flush=True)


def cmd_verify(args: argparse.Namespace) -> None:
    cfg = load_config()
    targets = resolve_targets(cfg, args.channel)
    results = []
    modified = False

    for key in targets:
        ch = cfg["channels"][key]
        print(f"Checking {key} ({ch['label']})...")
        try:
            with StudioSession(key, headless=args.headless) as sess:
                info = sess.verify_studio_channel(allow_unbound=args.bind)
            if args.bind:
                if not ch.get("channel_id"):
                    ch["channel_id"] = info["channel_id"]
                    modified = True
                if info.get("channel_name") and not ch.get("channel_name"):
                    ch["channel_name"] = info["channel_name"]
                    modified = True
            info["status"] = "ok"
            results.append(info)
            lang_note = ""
            if not info["ui_lang"].lower().startswith("en"):
                lang_note = f"  [WARN: UI lang is '{info['ui_lang']}', switch to English for best stability]"
            print(
                f"  [OK] {key}: channel_id={info['channel_id']} | name='{info['channel_name']}' | lang={info['ui_lang']}{lang_note}"
            )
        except AuthRequiredError as exc:
            results.append({"channel_key": key, "status": "needs_login", "error": str(exc)})
            print(f"  [NEEDS LOGIN] {key}: {exc}")
        except ChannelMismatchError as exc:
            results.append({"channel_key": key, "status": "mismatch", "error": str(exc)})
            print(f"  [MISMATCH] {key}: {exc}")
        except Exception as exc:
            results.append({"channel_key": key, "status": "error", "error": str(exc)})
            print(f"  [ERROR] {key}: {exc}")

    if modified:
        save_config(cfg)
        print("\n[SAVED] Updated channel_id / channel_name in channels_config.json.")

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_status(args: argparse.Namespace) -> None:
    cfg = load_config()
    print(f"{'Key':<6} {'Channel ID':<26} {'Name':<24} {'Port':<6} {'Profile Ready':<14} {'Profile Path'}")
    print("-" * 110)
    for key, ch in cfg["channels"].items():
        p = get_profile_dir(cfg, key)
        has_cookies = (p / "Default" / "Network" / "Cookies").exists() or (p / "Default" / "Cookies").exists()
        ready = "Yes (signed?)" if has_cookies else "Empty (new)"
        cid = ch.get("channel_id") or "(unbound)"
        cname = ch.get("channel_name") or "(unbound)"
        print(f"{key:<6} {cid:<26} {cname:<24} {ch['debug_port']:<6} {ready:<14} {p}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage 3 Chrome browser profiles for YouTube Studio.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create the 3 profile directories.")
    p_init.set_defaults(func=cmd_init)

    p_login = sub.add_parser("login", help="Launch clean Chrome for manual Google/YouTube login.")
    p_login.add_argument("channel", help="ch01, ch02, ch03, or all")
    p_login.add_argument("--wait", action="store_true", help="Wait until the Chrome window is closed.")
    p_login.set_defaults(func=cmd_login)

    p_verify = sub.add_parser("verify", help="Verify login & channel ID binding for profiles.")
    p_verify.add_argument("channel", nargs="?", default="all", help="ch01, ch02, ch03, or all")
    p_verify.add_argument("--bind", action="store_true", help="Bind detected channel_id into channels_config.json if empty.")
    p_verify.add_argument("--headless", action="store_true", help="Run verification headless.")
    p_verify.add_argument("--json", action="store_true", help="Output JSON summary.")
    p_verify.set_defaults(func=cmd_verify)

    p_status = sub.add_parser("status", help="Show local configuration & profile folder status.")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

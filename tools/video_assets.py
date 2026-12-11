#!/usr/bin/env python3
"""Local helpers for Google Gemini TTS, Pexels media, and rev-flow image API.

Credentials are stored outside the project in Windows DPAPI-encrypted storage.
rev-flow image requests are dry-run by default; pass --confirm to spend a credit.
"""
from __future__ import annotations
import argparse
import base64
import json
import mimetypes
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
OUT = ROOT / "outputs" / "assets"
sys.path.insert(0, str(TOOLS))
from video_secrets import load_keys  # noqa: E402

CFG = json.loads((TOOLS / "video_tools.json").read_text(encoding="utf-8"))


def request_json(url: str, *, headers: dict[str, str] | None = None,
                 body: dict[str, Any] | None = None, timeout: int = 90) -> dict[str, Any]:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers or {}, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1500]
        for secret in load_keys().values():
            detail = detail.replace(secret, "[REDACTED]")
        raise RuntimeError(f"HTTP {exc.code} at {urllib.parse.urlsplit(url).netloc}: {detail}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach {urllib.parse.urlsplit(url).netloc}: {exc.reason}") from None


def get_text(args: argparse.Namespace) -> str:
    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8").strip()
    else:
        text = (args.text or "").strip()
    if not text:
        raise ValueError("Provide --text or --text-file with non-empty text.")
    return text


def do_tts(args: argparse.Namespace) -> None:
    keys = load_keys()
    if "GOOGLE_API_KEY" not in keys:
        raise RuntimeError("Google TTS key is not configured. See tools/README.md.")
    text = get_text(args)
    payload = {
        "model": args.model,
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": text,
            "annotations": [{"type": "speech_metadata", "style": args.style}],
        }]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": args.voice}]},
    }
    data = request_json(
        CFG["google_tts"]["base_url"] + "/interactions",
        headers={"Content-Type": "application/json", "x-goog-api-key": keys["GOOGLE_API_KEY"]},
        body=payload, timeout=240,
    )
    audio = next((block for step in data.get("steps", [])
                  for block in step.get("content", []) if block.get("type") == "audio"), None)
    if not audio or not audio.get("data"):
        raise RuntimeError("Google TTS response contained no audio data.")
    raw = base64.b64decode(audio["data"], validate=True)
    out = Path(args.output) if args.output else OUT / "narration.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    with wave.open(str(out), "rb") as f:
        wav_info = {"sample_rate_hz": f.getframerate(), "channels": f.getnchannels(),
                    "sample_width_bytes": f.getsampwidth(),
                    "duration_s": round(f.getnframes() / f.getframerate(), 3)}
    print(json.dumps({"ok": True, "provider": "Google Gemini TTS", "model": args.model,
                      "voice": args.voice, "file": str(out.resolve()), "bytes": len(raw),
                      "wav": wav_info, "interaction_id": data.get("id")}, ensure_ascii=False, indent=2))


def do_pexels(args: argparse.Namespace) -> None:
    keys = load_keys()
    if "PEXELS_API_KEY" not in keys:
        raise RuntimeError("Pexels key is not configured. See tools/README.md.")
    base = CFG["pexels"]["base_url"]
    query = urllib.parse.urlencode({"query": args.query, "per_page": args.per_page,
                                    "orientation": args.orientation})
    endpoint = "/v1/search" if args.media == "photo" else "/videos/search"
    data = request_json(base + endpoint + "?" + query,
                        headers={"Authorization": keys["PEXELS_API_KEY"], "User-Agent": "VideoTools/1.0 (local asset search)"}, timeout=45)
    entries = data.get("photos" if args.media == "photo" else "videos", [])
    OUT.mkdir(parents=True, exist_ok=True)
    if args.download:
        OUT.joinpath(args.download).parent.mkdir(parents=True, exist_ok=True)
    results = []
    for item in entries:
        rec: dict[str, Any] = {"id": item.get("id"), "page_url": item.get("url")}
        if args.media == "photo":
            rec.update({"photographer": item.get("photographer"), "alt": item.get("alt")})
            src = item.get("src", {})
            candidates = [src.get("large2x"), src.get("large"), src.get("original")]
        else:
            rec.update({"user": (item.get("user") or {}).get("name"), "duration_s": item.get("duration")})
            files = [f for f in item.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("link")]
            at_or_below = [f for f in files if (f.get("width") or 0) <= args.max_width]
            if at_or_below:
                at_or_below.sort(key=lambda f: (-(f.get("width") or 0), -(f.get("height") or 0)))
                files = at_or_below
            else:
                files.sort(key=lambda f: (f.get("width") or 0, f.get("height") or 0))
            candidates = [f.get("link") for f in files]
            if files:
                rec["selected_resolution"] = {"width": files[0].get("width"), "height": files[0].get("height"), "quality": files[0].get("quality")}
        rec["preview_url"] = next((x for x in candidates if x), None)
        if args.download and rec["preview_url"] and not results:
            target = OUT / args.download
            req = urllib.request.Request(rec["preview_url"], headers={"User-Agent": "video-assets-helper/1.0"})
            with urllib.request.urlopen(req, timeout=120) as response:
                blob = response.read()
                content_type = response.headers.get_content_type()
            if len(blob) < 1024:
                raise RuntimeError("Pexels download was unexpectedly small; refusing to save it.")
            target.write_bytes(blob)
            rec["downloaded_to"] = str(target.resolve())
            rec["bytes"] = len(blob)
            rec["content_type"] = content_type
        results.append(rec)
    print(json.dumps({"ok": True, "media": args.media, "query": args.query,
                      "total_results": data.get("total_results"), "results": results}, ensure_ascii=False, indent=2))


def do_image(args: argparse.Namespace) -> None:
    cfg = CFG["rev_flow"]
    body = {"prompt": args.prompt, "aspect_ratio": args.aspect_ratio,
            "model": args.model, "count": args.count,
            "remove_watermark": cfg["remove_watermark"],
            "dry_run": not args.confirm, "confirm": bool(args.confirm)}
    if args.seed is not None:
        body["seed"] = args.seed
    url = cfg["base_url"].rstrip("/")
    accepted = request_json(url + "/api/node/image",
                            headers={"Content-Type": "application/json"}, body=body, timeout=30)
    jid = accepted.get("job_id")
    if not jid:
        raise RuntimeError(f"rev-flow did not return a job_id: {accepted}")
    deadline = time.monotonic() + args.wait_seconds
    while time.monotonic() < deadline:
        job = request_json(url + "/api/jobs/" + urllib.parse.quote(jid, safe=""), timeout=20)
        if job.get("state") in {"succeeded", "failed", "rejected"}:
            result = job.get("result") or {}
            print(json.dumps({"ok": job.get("state") == "succeeded", "state": job.get("state"),
                              "dry_run": not args.confirm, "job_id": jid,
                              "result": result, "error": job.get("error")}, ensure_ascii=False, indent=2))
            return
        time.sleep(2)
    print(json.dumps({"ok": True, "state": "pending", "dry_run": not args.confirm,
                      "job_id": jid, "poll_url": url + "/api/jobs/" + jid}, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    t = sub.add_parser("tts", help="Generate speech WAV with Google Gemini TTS")
    t.add_argument("--text"); t.add_argument("--text-file"); t.add_argument("--output")
    t.add_argument("--model", default=CFG["google_tts"]["model"])
    t.add_argument("--voice", default=CFG["google_tts"]["voice"])
    t.add_argument("--style", default=CFG["google_tts"]["style"])
    t.set_defaults(func=do_tts)
    px = sub.add_parser("pexels", help="Search/download Pexels stock media")
    px.add_argument("query"); px.add_argument("--media", choices=["photo", "video"], default="video")
    px.add_argument("--orientation", choices=["landscape", "portrait", "square"], default=CFG["pexels"]["orientation"])
    px.add_argument("--per-page", type=int, default=CFG["pexels"]["per_page"])
    px.add_argument("--max-width", type=int, default=1920)
    px.add_argument("--download", help="Download first result to outputs/assets/<filename>")
    px.set_defaults(func=do_pexels)
    im = sub.add_parser("image", help="Request an image through local rev-flow")
    im.add_argument("--prompt", required=True); im.add_argument("--model", default=CFG["rev_flow"]["model"])
    im.add_argument("--aspect-ratio", default=CFG["rev_flow"]["aspect_ratio"])
    im.add_argument("--count", type=int, default=CFG["rev_flow"]["count"])
    im.add_argument("--seed", type=int); im.add_argument("--wait-seconds", type=int, default=300)
    im.add_argument("--confirm", action="store_true", help="Allow real generation (~1 Flow credit/image); without it request a no-credit dry-run")
    im.set_defaults(func=do_image)
    return p

if __name__ == "__main__":
    try:
        parsed = build_parser().parse_args()
        parsed.func(parsed)
    except Exception as exc:  # avoid dumping request headers/credentials
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)

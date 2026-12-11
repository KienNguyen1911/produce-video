#!/usr/bin/env python3
"""Local Stdio MCP Server (`flow-media`) wrapping D:\\Dev\\rev-flow (Google Flow Bridge API)
for HyperFrames video asset generation (Image, Image-to-Video, Text-to-Video, Last-Frame).

Zero external dependencies (pure Python stdlib + FFmpeg for HyperFrames 30fps seek-safe video).
"""
from __future__ import annotations
from io import TextIOWrapper
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

FLOW_BASE_URL = os.environ.get("REV_FLOW_URL", "http://127.0.0.1:4000").rstrip("/")
REV_FLOW_ROOT = Path(os.environ.get("REV_FLOW_ROOT", r"D:\Dev\rev-flow"))
SERVER_NAME = "flow-media"
SERVER_VERSION = "0.1.0"


def http_json(method: str, path: str, body: dict[str, Any] | None = None, timeout: int = 45) -> dict[str, Any]:
    url = FLOW_BASE_URL + path
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1500]
        raise RuntimeError(f"rev-flow HTTP {exc.code} on {path}: {detail}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach rev-flow at {FLOW_BASE_URL}: {exc.reason}") from None


def poll_job(job_id: str, timeout_s: int = 420) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    last = {}
    while time.monotonic() < deadline:
        last = http_json("GET", f"/api/jobs/{urllib.parse.quote(job_id, safe='')}", timeout=25)
        state = str(last.get("state") or "").lower()
        if state in {"succeeded", "failed", "rejected", "cancelled"}:
            return last
        time.sleep(3.0)
    raise RuntimeError(f"Timed out waiting for rev-flow job {job_id} after {timeout_s}s (last={last.get('state')})")


def resolve_local_output(rel_or_abs: str | None) -> Path | None:
    if not rel_or_abs:
        return None
    p = Path(rel_or_abs)
    if p.is_absolute() and p.exists():
        return p
    cand = REV_FLOW_ROOT / rel_or_abs
    if cand.exists():
        return cand
    return None


def download_or_copy(result: dict[str, Any], path_key: str, url_key: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    local = resolve_local_output(result.get(path_key))
    if local and local.is_file():
        shutil.copy2(local, dest)
        return dest
    file_url = result.get(url_key)
    if file_url:
        full_url = file_url if file_url.startswith("http") else (FLOW_BASE_URL + file_url)
        with urllib.request.urlopen(full_url, timeout=120) as r:
            dest.write_bytes(r.read())
        return dest
    raise RuntimeError(f"Job succeeded but no output found ({path_key}/{url_key}): {result}")


def normalize_video_hyperframes(raw_mp4: Path, out_mp4: Path, aspect_ratio: str = "16:9") -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    w, h = (1080, 1920) if aspect_ratio == "9:16" else (1920, 1080)
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_mp4),
            "-vf", vf, "-r", "30", "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-g", "15", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        check=True, capture_output=True,
    )


def tool_flow_status(_args: dict[str, Any]) -> dict[str, Any]:
    status = http_json("GET", "/api/status", timeout=10)
    pool = http_json("GET", "/api/pool", timeout=10)
    options = http_json("GET", "/api/node/options", timeout=10)
    return {
        "ok": True,
        "base_url": FLOW_BASE_URL,
        "pool_available": pool.get("n_available"),
        "pool_total": pool.get("n_total"),
        "queue_depth": status.get("queue_depth"),
        "image_options": options.get("image"),
        "video_options": options.get("video"),
    }


def tool_flow_generate_image(args: dict[str, Any]) -> dict[str, Any]:
    dry_run = bool(args.get("dry_run", False))
    body: dict[str, Any] = {
        "prompt": str(args["prompt"]),
        "aspect_ratio": str(args.get("aspect_ratio", "16:9")),
        "count": int(args.get("count", 1)),
        "remove_watermark": bool(args.get("remove_watermark", True)),
        "dry_run": dry_run,
        "confirm": not dry_run,
    }
    if args.get("model"):
        body["model"] = str(args["model"])
    if args.get("seed") is not None:
        body["seed"] = int(args["seed"])
    if args.get("reference_image_path"):
        body["reference_image_path"] = str(args["reference_image_path"])
    if args.get("reference_image_paths"):
        body["reference_image_paths"] = list(args["reference_image_paths"])

    accepted = http_json("POST", "/api/node/image", body=body, timeout=30)
    jid = accepted.get("job_id")
    if not jid:
        raise RuntimeError(f"No job_id returned: {accepted}")
    job = poll_job(jid, timeout_s=int(args.get("wait_seconds", 240)))
    if job.get("state") != "succeeded":
        raise RuntimeError(f"Image job {jid} ended with state={job.get('state')}: {job.get('error')}")
    res = job.get("result") or {}
    saved_to = None
    if args.get("output_path") and not dry_run:
        out_p = Path(str(args["output_path"]))
        download_or_copy(res, "file_path", "file_url", out_p)
        saved_to = str(out_p.resolve())
    return {"ok": True, "job_id": jid, "dry_run": dry_run, "saved_to": saved_to, "result": res}


def tool_flow_image_to_video(args: dict[str, Any]) -> dict[str, Any]:
    dry_run = bool(args.get("dry_run", False))
    aspect = str(args.get("aspect_ratio", "16:9"))
    body: dict[str, Any] = {
        "prompt": str(args["prompt"]),
        "sub_mode": "frames",
        "aspect_ratio": aspect,
        "frame_path": str(args["frame_path"]),
        "resolution": str(args.get("resolution", "1080p")),
        "duration_s": int(args.get("duration_s", 8)),
        "remove_watermark": bool(args.get("remove_watermark", True)),
        "auto_image": False,
        "dry_run": dry_run,
        "confirm": not dry_run,
    }
    if args.get("last_frame_path"):
        body["last_frame_path"] = str(args["last_frame_path"])
    if args.get("model"):
        body["model"] = str(args["model"])
    if args.get("seed") is not None:
        body["seed"] = int(args["seed"])

    accepted = http_json("POST", "/api/node/video", body=body, timeout=30)
    jid = accepted.get("job_id")
    if not jid:
        raise RuntimeError(f"No job_id returned: {accepted}")
    job = poll_job(jid, timeout_s=int(args.get("wait_seconds", 420)))
    if job.get("state") != "succeeded":
        raise RuntimeError(f"Video job {jid} ended with state={job.get('state')}: {job.get('error')}")
    res = job.get("result") or {}
    saved_to = None
    if args.get("output_path") and not dry_run:
        out_p = Path(str(args["output_path"]))
        raw_tmp = out_p.with_suffix(".raw.mp4")
        download_or_copy(res, "video_path", "video_url", raw_tmp)
        if bool(args.get("normalize_hyperframes", True)):
            normalize_video_hyperframes(raw_tmp, out_p, aspect_ratio=aspect)
            raw_tmp.unlink(missing_ok=True)
        else:
            raw_tmp.replace(out_p)
        saved_to = str(out_p.resolve())
    return {"ok": True, "job_id": jid, "dry_run": dry_run, "saved_to": saved_to, "result": res}


def tool_flow_text_to_video(args: dict[str, Any]) -> dict[str, Any]:
    dry_run = bool(args.get("dry_run", False))
    aspect = str(args.get("aspect_ratio", "16:9"))
    body: dict[str, Any] = {
        "prompt": str(args["prompt"]),
        "sub_mode": str(args.get("sub_mode", "frames")),
        "aspect_ratio": aspect,
        "image_aspect_ratio": aspect,
        "auto_image": True,
        "resolution": str(args.get("resolution", "1080p")),
        "duration_s": int(args.get("duration_s", 8)),
        "remove_watermark": bool(args.get("remove_watermark", True)),
        "dry_run": dry_run,
        "confirm": not dry_run,
    }
    if args.get("image_prompt"):
        body["image_prompt"] = str(args["image_prompt"])
    if args.get("model"):
        body["model"] = str(args["model"])
    if args.get("seed") is not None:
        body["seed"] = int(args["seed"])

    accepted = http_json("POST", "/api/node/video", body=body, timeout=30)
    jid = accepted.get("job_id")
    if not jid:
        raise RuntimeError(f"No job_id returned: {accepted}")
    job = poll_job(jid, timeout_s=int(args.get("wait_seconds", 420)))
    if job.get("state") != "succeeded":
        raise RuntimeError(f"Text-to-Video job {jid} ended with state={job.get('state')}: {job.get('error')}")
    res = job.get("result") or {}
    saved_to = None
    if args.get("output_path") and not dry_run:
        out_p = Path(str(args["output_path"]))
        raw_tmp = out_p.with_suffix(".raw.mp4")
        download_or_copy(res, "video_path", "video_url", raw_tmp)
        if bool(args.get("normalize_hyperframes", True)):
            normalize_video_hyperframes(raw_tmp, out_p, aspect_ratio=aspect)
            raw_tmp.unlink(missing_ok=True)
        else:
            raw_tmp.replace(out_p)
        saved_to = str(out_p.resolve())
    return {"ok": True, "job_id": jid, "dry_run": dry_run, "saved_to": saved_to, "result": res}


def tool_flow_extract_last_frame(args: dict[str, Any]) -> dict[str, Any]:
    body = {"video_path": str(args["video_path"]), "remove_watermark": bool(args.get("remove_watermark", True))}
    accepted = http_json("POST", "/api/node/last_frame", body=body, timeout=30)
    jid = accepted.get("job_id")
    if not jid:
        raise RuntimeError(f"No job_id returned: {accepted}")
    job = poll_job(jid, timeout_s=60)
    if job.get("state") != "succeeded":
        raise RuntimeError(f"Last-frame job {jid} failed: {job.get('error')}")
    res = job.get("result") or {}
    saved_to = None
    if args.get("output_path"):
        out_p = Path(str(args["output_path"]))
        download_or_copy(res, "file_path", "file_url", out_p)
        saved_to = str(out_p.resolve())
    return {"ok": True, "job_id": jid, "saved_to": saved_to, "result": res}


TOOLS_SCHEMA = [
    {
        "name": "flow_status",
        "description": "Check rev-flow bridge status, available account pool, and verified image/video model options (0 credit).",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "flow_generate_image",
        "description": "Generate a high-res AI image via Google Flow (Nano Banana). Supports reference_image_path for character consistency, automatic watermark removal, and saving directly to output_path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Detailed visual prompt"},
                "aspect_ratio": {"type": "string", "default": "16:9", "enum": ["16:9", "9:16", "4:3", "1:1", "3:4"]},
                "model": {"type": "string", "description": "Optional composer model id (e.g. nano_banana_pro)"},
                "reference_image_path": {"type": "string", "description": "Optional local path to reference image for character/style consistency"},
                "output_path": {"type": "string", "description": "Absolute local path to save the generated image"},
                "seed": {"type": "integer"},
                "remove_watermark": {"type": "boolean", "default": True},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "flow_image_to_video",
        "description": "Animate a starting image (frame_path) into an 8s 1080p AI video clip via Google Flow (Veo/Omni), with optional last_frame_path, watermark removal, and automatic FFmpeg 30fps seek-safe normalization for HyperFrames.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Cinematic motion prompt"},
                "frame_path": {"type": "string", "description": "Absolute local path to starting frame image"},
                "last_frame_path": {"type": "string", "description": "Optional end frame image path"},
                "aspect_ratio": {"type": "string", "default": "16:9", "enum": ["16:9", "9:16"]},
                "resolution": {"type": "string", "default": "1080p", "enum": ["1080p", "720p"]},
                "duration_s": {"type": "integer", "default": 8},
                "model": {"type": "string", "description": "Optional video model id"},
                "output_path": {"type": "string", "description": "Absolute local path to save the HyperFrames-ready .mp4"},
                "normalize_hyperframes": {"type": "boolean", "default": True},
                "remove_watermark": {"type": "boolean", "default": True},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["prompt", "frame_path"],
        },
    },
    {
        "name": "flow_text_to_video",
        "description": "Generate an 8s 1080p AI video clip from text (chains image -> video automatically), normalized to 30fps seek-safe MP4 for HyperFrames.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Motion prompt"},
                "image_prompt": {"type": "string", "description": "Optional separate prompt for the starting frame image"},
                "aspect_ratio": {"type": "string", "default": "16:9", "enum": ["16:9", "9:16"]},
                "resolution": {"type": "string", "default": "1080p", "enum": ["1080p", "720p"]},
                "duration_s": {"type": "integer", "default": 8},
                "output_path": {"type": "string", "description": "Absolute local path to save the .mp4"},
                "normalize_hyperframes": {"type": "boolean", "default": True},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "flow_extract_last_frame",
        "description": "Extract the last frame of a generated video clip for seamless multi-clip chaining (0 credit).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "video_path": {"type": "string", "description": "Local path to source .mp4"},
                "output_path": {"type": "string", "description": "Optional destination path to save the extracted frame"},
            },
            "required": ["video_path"],
        },
    },
]

HANDLERS = {
    "flow_status": tool_flow_status,
    "flow_generate_image": tool_flow_generate_image,
    "flow_image_to_video": tool_flow_image_to_video,
    "flow_text_to_video": tool_flow_text_to_video,
    "flow_extract_last_frame": tool_flow_extract_last_frame,
}


def send_msg(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(req: dict[str, Any]) -> None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        proto = params.get("protocolVersion", "2024-11-05")
        send_msg({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        })
        return
    if method == "notifications/initialized":
        return
    if method == "ping":
        send_msg({"jsonrpc": "2.0", "id": req_id, "result": {}})
        return
    if method == "tools/list":
        send_msg({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}})
        return
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        fn = HANDLERS.get(name)
        if not fn:
            send_msg({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            })
            return
        try:
            out = fn(args)
            send_msg({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            })
        except Exception as exc:
            send_msg({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"ERROR: {exc}"}],
                    "isError": True,
                },
            })
        return
    if req_id is not None:
        send_msg({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}})


def main() -> None:
    # MCP stdio is UTF-8, even when Windows pipes default to an ANSI code page.
    if isinstance(sys.stdin, TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8")
    if isinstance(sys.stdout, TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        handle_request(req)


if __name__ == "__main__":
    main()

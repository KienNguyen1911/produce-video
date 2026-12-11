#!/usr/bin/env python3
"""Build a unified visual audit sheet (assets-audit-sheet.jpg) for Phase 1 review.

Combines all paper-capture-*.png, news-capture-*.png, prop-*.png/.jpg, and
2 extracted frames per broll-*.mp4 (with data-start & matched transcript cue
from index.html + timing_manifest.json) into one clean review grid.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


TILE_W = 640
HEADER_H = 54
MEDIA_H = 360
TILE_H = HEADER_H + MEDIA_H
COLS = 3
GAP = 18
BG_COLOR = (20, 26, 28)
CARD_BG = (30, 38, 41)
HEADER_BG = (25, 32, 35)
CHECK_LIGHT = (244, 239, 230)
CHECK_DARK = (224, 217, 204)
TEXT_MAIN = (255, 253, 248)
TEXT_ACCENT = (255, 224, 138)
TEXT_BROLL = (242, 140, 102)
TEXT_PROP = (146, 207, 179)


def load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/meiryo.ttc",
        "C:/Windows/Fonts/msgothic.ttc",
        "C:/Windows/Fonts/YuGothM.ttc",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def ffprobe_video_info(video_path: Path) -> tuple[float, str]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height:format=duration",
        "-of",
        "json",
        str(video_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(res.stdout)
        dur = float(data.get("format", {}).get("duration", 0.0) or 0.0)
        streams = data.get("streams", [])
        dim = f"{streams[0].get('width', '?')}x{streams[0].get('height', '?')}" if streams else "?x?"
        return dur, dim
    except Exception:
        return 0.0, "?x?"


def extract_video_frame(video_path: Path, timestamp: float, out_path: Path) -> bool:
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{max(0.0, timestamp):.2f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(out_path),
    ]
    try:
        subprocess.run(cmd, capture_output=True, check=True)
        return out_path.exists()
    except subprocess.CalledProcessError:
        return False


def parse_broll_slots(index_html: Path) -> dict[str, list[tuple[float, float]]]:
    slots: dict[str, list[tuple[float, float]]] = {}
    if not index_html.exists():
        return slots
    text = index_html.read_text(encoding="utf-8", errors="ignore")
    for tag in re.findall(r"<video\b[^>]*>", text, flags=re.IGNORECASE | re.DOTALL):
        src_m = re.search(r'src=["\']([^"\']+)["\']', tag)
        start_m = re.search(r'data-start=["\']([0-9.]+)["\']', tag)
        dur_m = re.search(r'data-duration=["\']([0-9.]+)["\']', tag)
        if not src_m:
            continue
        name = Path(src_m.group(1)).name
        st = float(start_m.group(1)) if start_m else 0.0
        du = float(dur_m.group(1)) if dur_m else 0.0
        slots.setdefault(name, []).append((st, du))
    return slots


def load_timing_cues(manifest_path: Path) -> list[tuple[float, float, str]]:
    if not manifest_path.exists():
        return []
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    items = data if isinstance(data, list) else data.get("beats", data.get("captions", []))
    cues: list[tuple[float, float, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        s = item.get("start", item.get("t0", item.get("startSec")))
        e = item.get("end", item.get("t1", item.get("endSec")))
        txt = item.get("cap") or item.get("text") or item.get("jp") or ""
        if s is not None:
            s_f = float(s)
            e_f = float(e) if e is not None else s_f + 4.0
            cues.append((s_f, e_f, str(txt).strip()))
    return cues


def find_cue_for_time(cues: list[tuple[float, float, str]], t: float) -> str:
    for s, e, txt in cues:
        if s - 0.5 <= t <= e + 0.5:
            return txt
    return ""


def make_checkerboard(w: int, h: int, sq: int = 20) -> Image.Image:
    bg = Image.new("RGB", (w, h), CHECK_LIGHT)
    draw = ImageDraw.Draw(bg)
    for y in range(0, h, sq):
        for x in range(0, w, sq):
            if ((x // sq) + (y // sq)) % 2 == 1:
                draw.rectangle([x, y, x + sq - 1, y + sq - 1], fill=CHECK_DARK)
    return bg


def fit_image_into_box(img: Image.Image, w: int, h: int) -> Image.Image:
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    canvas = make_checkerboard(w, h) if has_alpha else Image.new("RGB", (w, h), CARD_BG)
    scale = min((w - 16) / max(1, img.width), (h - 16) / max(1, img.height))
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    ox = (w - nw) // 2
    oy = (h - nh) // 2
    if has_alpha:
        rgba = resized.convert("RGBA")
        canvas.paste(rgba, (ox, oy), rgba)
    else:
        canvas.paste(resized.convert("RGB"), (ox, oy))
    return canvas


def truncate_text(text: str, max_chars: int = 48) -> str:
    return text if len(text) <= max_chars else text[: max_chars - 1] + "…"


def collect_tiles(project_dir: Path, tmp_dir: Path) -> list[dict]:
    assets_dir = project_dir / "assets"
    if not assets_dir.exists():
        raise FileNotFoundError(f"Missing assets directory: {assets_dir}")

    slots = parse_broll_slots(project_dir / "index.html")
    cues = load_timing_cues(project_dir / "timing_manifest.json")

    tiles: list[dict] = []

    papers = sorted(
        list(assets_dir.glob("paper-capture-*.png")) + list(assets_dir.glob("news-capture-*.png"))
    )
    for p in papers:
        with Image.open(p) as im:
            dim = f"{im.width}x{im.height}"
        tiles.append({
            "kind": "PAPER",
            "title": p.name,
            "subtitle": f"Verified Capture · {dim}",
            "path": p,
            "color": TEXT_ACCENT,
        })

    props = sorted(
        [p for p in assets_dir.glob("prop-*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    )
    for p in props:
        with Image.open(p) as im:
            dim = f"{im.width}x{im.height} · {im.mode}"
        tiles.append({
            "kind": "PROP",
            "title": p.name,
            "subtitle": f"Hybrid Prop · {dim}",
            "path": p,
            "color": TEXT_PROP,
        })

    brolls = sorted(assets_dir.glob("broll-*.mp4"))
    for vid in brolls:
        dur, dim = ffprobe_video_info(vid)
        slot_list = slots.get(vid.name, [])
        if slot_list:
            st, s_dur = slot_list[0]
            cue = find_cue_for_time(cues, st)
            slot_desc = f"@{st:.1f}s ({s_dur:.1f}s) · {cue}" if cue else f"@{st:.1f}s ({s_dur:.1f}s)"
        else:
            slot_desc = f"file {dur:.1f}s · {dim}"

        t1 = min(1.5, max(0.2, dur * 0.2))
        t2 = max(t1 + 0.5, min(max(0.5, dur - 0.5), dur * 0.55))
        for idx, ts in enumerate((t1, t2), start=1):
            out_jpg = tmp_dir / f"{vid.stem}_f{idx}.jpg"
            if extract_video_frame(vid, ts, out_jpg):
                tiles.append({
                    "kind": "B-ROLL",
                    "title": f"{vid.name} [frame {idx} @ {ts:.1f}s/{dur:.1f}s]",
                    "subtitle": slot_desc,
                    "path": out_jpg,
                    "color": TEXT_BROLL,
                })

    return tiles


def render_sheet(tiles: list[dict], out_path: Path, project_name: str) -> None:
    if not tiles:
        raise RuntimeError("No paper captures, props, or broll videos found under assets/.")

    rows = (len(tiles) + COLS - 1) // COLS
    banner_h = 64
    sheet_w = GAP + COLS * (TILE_W + GAP)
    sheet_h = banner_h + GAP + rows * (TILE_H + GAP)

    sheet = Image.new("RGB", (sheet_w, sheet_h), BG_COLOR)
    draw = ImageDraw.Draw(sheet)

    font_banner = load_font(26)
    font_title = load_font(18)
    font_sub = load_font(14)

    draw.text(
        (GAP, 18),
        f"ASSETS VISUAL AUDIT SHEET — {project_name} ({len(tiles)} items)",
        fill=TEXT_MAIN,
        font=font_banner,
    )

    for i, tile in enumerate(tiles):
        r = i // COLS
        c = i % COLS
        x0 = GAP + c * (TILE_W + GAP)
        y0 = banner_h + GAP + r * (TILE_H + GAP)

        draw.rectangle([x0, y0, x0 + TILE_W, y0 + TILE_H], fill=HEADER_BG, outline=(56, 70, 74), width=2)
        badge = f"[{tile['kind']}]"
        draw.text((x0 + 12, y0 + 8), badge, fill=tile["color"], font=font_title)
        badge_w = draw.textlength(badge + " ", font=font_title)
        draw.text(
            (x0 + 12 + int(badge_w), y0 + 8),
            truncate_text(tile["title"], 44),
            fill=TEXT_MAIN,
            font=font_title,
        )
        draw.text(
            (x0 + 12, y0 + 32),
            truncate_text(tile["subtitle"], 62),
            fill=(195, 203, 200),
            font=font_sub,
        )

        with Image.open(tile["path"]) as im:
            thumb = fit_image_into_box(im, TILE_W - 4, MEDIA_H - 4)
            sheet.paste(thumb, (x0 + 2, y0 + HEADER_H + 2))

    sheet.save(out_path, "JPEG", quality=90)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Phase 1 assets-audit-sheet.jpg")
    parser.add_argument("project_dir", help="Path to HyperFrames project folder (contains assets/)")
    parser.add_argument("--out", default="assets-audit-sheet.jpg", help="Output filename relative to project_dir")
    args = parser.parse_args()

    project_dir = Path(args.project_dir).resolve()
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = project_dir / out_path

    with tempfile.TemporaryDirectory() as tmp:
        tiles = collect_tiles(project_dir, Path(tmp))
        render_sheet(tiles, out_path, project_dir.name)

    print(f"OK: {out_path} ({len(tiles)} tiles)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

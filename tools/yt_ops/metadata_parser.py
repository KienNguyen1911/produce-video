"""Auto-discover episode video/thumbnail files and parse youtube_metadata.md."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _extract_section(md: str, heading_pattern: str) -> str:
    """Return text from matching ## heading until next ## heading or EOF."""
    m = re.search(rf"(?m)^##\s+.*{heading_pattern}.*$", md, flags=re.IGNORECASE)
    if not m:
        return ""
    rest = md[m.end():]
    nxt = re.search(r"(?m)^##\s+", rest)
    return rest[: nxt.start()] if nxt else rest


def _extract_code_block(section: str) -> str:
    m = re.search(r"```(?:[a-zA-Z0-9_-]*)\r?\n(.*?)```", section, flags=re.DOTALL)
    return m.group(1).strip() if m else ""


def parse_youtube_metadata(md_path: Path) -> dict[str, Any]:
    """Parse Title, Description, Tags, and Pinned Comment from youtube_metadata.md."""
    text = md_path.read_text(encoding="utf-8")

    # 1. Title: prefer row with ★1 or ★, otherwise first backticked title in section 1
    sec_title = _extract_section(text, r"(Tiêu đề|Title)")
    title = ""
    if sec_title:
        for line in sec_title.splitlines():
            if "★" in line and "`" in line:
                m = re.search(r"`([^`]{8,120})`", line)
                if m:
                    title = m.group(1).strip()
                    break
        if not title:
            for line in sec_title.splitlines():
                if line.strip().startswith("|") and "`" in line:
                    m = re.search(r"`([^`]{8,120})`", line)
                    if m:
                        title = m.group(1).strip()
                        break
        if not title:
            title = _extract_code_block(sec_title).splitlines()[0].strip() if _extract_code_block(sec_title) else ""

    # 2. Description
    sec_desc = _extract_section(text, r"(Mô tả|Description)")
    description = _extract_code_block(sec_desc)

    # 3. Tags
    sec_tags = _extract_section(text, r"(Tags|Thẻ Từ khóa|Thẻ)")
    tags_raw = _extract_code_block(sec_tags)
    tags: list[str] = []
    if tags_raw:
        # Support comma or Japanese comma separated tags
        parts = [t.strip() for t in re.split(r"[,、\n]+", tags_raw) if t.strip()]
        total_len = 0
        for tag in parts:
            # YouTube enforces 500 chars total across all tags
            added = len(tag) + (1 if tags else 0)
            if total_len + added <= 490:
                tags.append(tag)
                total_len += added

    # 4. Pinned Comment
    sec_pin = _extract_section(text, r"(Pinned Comment|Bình luận Ghim)")
    pinned_comment = _extract_code_block(sec_pin)

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "pinned_comment": pinned_comment,
        "metadata_file": str(md_path),
    }


def find_best_video_file(episode_dir: Path) -> Path | None:
    """Pick a non-preview MP4, preferring filenames marked 1080p, then version and date."""
    mp4s = [
        p for p in episode_dir.glob("*.mp4")
        if "480p" not in p.name.lower() and "preview" not in p.name.lower()
    ]
    if not mp4s:
        return None

    def score(p: Path) -> tuple[int, int, float]:
        name = p.name.lower()
        is_1080 = 1 if "1080p" in name else 0
        vm = re.search(r"v(\d+)", name)
        ver = int(vm.group(1)) if vm else 0
        return (is_1080, ver, p.stat().st_mtime)

    mp4s.sort(key=score, reverse=True)
    return mp4s[0]


def find_best_thumbnail_file(episode_dir: Path) -> Path | None:
    """Pick the most recent non-comparison thumbnail PNG/JPG in the episode folder."""
    candidates = [
        p for p in list(episode_dir.glob("*.png")) + list(episode_dir.glob("*.jpg"))
        if "thumb" in p.name.lower() and "comparison" not in p.name.lower() and "preview" not in p.name.lower()
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def resolve_episode_bundle(
    episode_dir: Path,
    *,
    video_override: str | None = None,
    thumbnail_override: str | None = None,
    title_override: str | None = None,
) -> dict[str, Any]:
    if not episode_dir.exists():
        raise FileNotFoundError(f"Episode directory not found: {episode_dir}")

    md_path = episode_dir / "youtube_metadata.md"
    if not md_path.exists():
        raise FileNotFoundError(f"youtube_metadata.md not found in: {episode_dir}")

    meta = parse_youtube_metadata(md_path)
    if title_override:
        meta["title"] = title_override.strip()

    video_path = Path(video_override) if video_override else find_best_video_file(episode_dir)
    if not video_path or not video_path.exists():
        raise FileNotFoundError(f"No publishable MP4 found in {episode_dir}. Pass --video explicitly.")

    thumb_path = Path(thumbnail_override) if thumbnail_override else find_best_thumbnail_file(episode_dir)
    if thumb_path and not thumb_path.exists():
        raise FileNotFoundError(f"Thumbnail file not found: {thumb_path}")

    return {
        "episode_dir": str(episode_dir),
        "episode_slug": episode_dir.name,
        "video_path": str(video_path),
        "thumbnail_path": str(thumb_path) if thumb_path else "",
        **meta,
    }

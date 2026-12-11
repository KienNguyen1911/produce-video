"""Upload a rendered CH04 episode via the official YouTube Data API."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from urllib.parse import urlsplit


CHANNEL_ID = "UCnoet8qh21LIXDqFVVaC_1w"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
THUMBNAIL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
STATE_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "yt-ops" / "ch04"
VIDEO_ID = r"[A-Za-z0-9_-]{11}"
DESCRIPTION_LINK = re.compile(
    r"[a-z][a-z0-9+.-]*://|\bmailto:|\[[^\]\n]*\]\s*\(|<a\b[^>]*\bhref\s*=|"
    r"(?<![a-z0-9.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+"
    r"(?:[a-z]{2,63}|xn--[a-z0-9-]+)(?![a-z0-9-])",
    re.IGNORECASE | re.ASCII,
)


class UploadError(Exception):
    pass


def read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise UploadError(f"Expected a JSON object in {path.name}.")
    return data


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as output:
            temporary = Path(output.name)
            json.dump(data, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@contextmanager
def upload_lock(directory: Path):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / "upload.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            def acquire():
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock.seek(0)
        try:
            acquire()
        except OSError as exc:
            raise UploadError("Another CH04 upload is running, or the state lock is unavailable.") from exc
        yield  # The OS releases the lock when the file closes, including after a crash.


def load_episode(manifest: Path) -> tuple[dict, Path, float]:
    data = read_json(manifest)
    for key in ("episode_id", "video", "title", "description", "visibility"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise UploadError(f"Manifest requires a nonempty string for {key}.")
    if not re.fullmatch(r"ep[0-9]+-[a-z0-9]+(?:-[a-z0-9]+)*", data["episode_id"]):
        raise UploadError("Keep episode_id stable across retries and revisions, e.g. ep02-example.")
    if data["visibility"] not in ("public", "private", "unlisted"):
        raise UploadError("visibility must be public, private, or unlisted.")
    if len(data["title"]) > 100 or len(data["description"].encode("utf-8")) > 5000:
        raise UploadError("Title exceeds 100 characters or description exceeds 5,000 UTF-8 bytes.")
    if DESCRIPTION_LINK.search(unicodedata.normalize("NFKC", data["description"])):
        raise UploadError("CH04 descriptions must not contain links. Move the URL to the episode's source notes.")
    has_external_id = "existing_video_id" in data
    if has_external_id and (not isinstance(data["existing_video_id"], str) or not re.fullmatch(VIDEO_ID, data["existing_video_id"])):
        raise UploadError("existing_video_id must be a YouTube video ID.")
    if "contains_synthetic_media" in data and not isinstance(data["contains_synthetic_media"], bool):
        raise UploadError("contains_synthetic_media must be a boolean.")
    if "publish_at" in data:
        if data["visibility"] != "public" or has_external_id or "thumbnail" not in data:
            raise UploadError("publish_at needs public visibility, a custom thumbnail, and a new episode.")
        data["publish_at"] = timestamp(data["publish_at"]).isoformat(timespec="seconds")
    if "thumbnail" in data:
        from PIL import Image

        if not isinstance(data["thumbnail"], str) or not data["thumbnail"].strip():
            raise UploadError("thumbnail must name an exported JPEG or PNG.")
        thumbnail = (manifest.parent / data["thumbnail"]).resolve()
        if not thumbnail.is_file() or thumbnail.stat().st_size > 2_000_000:
            raise UploadError("Provide a thumbnail file up to 2 MB.")
        with Image.open(thumbnail) as picture:
            if picture.format not in ("JPEG", "PNG") or picture.size != (1080, 1920):
                raise UploadError("Provide a 1080×1920 JPEG or PNG thumbnail.")
            data["thumbnail_mime"] = Image.MIME[picture.format]
            picture.load()
        data["thumbnail"] = thumbnail

    video = (manifest.parent / data["video"]).resolve()
    if not video.is_file() or video.suffix.lower() != ".mp4":
        raise UploadError("The manifest must name an exported MP4 file that exists.")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    if result.returncode:
        raise UploadError("ffprobe could not read the exported MP4.")
    media = json.loads(result.stdout)
    streams = media.get("streams", [])
    picture = next((stream for stream in streams if stream.get("codec_type") == "video"), {})
    duration = float(media["format"].get("duration", 0))
    if (picture.get("width"), picture.get("height")) != (1080, 1920) or not 0 < duration <= 180:
        raise UploadError("CH04 requires a 1080×1920 export up to 180 seconds.")
    if not any(stream.get("codec_type") == "audio" for stream in streams):
        raise UploadError("The CH04 export needs an audio track.")
    return data, video, duration


def timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise UploadError("publish_at must be an ISO 8601 datetime with a time zone.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise UploadError("publish_at must be an ISO 8601 datetime with a time zone.") from exc
    if parsed.tzinfo is None or parsed.microsecond:
        raise UploadError("publish_at needs a time zone and whole seconds.")
    return parsed.astimezone(timezone.utc)


def request(session, method: str, url: str, **kwargs):
    import requests

    try:
        return session.request(method, url, allow_redirects=False, timeout=(15, 150), **kwargs)
    except requests.RequestException as exc:
        # Requests exceptions can contain the resumable session URL.
        raise UploadError(f"YouTube connection failed ({type(exc).__name__}). Run the same manifest again to resume.") from exc


def response_json(response, action: str) -> dict:
    if response.ok and response.status_code < 300:
        return response.json()
    try:
        reason = response.json()["error"]["errors"][0]["reason"]
    except (KeyError, IndexError, TypeError, ValueError):
        reason = ""
    if not isinstance(reason, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,80}", reason):
        reason = "see YouTube API status"
    raise UploadError(f"{action}: HTTP {response.status_code} ({reason}).")


def verify_channel(session) -> None:
    response = request(session, "GET", f"{API}/channels", params={"part": "id", "mine": "true"})
    channels = response_json(response, "Read OAuth channel").get("items", [])
    if [channel.get("id") for channel in channels] != [CHANNEL_ID]:
        raise UploadError(f"OAuth must identify CH04 alone ({CHANNEL_ID}). No video was sent.")


def start_upload(session, episode: dict, size: int) -> str:
    privacy = "private" if episode.get("publish_at") else episode["visibility"]
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if "contains_synthetic_media" in episode:
        status["containsSyntheticMedia"] = episode["contains_synthetic_media"]
    response = request(
        session, "POST", UPLOAD,
        params={"part": "snippet,status", "uploadType": "resumable"},
        headers={"X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
        json={"snippet": {"title": episode["title"], "description": episode["description"],
                          "categoryId": "27", "defaultLanguage": "ja"},
              "status": status},
    )
    if response.status_code not in (200, 201):
        response_json(response, "Open upload session")
    return validate_session_url(response.headers.get("Location", ""))


def validate_session_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "www.googleapis.com" or parsed.path != "/upload/youtube/v3/videos":
        raise UploadError("YouTube did not provide the expected resumable upload endpoint.")
    return url


def received_bytes(response, size: int) -> int:
    range_header = response.headers.get("Range")
    if not range_header:
        return 0
    matches = re.fullmatch(r"bytes=0-(\d+)", range_header)
    if not matches or int(matches[1]) >= size:
        raise UploadError("YouTube returned an invalid byte range for this upload.")
    return int(matches[1]) + 1


def push_video(session, url: str, video, size: int, resume: bool) -> str:
    if resume:
        response = request(session, "PUT", url, headers={"Content-Length": "0", "Content-Range": f"bytes */{size}"})
        if response.status_code in (404, 410):
            raise UploadError("The saved session expired. Check Studio for this episode before any new upload. If it exists, add its existing_video_id to this manifest.")
        if response.status_code != 308:
            return response_json(response, "Check upload session")["id"]
        offset = received_bytes(response, size)
    else:
        offset = 0
    if offset == size:
        raise UploadError("YouTube has all bytes and has not returned an ID. Retry the same manifest to check status.")
    video.seek(offset)
    headers = {"Content-Type": "video/mp4", "Content-Length": str(size - offset),
               "Content-Range": f"bytes {offset}-{size - 1}/{size}"}
    response = request(session, "PUT", url, headers=headers, data=video)
    if response.status_code == 308:
        raise UploadError("YouTube has received part of the file. Retry the same manifest to resume.")
    return response_json(response, "Send MP4")["id"]


def get_processed_video(session, video_id: str, wait_seconds: int, for_thumbnail: bool) -> dict:
    deadline = time.monotonic() + wait_seconds
    parts = "snippet,status,processingDetails" if for_thumbnail else "snippet,status"
    while True:
        response = request(session, "GET", f"{API}/videos", params={"part": parts, "id": video_id})
        result = response_json(response, "Verify video").get("items", [])
        if result:
            video = result[0]
            if video.get("id") != video_id or video["snippet"]["channelId"] != CHANNEL_ID:
                raise UploadError(f"Video {video_id} does not belong to CH04.")
            status = video["status"]
            upload_status = status.get("uploadStatus")
            processing = video.get("processingDetails", {}).get("processingStatus")
            if upload_status in ("failed", "rejected", "deleted") or processing in ("failed", "terminated"):
                raise UploadError(f"{video_id}: YouTube reports {upload_status}/{processing}. Check Studio.")
            if upload_status == "processed" and (not for_thumbnail or processing == "succeeded"):
                return status
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise UploadError(f"{video_id}: YouTube processing is pending. Run the same manifest again to verify it.")
        time.sleep(min(5, remaining))


def finish_episode(session, episode: dict, entry: dict, ledger: dict, ledger_path: Path, wait_seconds: int) -> dict:
    video_id = entry["video_id"]
    thumb_path = episode.get("thumbnail")
    thumb = thumb_path.read_bytes() if thumb_path else None
    thumb_digest = hashlib.sha256(thumb).hexdigest() if thumb is not None else None
    needs_thumbnail = thumb_digest is not None and entry.get("thumbnail_sha256") != thumb_digest
    status = get_processed_video(session, video_id, wait_seconds, needs_thumbnail)
    privacy = status.get("privacyStatus")
    publish_at = episode.get("publish_at")
    result = {"video_id": video_id, "url": f"https://www.youtube.com/shorts/{video_id}", "visibility": privacy}
    remote_time = timestamp(status["publishAt"]).isoformat(timespec="seconds") if status.get("publishAt") else None
    if publish_at and remote_time and remote_time != publish_at:
        raise UploadError(f"{video_id} already has a different publication time in Studio.")
    if publish_at and privacy == "public" and entry.get("publish_at") != publish_at:
        raise UploadError(f"{video_id} is already public without a matching CH04 schedule record.")
    if not publish_at and privacy != episode["visibility"]:
        raise UploadError(f"{video_id}: expected {episode['visibility']}, YouTube reports {privacy}. Check Studio.")

    if needs_thumbnail:
        response = request(session, "POST", THUMBNAIL, params={"videoId": video_id, "uploadType": "media"},
                           headers={"Content-Type": episode["thumbnail_mime"]}, data=thumb)
        if not response_json(response, "Set custom thumbnail").get("items"):
            raise UploadError(f"{video_id}: YouTube did not confirm the custom thumbnail.")
        entry["thumbnail_sha256"] = thumb_digest
        save_json(ledger_path, ledger)
    if thumb is not None:
        result["thumbnail_set"] = True
    if not publish_at or privacy == "public":
        return result
    if privacy != "private":
        raise UploadError(f"{video_id}: expected a private video before scheduling, got {privacy}.")

    if remote_time is None:
        if timestamp(publish_at) <= datetime.now(timezone.utc):
            raise UploadError(f"{video_id}: the publication time passed. The video remains private.")
        update = {key: status[key] for key in ("license", "embeddable", "publicStatsViewable", "containsSyntheticMedia") if key in status}
        update.update(privacyStatus="private", selfDeclaredMadeForKids=False, publishAt=publish_at)
        entry["publish_at"] = publish_at
        save_json(ledger_path, ledger)
        response = request(session, "PUT", f"{API}/videos", params={"part": "status"}, json={"id": video_id, "status": update})
        response_json(response, "Schedule publication")
        status = get_processed_video(session, video_id, wait_seconds, False)
        remote_time = timestamp(status["publishAt"]).isoformat(timespec="seconds") if status.get("publishAt") else None
        privacy = status.get("privacyStatus")
        if privacy == "public" and timestamp(publish_at) <= datetime.now(timezone.utc):
            return {**result, "visibility": "public"}
    if privacy != "private" or remote_time != publish_at:
        raise UploadError(f"{video_id}: YouTube did not confirm the requested publication time.")
    entry["publish_at"] = publish_at
    save_json(ledger_path, ledger)
    return {**result, "visibility": "private", "scheduled": True, "publish_at": publish_at}


def upload_episode(session, episode: dict, path: Path, directory: Path, wait_seconds: int) -> dict:
    with upload_lock(directory), path.open("rb") as video:
        verify_channel(session)
        ledger_path = directory / "uploads.json"
        ledger = read_json(ledger_path) if ledger_path.exists() else {}
        key = episode["episode_id"]
        entry = ledger.get(key, {})
        if entry.get("studio_pending"):
            raise UploadError(f"{key} has an unfinished Studio upload. Resume with yt_shorts_upload.py.")
        digest = hashlib.file_digest(video, "sha256").hexdigest()
        if entry and entry["sha256"] != digest:
            raise UploadError(f"{key} already has an upload record for a different MP4.")
        for other_key, other_entry in ledger.items():
            if other_key != key and other_entry["sha256"] == digest:
                raise UploadError(f"This MP4 already has an upload record under {other_key}.")

        existing_id = episode.get("existing_video_id")
        video_id = entry.get("video_id")
        if entry.get("publish_at") and entry["publish_at"] != episode.get("publish_at"):
            raise UploadError(f"{key} already has a different publication time in the ledger.")
        if existing_id and video_id and existing_id != video_id:
            raise UploadError(f"{key} already refers to {video_id}.")
        if existing_id:
            for other_key, other_entry in ledger.items():
                if other_key != key and other_entry.get("video_id") == existing_id:
                    raise UploadError(f"Video {existing_id} already belongs to {other_key} in the ledger.")
            if not video_id:
                get_processed_video(session, existing_id, wait_seconds, False)
                entry = ledger[key] = {"sha256": digest, "video_id": existing_id}
                save_json(ledger_path, ledger)
            video_id = existing_id

        if not video_id:
            publish_at = episode.get("publish_at")
            if not entry and publish_at and timestamp(publish_at) <= datetime.now(timezone.utc):
                raise UploadError("The publication time passed. No new upload was started.")
            size = os.fstat(video.fileno()).st_size
            metadata = {field: episode.get(field) for field in ("title", "description", "visibility", "contains_synthetic_media")}
            if publish_at:
                metadata["publish_at"] = publish_at
            metadata_digest = hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()
            if entry and entry["metadata_sha256"] != metadata_digest:
                raise UploadError("Resume with the original metadata and visibility for this in-progress episode.")
            resume = bool(entry)
            url = validate_session_url(entry["session_url"]) if resume else start_upload(session, episode, size)
            if not resume:
                ledger[key] = {"sha256": digest, "session_url": url, "metadata_sha256": metadata_digest}
                save_json(ledger_path, ledger)
            video_id = push_video(session, url, video, size, resume)
            entry = ledger[key] = {"sha256": digest, "video_id": video_id}
            save_json(ledger_path, ledger)
        return finish_episode(session, episode, entry, ledger, ledger_path, wait_seconds)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=STATE_DIR, help="Private persistent directory outside the repo")
    actions = parser.add_subparsers(dest="action", required=True)
    authorize = actions.add_parser("authorize", help="Connect the right YouTube account once")
    authorize.add_argument("--client-secrets", type=Path, required=True, help="Google OAuth Desktop client JSON")
    upload = actions.add_parser("upload", help="Upload or verify an episode manifest")
    upload.add_argument("manifest", type=Path)
    upload.add_argument("--dry-run", action="store_true", help="Validate locally without OAuth or any request")
    upload.add_argument("--wait-seconds", type=int, default=180, help="How long to wait for YouTube processing")
    args = parser.parse_args()
    directory = args.state_dir.resolve()
    token_path = directory / "oauth.json"

    try:
        if args.action == "upload":
            episode, video, duration = load_episode(args.manifest.resolve())
            if args.wait_seconds < 0:
                raise UploadError("--wait-seconds must be nonnegative.")
            if args.dry_run:
                print(json.dumps({"dry_run": True, "channel_id": CHANNEL_ID, "episode_id": episode["episode_id"],
                                  "video": video.name, "duration_seconds": duration, "visibility": episode["visibility"],
                                  "existing_video_id": episode.get("existing_video_id"), "publish_at": episode.get("publish_at"),
                                  "thumbnail": episode["thumbnail"].name if "thumbnail" in episode else None}))
                return 0
            if not token_path.is_file():
                raise UploadError("CH04 OAuth token is missing. Run the authorize command with a Desktop client JSON.")

        from google.auth.exceptions import GoogleAuthError
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2.credentials import Credentials
        from oauthlib.oauth2 import OAuth2Error

        try:
            if args.action == "authorize":
                from google_auth_oauthlib.flow import InstalledAppFlow

                flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secrets), SCOPES)
                credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent",
                                                    authorization_prompt_message=None, timeout_seconds=300)
                if not credentials.refresh_token:
                    raise UploadError("Google did not issue an offline refresh token.")
                with AuthorizedSession(credentials) as session:
                    verify_channel(session)
                save_json(token_path, json.loads(credentials.to_json()))
                print(json.dumps({"authorized_channel_id": CHANNEL_ID}))
                return 0

            credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            with AuthorizedSession(credentials) as session:
                result = upload_episode(session, episode, video, directory, args.wait_seconds)
            print(json.dumps({"episode_id": episode["episode_id"], **result}))
            return 0
        except (GoogleAuthError, OAuth2Error) as exc:
            raise UploadError(f"Google OAuth failed ({type(exc).__name__}). Check or renew the CH04 authorization.") from exc
    except (UploadError, OSError, ValueError, KeyError, ImportError, subprocess.TimeoutExpired) as exc:
        message = str(exc) if isinstance(exc, UploadError) else type(exc).__name__
        print(f"CH04 upload: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

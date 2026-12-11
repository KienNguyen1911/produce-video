import hashlib
import json
from pathlib import Path
import subprocess
import sys


OPS = Path(__file__).resolve().parents[1]
POCKY = OPS.parents[1] / "outputs/ch04-jp-shorts/ep03-pocky-handle/upload.json"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(OPS / "yt_shorts_upload.py"), *map(str, args)],
        capture_output=True, encoding="utf-8", timeout=25,
    )


def test_dry_run_checks_export_without_opening_studio(tmp_path):
    fixture = json.loads(POCKY.read_text(encoding="utf-8"))
    fixture["video"] = str(POCKY.parent / fixture["video"])
    fixture.pop("thumbnail", None)
    fixture.pop("publish_at", None)
    fixture.pop("existing_video_id", None)
    fixture["visibility"] = "private"
    manifest = tmp_path / "upload.json"
    manifest.write_text(json.dumps(fixture), encoding="utf-8")
    state = tmp_path / "state"
    result = run_cli("--state-dir", state, "upload", manifest, "--dry-run")
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert out["dry_run"] and out["visibility"] == "private"
    assert out["episode_id"] == "ep03-pocky-handle"
    assert out["duration_seconds"] > 0
    assert not state.exists()


def test_schedule_is_rejected_before_opening_studio(tmp_path):
    fixture = json.loads(POCKY.read_text(encoding="utf-8"))
    fixture["video"] = str(POCKY.parent / fixture["video"])
    fixture["thumbnail"] = str(POCKY.parent / "short-thumbnail.jpg")
    fixture["publish_at"] = "2099-01-01T09:00:00+09:00"
    fixture.pop("existing_video_id", None)
    manifest = tmp_path / "upload.json"
    manifest.write_text(json.dumps(fixture), encoding="utf-8")
    state = tmp_path / "state"
    result = run_cli("--state-dir", state, "upload", manifest, "--dry-run")
    assert result.returncode == 1
    assert "ch04_shorts_upload.py" in result.stderr
    assert not state.exists()


def test_new_public_upload_requires_an_explicit_flag(tmp_path):
    fixture = json.loads(POCKY.read_text(encoding="utf-8"))
    fixture["video"] = str(POCKY.parent / fixture["video"])
    fixture.pop("existing_video_id")
    manifest = tmp_path / "upload.json"
    manifest.write_text(json.dumps(fixture), encoding="utf-8")
    state = tmp_path / "state"
    result = run_cli("--state-dir", state, "upload", manifest)
    assert result.returncode == 1
    assert "--confirm-public" in result.stderr
    assert not state.exists()


def test_interrupted_file_selection_does_not_upload_again(tmp_path):
    fixture = json.loads(POCKY.read_text(encoding="utf-8"))
    video = POCKY.parent / fixture["video"]
    fixture["video"] = str(video)
    fixture["visibility"] = "private"
    fixture.pop("existing_video_id")
    manifest = tmp_path / "upload.json"
    manifest.write_text(json.dumps(fixture), encoding="utf-8")
    state = tmp_path / "state"
    state.mkdir()
    ledger = state / "uploads.json"
    with video.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    original = json.dumps({fixture["episode_id"]: {"sha256": digest, "studio_pending": True}})
    ledger.write_text(original, encoding="utf-8")
    result = run_cli("--state-dir", state, "upload", manifest)
    assert result.returncode == 1
    assert "--resume-video-id" in result.stderr
    assert ledger.read_text(encoding="utf-8") == original

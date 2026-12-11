"""Report measured pauses in a narration stem. Requires FFmpeg and FFprobe."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess


QUIET_RANGE = re.compile(
    r"silence_end:\s*([\d.eE+-]+)\s*\|\s*silence_duration:\s*([\d.eE+-]+)"
)


def run_tool(arguments):
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, errors="replace")
    except OSError as exc:
        raise ValueError(f"Could not run {arguments[0]}. Check PATH. ({exc})") from exc
    if result.returncode != 0:
        detail = result.stderr.strip().splitlines()
        raise ValueError(f"{arguments[0]} failed. {detail[-1] if detail else result.returncode}")
    return result


def track_duration(path):
    result = run_tool([
        "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
        "stream=duration:format=duration", "-of", "json", str(path),
    ])
    probe = json.loads(result.stdout)
    if not probe.get("streams"):
        raise ValueError("The input has no audio stream.")
    duration = probe["streams"][0].get("duration")
    if duration is None or duration == "N/A":
        duration = probe.get("format", {}).get("duration")
    if duration is None or duration == "N/A":
        raise ValueError("The duration of the audio stream could not be measured.")
    seconds = float(duration)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("The audio stream must have a positive, finite duration.")
    return seconds


def measure(args, duration):
    audio_filter = f"silencedetect=noise={args.noise_db}dB:d={args.min_gap}"
    result = run_tool([
        "ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-i", str(args.narration),
        "-map", "0:a:0", "-af", audio_filter, "-f", "null", "-",
    ])
    pauses = []
    for match in QUIET_RANGE.finditer(result.stderr):
        raw_end, raw_length = map(float, match.groups())
        start = max(0.0, raw_end - raw_length)
        end = min(duration, raw_end)
        length = end - start
        if length <= 0:
            continue
        if start <= 0.002 and duration - end <= 0.025:
            kind = "entire_track"
        elif start <= 0.002:
            kind = "leading"
        elif duration - end <= 0.025:
            kind = "trailing"
        else:
            kind = "internal"
        pauses.append({
            "start_s": round(start, 4),
            "end_s": round(end, 4),
            "duration_s": round(length, 4),
            "kind": kind,
            "cuts_s": [cut for cut in args.cut if start <= cut <= end],
            "review": length > args.review_above or kind == "entire_track",
        })
    return pauses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("narration", type=Path, help="Isolated narration file")
    parser.add_argument("--cut", type=float, action="append", default=[],
                        help="Cut in audio-file seconds. Repeat for additional cuts.")
    parser.add_argument("--noise-db", type=float, default=-42.0, help="Quiet threshold in dBFS")
    parser.add_argument("--min-gap", type=float, default=0.18, help="Minimum tracked pause in seconds")
    parser.add_argument("--review-above", type=float, default=0.7,
                        help="Flag pauses longer than this many seconds")
    args = parser.parse_args()
    if not args.narration.is_file():
        parser.error(f"Narration file does not exist. {args.narration}")
    if not math.isfinite(args.noise_db) or not -120 <= args.noise_db < 0:
        parser.error("--noise-db must be between -120 dBFS and 0 dBFS, excluding 0.")
    if not all(math.isfinite(value) and value > 0 for value in (args.min_gap, args.review_above)):
        parser.error("Pause thresholds must be positive and finite.")
    if args.review_above < args.min_gap:
        parser.error("--review-above must be at least --min-gap.")

    try:
        duration = track_duration(args.narration)
        if any(not math.isfinite(cut) or not 0 < cut < duration for cut in args.cut):
            parser.error("Every cut must be inside the audio duration.")
        pauses = measure(args, duration)
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))

    report = {
        "audio_duration_s": round(duration, 4),
        "noise_dbfs": args.noise_db,
        "min_gap_s": args.min_gap,
        "review_above_s": args.review_above,
        "longest_internal_gap_s": max(
            (pause["duration_s"] for pause in pauses if pause["kind"] == "internal"), default=0
        ),
        "flagged_gap_count": sum(pause["review"] for pause in pauses),
        "pauses": pauses,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()


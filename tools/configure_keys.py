"""Interactively add/rotate provider credentials without echoing them to the terminal."""
from __future__ import annotations
import getpass
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_secrets import save_keys

updates = {}
for label, key in (("Google AI Studio", "GOOGLE_API_KEY"), ("YouTube Data API v3", "YOUTUBE_API_KEY"), ("Pexels", "PEXELS_API_KEY")):
    value = getpass.getpass(f"{label} API key (leave blank to keep current): ")
    if value:
        updates[key] = value
if not updates:
    print("No changes made.")
else:
    result = save_keys(updates)
    print(f"Updated encrypted credentials for: {', '.join(result['stored'])}")
    print(f"Encrypted store: {result['path']}")

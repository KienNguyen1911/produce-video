# Local video asset tools

This folder provides reusable helpers for voice-over, stock footage, and image generation for the HyperFrames project in `D:/html-video`.

## Credentials and privacy

Google AI Studio and Pexels keys are encrypted with Windows DPAPI for the current Windows account and stored outside this repository at `%LOCALAPPDATA%/hermes/secrets/video-tools.dpapi`. The Python source code and JSON settings contain no API keys. Do not copy this encrypted file to another computer/user account. If a key shared in a chat or log is no longer meant to be active, revoke and replace it in the provider console.

## Google Gemini TTS

`video_tools.json` selects model `gemini-3.8-flash-tts` and Vietnamese voice `vi-vn-training-2` (Training Voiceover 2). The API's voice catalog lists Vietnamese (`vi-VN`) voices; use `--voice <voice-id>` to change the voice and `--style` to direct the delivery. To rotate either API key without echoing it to the console, run `python D:/html-video/tools/configure_keys.py` and paste it into the hidden prompt.

```bash
python D:/html-video/tools/video_assets.py tts --text "Xin chào, đây là lời đọc thử." --output D:/html-video/outputs/assets/tts-test.wav
python D:/html-video/tools/video_assets.py tts --text-file D:/path/to/script.txt --voice vi-vn-training-2 --style "Giọng nữ miền Bắc, ấm và tự nhiên" --output D:/html-video/outputs/assets/narration.wav
```

Output is PCM WAV (Google returns 24 kHz, mono, 16-bit PCM). Pass it to HyperFrames as a separate `<audio>` asset; the generated WAV is not a transcription/word-level caption file. For accurate subtitles and word timing, transcribe this audio (or use the exact script and manually align/adjust captions), then create the timed caption groups in the composition.

## Pexels stock photos/videos

Search results include attribution/page URLs and a downloadable preview URL. A download saves the first result under `outputs/assets/`.

```bash
python D:/html-video/tools/video_assets.py pexels "city at night" --media video --orientation portrait --per-page 3
python D:/html-video/tools/video_assets.py pexels "ocean waves" --media video --download ocean-waves.mp4
python D:/html-video/tools/video_assets.py pexels "coffee" --media photo --download coffee.jpg
```

Pexels results are for manually selecting appropriate b-roll. Check the Pexels license and each asset's attribution/usage restrictions before publication.

## rev-flow image generation

This helper calls the already-running local Flow Bench API at `http://127.0.0.1:4000/api/node/image`. It uses the existing Nano Banana 2.1 model and the API's own options/catalog. It defaults to `dry_run=true`, and so will not generate an image or spend a Flow credit.

```bash
# No-credit API job; requires Flow Bench and a usable browser profile.
python D:/html-video/tools/video_assets.py image --prompt "Editorial illustration of a paper airplane, clean studio backdrop"

# Real image: explicit opt-in, about one Flow credit per image.
python D:/html-video/tools/video_assets.py image --prompt "..." --aspect-ratio 9:16 --confirm
```

`rev-flow` does not use the Google/Pexels API keys. It uses the existing Google Flow session and bridge/browser runtime from `D:/Dev/rev-flow`. Its Flow Bench server was reachable during setup, but its configured CDP/browser endpoint was offline; generation requires starting an enabled, signed-in browser profile first. Do not use `--confirm` unless you want to spend a generation credit.

## Verify setup

```bash
python D:/html-video/tools/video_assets.py --help
python D:/html-video/tools/video_assets.py tts --help
python D:/html-video/tools/video_assets.py pexels --help
python D:/html-video/tools/video_assets.py image --help
```

#!/usr/bin/env python3
"""Free base footage for the pet-hair remover clip.

Calls the public LongCat-Video-Avatar 1.5 Space on Hugging Face (ZeroGPU, free,
no API key): it animates assets/woman-reference.png with the German voiceover
from assets/voice.mp3 into a ~5-6 s lip-synced clip, saved as assets/avatar.mp4.

The Space's API (as of its current config):
  POST /gradio_api/call/generate
  inputs: image_path, audio_path, prompt, resolution, seed, vocal_mode, acceleration
"""
import os
import shutil
import sys
from pathlib import Path

from gradio_client import Client, handle_file

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SPACE = "victor/LongCat-Video-Avatar-1.5"

PROMPT = (
    "The same woman as in the reference image, sitting on the grey sofa in the cozy living room, "
    "looking directly into the camera with a curious expression. She slightly raises her eyebrows "
    "and leans toward the camera, lifts the white-and-grey pet hair remover beside her face and "
    "brings it a little closer to the lens, her expression changing from curious to excited. "
    "Natural blinking, realistic breathing, subtle hair movement, vertical handheld smartphone "
    "footage, medium close-up, eye level, soft natural daylight."
)


def main() -> None:
    image = ASSETS / "woman-reference.png"
    audio = ASSETS / "voice.mp3"
    for path in (image, audio):
        if not path.exists():
            sys.exit(f"Missing {path}")

    # A free Hugging Face token (repo secret HF_TOKEN) raises the ZeroGPU
    # per-call duration limit; anonymous calls may be refused for this Space.
    hf_token = os.environ.get("HF_TOKEN") or None
    client = Client(SPACE, hf_token=hf_token) if hf_token else Client(SPACE)
    result = client.predict(
        image_path=handle_file(str(image)),
        audio_path=handle_file(str(audio)),
        prompt=PROMPT,
        resolution="720p",
        seed=42,
        vocal_mode="Clean speech (fast)",
        acceleration="DBCache faster",
        api_name="/generate",
    )

    source = result.get("path") if isinstance(result, dict) else str(result)
    if not source or not Path(source).exists():
        sys.exit(f"The Space returned no video: {result!r}")

    target = ASSETS / "avatar.mp4"
    shutil.copyfile(source, target)
    print(f"Wrote {target} ({target.stat().st_size / 1_000_000:.1f} MB)")


if __name__ == "__main__":
    main()

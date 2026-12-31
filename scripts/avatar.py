#!/usr/bin/env python3
"""Free base footage for the pet-hair remover clip.

Calls public Hugging Face Spaces through their Gradio API (ZeroGPU, no cost, no
API key) to turn assets/woman-reference.png + assets/voice.mp3 into a ~6 s
lip-synced talking clip, saved as assets/avatar.mp4:

1. MoDA fast talking head (multimodalart/MoDA-fast-talking-head) — asks for 120
   GPU seconds, which works without signing in.
2. LongCat-Video-Avatar 1.5 (victor/LongCat-Video-Avatar-1.5) — fuller scene
   motion, but its 480 s ZeroGPU request needs a token (HF_TOKEN).

The first provider that returns a video wins; the result is transcoded to
assets/avatar.mp4 with ffmpeg when available.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gradio_client import Client, handle_file

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

LONGCAT_SPACE = "victor/LongCat-Video-Avatar-1.5"
MODA_SPACE = "multimodalart/MoDA-fast-talking-head"

LONGCAT_PROMPT = (
    "The same woman as in the reference image, sitting on the grey sofa in the cozy living room, "
    "looking directly into the camera with a curious expression. She slightly raises her eyebrows "
    "and leans toward the camera, lifts the white-and-grey pet hair remover beside her face and "
    "brings it a little closer to the lens, her expression changing from curious to excited. "
    "Natural blinking, realistic breathing, subtle hair movement, vertical handheld smartphone "
    "footage, medium close-up, eye level, soft natural daylight."
)


def video_path_from(result) -> str | None:
    """Dig the output file path out of whatever shape gradio_client returns."""
    if isinstance(result, str):
        return result
    if isinstance(result, (list, tuple)):
        for item in result:
            path = video_path_from(item)
            if path:
                return path
        return None
    if isinstance(result, dict):
        for key in ("video", "path", "url"):
            if result.get(key):
                path = video_path_from(result[key])
                if path:
                    return path
    return None


def call_longcat(image: Path, audio: Path) -> str | None:
    token = os.environ.get("HF_TOKEN") or None
    client = Client(LONGCAT_SPACE, hf_token=token) if token else Client(LONGCAT_SPACE)
    result = client.predict(
        image_path=handle_file(str(image)),
        audio_path=handle_file(str(audio)),
        prompt=LONGCAT_PROMPT,
        resolution="720p",
        seed=42,
        vocal_mode="Clean speech (fast)",
        acceleration="DBCache faster",
        api_name="/generate",
    )
    return video_path_from(result)


def call_moda(image: Path, audio: Path) -> str | None:
    token = os.environ.get("HF_TOKEN") or None
    client = Client(MODA_SPACE, hf_token=token) if token else Client(MODA_SPACE)
    result = client.predict(
        source_image_path=handle_file(str(image)),
        driving_audio_path=handle_file(str(audio)),
        emotion_name="Happiness",
        cfg_scale=1.2,
        api_name="/generate_motion",
    )
    return video_path_from(result)


def providers():
    moda = ("MoDA fast talking head", call_moda)
    longcat = ("LongCat-Video-Avatar 1.5", call_longcat)
    # A token lifts LongCat's 480 s ZeroGPU limit, so prefer it when one is set.
    return [longcat, moda] if os.environ.get("HF_TOKEN") else [moda, longcat]


def save_as_mp4(source: Path, target: Path) -> None:
    if shutil.which("ffmpeg") and source.suffix.lower() != ".mp4":
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(target)],
            check=True,
        )
    else:
        shutil.copyfile(source, target)


def main() -> None:
    image = ASSETS / "woman-reference.png"
    audio = ASSETS / "voice.mp3"
    for path in (image, audio):
        if not path.exists():
            sys.exit(f"Missing {path}")

    errors = []
    for name, call in providers():
        try:
            source = call(image, audio)
            if not source or not Path(source).exists():
                raise RuntimeError(f"no video returned ({source!r})")
            target = ASSETS / "avatar.mp4"
            save_as_mp4(Path(source), target)
            print(
                f"Wrote {target} ({target.stat().st_size / 1_000_000:.1f} MB) from {name}"
            )
            return
        except Exception as error:  # try the next free Space
            message = f"{name}: {error}"
            errors.append(message)
            print(f"[avatar] {message}", file=sys.stderr)

    raise SystemExit("No avatar provider worked:\n" + "\n".join(errors))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Free German voiceover for the pet-hair remover clip.

Uses edge-tts (no API key, no cost) to synthesize the line with a natural German
female voice, then writes:
  assets/voice.mp3  - the voiceover
  assets/words.json - every word's start/end in seconds, relative to the file start;
                      scripts/make-captions.mjs turns it into caption timings.
"""
import asyncio
import json
from pathlib import Path

import edge_tts

TEXT = (
    "Warte mal! Wenn du Haustiere hast, musst du sehen, "
    "was sich alles in deinem Teppich versteckt!"
)
VOICE = "de-DE-SerenaNeural"  # energetic German female voice
RATE = "+8%"

ASSETS = Path(__file__).resolve().parent.parent / "assets"


async def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(TEXT, VOICE, rate=RATE)
    words = []
    with open(ASSETS / "voice.mp3", "wb") as audio:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000
                words.append(
                    {
                        "text": chunk["text"],
                        "start": round(start, 3),
                        "end": round(start + chunk["duration"] / 10_000_000, 3),
                    }
                )
    (ASSETS / "words.json").write_text(
        json.dumps(words, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote assets/voice.mp3 and assets/words.json ({len(words)} words)")


if __name__ == "__main__":
    asyncio.run(main())

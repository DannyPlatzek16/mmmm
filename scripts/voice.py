#!/usr/bin/env python3
"""Free German voiceover for the pet-hair remover clip.

Uses edge-tts (no API key, no cost) to synthesize the line with a natural German
female voice, then writes:
  assets/voice.mp3  - the voiceover
  assets/words.json - every word's start/end in seconds, relative to the file start;
                      scripts/make-captions.mjs turns it into caption timings.

The line has to fit inside the 6 s clip once index.html offsets the voice by
AUDIO_OFFSET, so the script speaks a little faster until the last word ends
before MAX_SPEECH_END.
"""
import asyncio
import json
from pathlib import Path

import edge_tts

TEXT = (
    "Warte mal! Wenn du Haustiere hast, musst du sehen, "
    "was sich alles in deinem Teppich versteckt!"
)
# Edge voices are occasionally unavailable; try these German female voices in order.
VOICES = ["de-DE-AmalaNeural", "de-DE-KatjaNeural", "de-DE-SeraphinaMultilingualNeural"]
RATES = ["+8%", "+16%", "+24%"]
AUDIO_OFFSET = 0.35  # must match <audio id="voiceover" data-start> in index.html
MAX_SPEECH_END = 5.6  # last word ends before this (seconds into the 6 s clip)

ASSETS = Path(__file__).resolve().parent.parent / "assets"


async def synthesize(voice: str, rate: str) -> list[dict]:
    # edge-tts >= 7 sends SentenceBoundary by default; ask for word markers.
    communicate = edge_tts.Communicate(TEXT, voice, rate=rate, boundary="WordBoundary")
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
    if not words:
        raise RuntimeError(f"Edge TTS returned no word timings for {voice} {rate}")
    return words


def write_outputs(words: list[dict], note: str) -> None:
    (ASSETS / "words.json").write_text(
        json.dumps(words, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote assets/voice.mp3 and assets/words.json ({len(words)} words, {note})")


async def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    errors = []
    fallback = None
    for voice in VOICES:
        for rate in RATES:
            for attempt in range(2):
                try:
                    words = await synthesize(voice, rate)
                    end = words[-1]["end"] + AUDIO_OFFSET
                    note = f"voice {voice}, rate {rate}, ends at {end:.2f}s"
                    if end <= MAX_SPEECH_END:
                        write_outputs(words, note)
                        return
                    fallback = (words, note)
                    break
                except Exception as error:  # network hiccup or blocked voice
                    errors.append(f"{voice} {rate} attempt {attempt + 1}: {error}")
                    await asyncio.sleep(3 * (attempt + 1))
    if fallback:
        write_outputs(*fallback)
        print("Warning: the line is still longer than the 6 s clip allows.")
        return
    raise SystemExit("Edge TTS failed:\n" + "\n".join(errors))


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env node
// Rebuilds compositions/captions.html from the voiceover's word timings.
//
// Input:  assets/words.json — [{ "text", "start", "end" }, …] in seconds relative to
//         the start of assets/voice.mp3 (scripts/voice.py writes it from edge-tts).
//         When the file is missing, the built-in estimate of the German read is used.
// Output: compositions/captions.html — word groups as timed caption lines: the
//         timeline shows one group at a time, fades it out and hides it again.
//
// Run: node scripts/make-captions.mjs

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

// Must match <audio id="voiceover" data-start="…"> in index.html.
const AUDIO_OFFSET = 0.35;
const CLIP_DURATION = 6;
const MAX_WORDS = 3; // high-energy read: 2-3 words per group
const PAUSE_BREAK = 0.15; // a silence this long ends a group
const LEAD = 0.06; // a group opens just before its first word
const TAIL = 0.16; // and closes just after its last word
const GAP = 0.02; // breathing room between two groups
const MIN_START = 0.12; // a caption at exactly 0 s looks pre-existing
const MIN_DURATION = 0.2;
const KEY_WORDS = new Set(["versteckt"]); // the payoff word gets the accent colour

// The spoken German read, relative to the audio file, used until voice.py has run.
const FALLBACK_WORDS = [
  { text: "Warte", start: 0.03, end: 0.42 },
  { text: "mal", start: 0.43, end: 0.62 },
  { text: "Wenn", start: 0.77, end: 0.95 },
  { text: "du", start: 0.96, end: 1.12 },
  { text: "Haustiere", start: 1.13, end: 1.71 },
  { text: "hast", start: 1.72, end: 1.95 },
  { text: "musst", start: 2.07, end: 2.25 },
  { text: "du", start: 2.26, end: 2.39 },
  { text: "sehen", start: 2.4, end: 2.8 },
  { text: "was", start: 2.9, end: 3.08 },
  { text: "sich", start: 3.09, end: 3.25 },
  { text: "alles", start: 3.26, end: 3.6 },
  { text: "in", start: 3.61, end: 3.73 },
  { text: "deinem", start: 3.74, end: 4.04 },
  { text: "Teppich", start: 4.05, end: 4.47 },
  { text: "versteckt", start: 4.48, end: 4.97 },
];

const round2 = (n) => Math.round(n * 100) / 100;
const f = (n) => round2(n).toFixed(2);
const escapeHtml = (s) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const isKeyWord = (text) => KEY_WORDS.has(text.toLowerCase().replace(/[^\p{L}]/gu, ""));

const wordsPath = join(ROOT, "assets", "words.json");
const source = existsSync(wordsPath)
  ? JSON.parse(readFileSync(wordsPath, "utf8"))
  : FALLBACK_WORDS;

const words = source
  .map((w) => ({
    text: String(w.text ?? w.word ?? "").trim(),
    start: round2(Number(w.start) + AUDIO_OFFSET),
    end: round2(Number(w.end) + AUDIO_OFFSET),
  }))
  .filter(
    (w) =>
      w.text &&
      Number.isFinite(w.start) &&
      Number.isFinite(w.end) &&
      w.end > w.start &&
      w.start < CLIP_DURATION - MIN_DURATION,
  );

if (words.length === 0) {
  throw new Error("No words to caption: assets/words.json is empty.");
}

// 2-3 words per group; a pause of PAUSE_BREAK or more starts a new group.
const groups = [];
let current = [];
for (const word of words) {
  const previous = current[current.length - 1];
  if (previous && (current.length >= MAX_WORDS || word.start - previous.end >= PAUSE_BREAK)) {
    groups.push(current);
    current = [];
  }
  current.push(word);
}
if (current.length) groups.push(current);

// One group on screen at a time: open on its first word, close before the next opens.
const groupStart = (group) =>
  round2(Math.max(MIN_START, Math.min(CLIP_DURATION - MIN_DURATION, group[0].start - LEAD)));

const windows = groups.map((group, i) => {
  const start = groupStart(group);
  const nextStart = i + 1 < groups.length ? groupStart(groups[i + 1]) : Number.POSITIVE_INFINITY;
  const wanted = Math.min(CLIP_DURATION, group[group.length - 1].end + TAIL, nextStart - GAP);
  let end = round2(Math.max(start + MIN_DURATION, wanted));
  end = round2(Math.min(end, CLIP_DURATION));
  return { start, end, duration: round2(end - start) };
});

const groupBlocks = [];
const tweenLines = [];
const keyLines = [];

groups.forEach((group, g) => {
  const id = `cap-${g + 1}`;
  const { start, end } = windows[g];
  const spans = group
    .map((word, k) => {
      const key = isKeyWord(word.text);
      return `<span id="${id}-w${k + 1}" class="cap-word${key ? " is-key" : ""}">${escapeHtml(word.text)}</span>`;
    })
    .join("");

  groupBlocks.push(
    `    <div id="${id}" class="cap-group">\n` +
      `      <div id="${id}-line" class="cap-line">${spans}</div>\n` +
      `    </div>`,
  );

  tweenLines.push(
    `      tl.set("#${id}", { visibility: "visible", opacity: 1 }, ${f(start)});`,
    `      tl.fromTo("#${id}-line", { y: 26, scale: 0.96 }, { y: 0, scale: 1, duration: 0.14, ease: "power3.out" }, ${f(start)});`,
    `      tl.to("#${id}", { opacity: 0, duration: 0.10, ease: "power2.in" }, ${f(end - 0.1)});`,
    `      tl.set("#${id}", { visibility: "hidden", opacity: 0 }, ${f(end)});`,
  );

  group.forEach((word, k) => {
    if (!isKeyWord(word.text)) return;
    keyLines.push(
      `      // key word: ${word.text}`,
      `      tl.to("#${id}-w${k + 1}", { scale: 1.12, duration: 0.12, ease: "power2.out" }, ${f(word.start)});`,
      `      tl.to("#${id}-w${k + 1}", { scale: 1, duration: 0.18, ease: "power2.out" }, ${f(word.start + 0.12)});`,
    );
  });
});

const html = `<template>
  <style>
    #root {
      position: absolute;
      inset: 0;
      pointer-events: none;
    }
    .cap-group {
      position: absolute;
      left: 150px;
      right: 150px;
      bottom: 700px;
      text-align: center;
      opacity: 0;
      visibility: hidden;
    }
    .cap-line {
      display: inline-block;
      padding: 8px 22px 12px;
      border-radius: 18px;
      background: rgba(12, 10, 9, 0.34);
      color: #ffffff;
      font-family: "Montserrat", "Inter", sans-serif;
      font-weight: 900;
      font-size: 54px;
      line-height: 1.06;
      letter-spacing: -0.015em;
      white-space: nowrap;
      text-shadow:
        0 4px 18px rgba(0, 0, 0, 0.55),
        0 1px 3px rgba(0, 0, 0, 0.7);
    }
    .cap-word {
      display: inline-block;
      margin: 0 0.16em;
    }
    .cap-word.is-key {
      color: #ffd84d;
    }
  </style>

  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
    <!-- Generated by scripts/make-captions.mjs from the voiceover word timings. -->

${groupBlocks.join("\n")}
  </div>

  <script>
    (function () {
      window.__timelines = window.__timelines || {};
      const tl = gsap.timeline({ paused: true });

${tweenLines.join("\n")}
${keyLines.length ? "\n" + keyLines.join("\n") + "\n" : ""}
      window.__timelines["captions"] = tl;
    })();
  </script>
</template>
`;

writeFileSync(join(ROOT, "compositions", "captions.html"), html, "utf8");
console.log(
  `Wrote compositions/captions.html (${groups.length} groups, ${words.length} words, source: ${
    existsSync(wordsPath) ? "assets/words.json" : "built-in estimate"
  })`,
);

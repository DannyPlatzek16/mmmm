# Tierhaarroller-Video – 6 s, 9:16, 1080×1920

HyperFrames-Projekt für das vertikale Smartphone-Video. Kostenlose Pipeline, kein
Videomodell-Abo, kein Wasserzeichen:

1. **Stimme** – `scripts/voice.py` erzeugt die deutsche Zeile kostenlos mit Edge TTS
   (`de-DE-SerenaNeural`) und dazu die Wort-Zeitstempel.
2. **Avatar-Clip** – der kostenlose Open-Source-Space
   <https://huggingface.co/spaces/victor/LongCat-Video-Avatar-1.5> macht aus dem
   Referenzbild der Frau und `assets/voice.mp3` einen ca. 6 s langen Sprech-Clip.
3. **Komposition** – `index.html` (Hochformat, 6 s) mit `compositions/shot.html`
   (Fußmaterial + Handheld-Push-in) und `compositions/captions.html` (Untertitel als
   Overlay, eine Wortgruppe nach der anderen, Schlüsselwort farbig).
4. **Rendern** – HyperFrames prüft und exportiert die MP4.

## Dateien

| Pfad                             | Inhalt                                                        |
| -------------------------------- | ------------------------------------------------------------- |
| `index.html`                     | Wurzel-Komposition: Szenen, Stimme, 6 s / 1080×1920            |
| `compositions/shot.html`         | Avatar-Video vollflächig, Kamera-Push zum Produkt              |
| `compositions/captions.html`     | Untertitel-Gruppen (aus `scripts/make-captions.mjs` erzeugt)   |
| `scripts/voice.py`               | deutsche Stimme + `assets/words.json` (kostenlos)              |
| `scripts/make-captions.mjs`      | Wort-Zeitstempel → Untertitel-Timings                          |
| `.github/workflows/render.yml`   | rendert auf GitHub Actions und legt die MP4 als Artifact ab    |
| `assets/`                        | Referenzbilder, Stimme, Avatar-Clip (siehe `assets/README.md`) |

## Was noch hinein muss

Nichts mehr von Hand: Der Workflow erzeugt die Stimme, ruft den kostenlosen
LongCat-Video-Avatar-Space per API auf (`scripts/avatar.py`), legt dessen Ergebnis
als `assets/avatar.mp4` ab und rendert die MP4. Der Space läuft auf ZeroGPU ohne
Kosten; für einen einzelnen Aufruf verlangt er aber eine Anmeldung – ein kostenloses
Hugging-Face-Konto genügt. Dessen Lese-Token (Settings → Access Tokens → Read) als
GitHub-Repository-Secret `HF_TOKEN` hinterlegen (Repo → Settings → Secrets and
variables → Actions → New repository secret); ohne Token bricht der Avatar-Schritt
mit „requested GPU duration (480s) is larger than the maximum allowed" ab.
Falls die Warteschlange oder das Kontingent streikt, kann man den Space auch im
Browser öffnen (<https://huggingface.co/spaces/victor/LongCat-Video-Avatar-1.5>),
dort `assets/woman-reference.png` und `assets/voice.mp3` hochladen, das Video
herunterladen und als `assets/avatar.mp4` committen.

Die Referenzbilder liegen in `assets/` (`woman-reference.png` und die
Produktaufnahmen `product-reference*.png`).

Die Stimme kann man vorher schon ohne Rechner erzeugen: Workflow auf GitHub starten,
das Artifact `voiceover` enthält `voice.mp3`.

## Auf dem Rechner

```bash
pip install edge-tts
python scripts/voice.py                # assets/voice.mp3 + assets/words.json
node scripts/make-captions.mjs         # compositions/captions.html neu timen
npx hyperframes check                  # Komposition prüfen
npx hyperframes render --output out/pet-hair-remover-9x16.mp4 --quality delivery
```

## Ohne Rechner (GitHub Actions)

1. Änderungen in der App committen und pushen.
2. Auf GitHub **Actions → „Render pet-hair video (9:16, 6 s)“ → Run workflow**.
3. Nach dem Lauf das Artifact `pet-hair-remover-9x16` herunterladen – das ist die MP4.

Der Workflow bricht mit klarer Meldung ab, solange `assets/avatar.mp4` fehlt.

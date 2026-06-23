# notetaker

Turn one lecture-slide PDF into a Markdown study note written in your personal
note-taking voice, plus an `images/` folder of figures cropped straight from the
slides. Each run also writes a **self-contained `.html`** (images embedded) that
you open in a browser and copy straight into OneNote — see *Paste into OneNote*.

```
# run it and paste/drag the PDF path when prompted:
notetaker

# …or pass the path directly:
notetaker "path/to/lecture.pdf" [--output-dir output] [--model MODEL_NAME]
```

Installed as a package, `notetaker` is a console command. `python -m notetaker`
works too. (See *Setup* below for the one-time `pip install -e .`.)

## The core design

The LLM **never touches pixel coordinates.** Deterministic code (PyMuPDF) finds
every slide's text and the real bounding box of every embedded image; the LLM
only ever *chooses* among those pre-found options. So an image in the note is
always either a real embedded-image crop or a full-slide screenshot — never
anything inferred from pixels.

| Step | Who | What |
|------|-----|------|
| 1. Extract | PyMuPDF (deterministic) | Per slide: `get_text()` + every embedded image's bbox/size. |
| 2. Decide  | OpenAI (one call) | Which slides earn a place; per slide pick text / text+`embedded:N` / text+`full`; write the prose in your voice. Schema-guaranteed via Structured Outputs. |
| 3. Render  | PyMuPDF (deterministic) | `full` → whole page @2.5×; `embedded:N` → re-derive that bbox, pad ~8pt, clip-render @4×. |
| 4. Assemble | code | Walk the blocks → Markdown with `![](images/…)` links. |

If the model ever names an embedded index that doesn't exist (or one whose
bounding box isn't actually on the visible page), rendering falls back to a
full-page screenshot and prints a warning — it never crashes.

## Setup (macOS)

Requires Python 3.11+.

```bash
# 1. Python (skip if you already have a recent python3)
brew install python

# 2. From this project folder: virtual env + install the package (editable)
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"   # drop [dev] if you don't need pytest

# 3. Your OpenAI API key (the tool fails fast with a clear message if unset)
#    Easiest: edit the gitignored .env file and paste your key after OPENAI_API_KEY=
#    Or export it (add to ~/.zshrc to persist):
export OPENAI_API_KEY='sk-...'
```

The `.env` file is read automatically at startup (via `python-dotenv`). A real
exported `OPENAI_API_KEY` always takes precedence over `.env`, and `.env` is
gitignored so your key never gets committed.

## Run it

Just run it and paste (or drag-and-drop) the lecture PDF path when prompted:

```bash
notetaker
# Path to the lecture PDF (you can drag it into the terminal): path/to/Lecture 5 - EBM.pdf
```

Or pass the path directly as an argument:

```bash
notetaker "path/to/Lecture 5 - EBM.pdf"
```

### Style examples (the voice)

Style examples default to `style_examples/default/`, which ships with the
project (the author's own hand-written notes), so a fresh clone produces notes
in that voice out of the box. To use **your** voice, drop a few of your own notes
into a sibling folder and point `--style-dir` at it:

```bash
notetaker "lecture.pdf" --style-dir style_examples/mine
```

The more real notes you add over time, the closer the voice gets — curate them by
hand, the tool never edits them. See [`style_examples/README.md`](style_examples/README.md).

## Output

```
output/
└── Lecture 5 - EBM/
    ├── Lecture 5 - EBM.md          # the note (Markdown — for editing / preview)
    ├── Lecture 5 - EBM.html        # self-contained twin (images embedded) for OneNote
    └── images/
        ├── 01_slide05.png          # NN = render order, slideMM = source slide
        └── 02_slide10.png
```

The `.md` is plain, portable Markdown (standard `![caption](images/…)` links). The
`.html` is the same note rendered to one standalone file with every image inlined
as a base64 data URI — nothing points at the `images/` folder, so it survives a
clipboard copy into OneNote.

A run prints a summary: slides in, blocks out, which slides were skipped (one-line
reasons land in an italic closing line of the note itself), and the token
counts + estimated cost for the run.

## Paste into OneNote (macOS)

Copying from the VS Code Markdown preview does **not** work — the clipboard keeps
relative image paths OneNote can't resolve, so the figures drop out. Use the
generated `.html` instead:

1. Open it in a browser — `open "output/<lecture>/<lecture>.html"` (or double-click it).
2. Select all (`⌘A`), copy (`⌘C`).
3. Click into your OneNote page and paste (`⌘V`).

The images are embedded in the HTML, so they come across **with** the text in a
single paste — no inserting pictures one by one. Safari and Chrome both work.

## Model choice (and why)

- **Default model: `gpt-5.4`** (override with `--model`). It gives the best voice
  and slide-selection judgment for this note-writing task. As of **2026-06-19**
  OpenAI lists it at **$2.50 / $15** per 1M input/output tokens — a typical
  lecture run is well under $0.10. For cheaper bulk runs (e.g. regenerating a
  whole semester) drop to `--model gpt-5.4-mini` ($0.75 / $4.50), which also
  supports Structured Outputs and produces a leaner note; the GPT-5.5 flagship
  ($5 / $30) is overkill here. All three share a 400K-token context window that
  comfortably fits the slide data plus every style example in one call. (Pin a
  dated snapshot via `--model gpt-5.4-<snapshot>` if you want reproducibility.)
- **SDK: `openai` 2.43.0**, using `client.chat.completions.parse(response_format=Note)`
  — the Structured Outputs helper that takes a Pydantic model and returns either a
  schema-valid object or a typed refusal, so the output is guaranteed by the API,
  not parsed out of free text. Both `chat.completions.parse` and the newer
  `responses.parse` exist in this SDK version; I used `chat.completions.parse`
  because it's the most stable, widely-documented structured-outputs path and is
  the idiom the build spec named.

Model names and prices move fast — these were verified against
`developers.openai.com` on 2026-06-19. If a name 404s later, just pass a current
one with `--model`; nothing else needs to change.

## What's out of scope (v1)

No OneNote API integration (output stops at Markdown + images), no OCR fallback
for scanned PDFs, no vision-based crop guessing, and no batch mode — one PDF in,
one note out. Loop the shell yourself for a whole course.

## Errors it handles cleanly

- `OPENAI_API_KEY` unset → message + exit, before any network call.
- Input missing / not a PDF / no text layer anywhere (i.e. a scan) → message + exit.
- LLM response that fails schema validation → prints the raw detail, exits
  non-zero, writes no partial output.

You may also see a harmless `MuPDF error: ... structure tree` line on some
PowerPoint-exported PDFs — it's an informational tagging warning from the PDF
library, not a failure; the note is still produced.

## Project layout

```
src/notetaker/        # the package, one module per pipeline step
  extraction.py       # Step 1 — PDF text + embedded-image bboxes
  prompts.py          # Step 2 inputs — system prompt + message assembly
  llm.py              # Step 2 — the single Structured-Outputs call
  rendering.py        # Step 3 — full-page / cropped PNG rendering
  assembly.py         # Steps 4 & 5 — Markdown + self-contained HTML
  cli.py              # argument parsing + run orchestration
  config.py models.py errors.py auth.py summary.py
tests/                # one test module per package module
style_examples/       # committed style sets (default/ ships; add your own)
```

## Tests

The deterministic core (PDF extraction, image rendering, ref parsing, Markdown
assembly, error handling, the hallucination guard) is covered under `tests/` — no
API key needed. The live LLM call (it needs a key and a network round-trip) is
the one part not unit-tested; everything around it is.

```bash
pip install -e ".[dev]"   # installs pytest
python -m pytest -q
```

Some tests assert against the author's **specific lecture decks** (exact page
counts, the text on a given slide, a particular figure's bounding box). Those
PDFs are not committed, so those tests **skip** with a message telling you what
to drop where — drop the named decks into `tests/fixtures/` to run the full
suite. See [`tests/fixtures/README.md`](tests/fixtures/README.md). The pure-logic
tests run regardless.

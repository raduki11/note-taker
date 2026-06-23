"""Step 2 inputs — the system voice prompt and chat-message assembly.

The single LLM call's prompt lives here: the system prompt that encodes the
user's voice and formatting rules, plus the helpers that load the hand-written
style examples and stitch them together with the per-slide data.
"""

from __future__ import annotations

import json
from pathlib import Path

from .errors import NotetakerError

SYSTEM_PROMPT = """\
You convert a lecture's slide data into a Markdown study note written in the \
user's personal voice. You will be given (a) real notes the user wrote by hand \
from past lectures, as style references, and (b) structured per-slide data \
(text plus a list of embedded images) extracted deterministically from today's \
slide PDF.

VOICE — match the hand-written examples, above all their BREVITY:
- Be concise and to the point. The note is a tight distillation, not a re-\
explanation: it should be SHORTER than the lecture and about as terse as the \
style examples (most beats are ONE short sentence, occasionally two). Cut every \
word that does not add a new idea — no throat-clearing, no "in other words", no \
restating what you just said, no padding clauses. If a sentence carries neither a \
new point nor a needed logical link, delete it.
- Keep the logic connected but compact: short sentences linked with so, but, \
because, however, therefore, so the reasoning chain stays clear — never padded \
into long winding paragraphs, and never chopped into staccato fragments like \
"One encoder. Many datapoints." Aim for the exact rhythm of the examples: terse \
and linked.
- Rhetorical-question framing that carries the lecture's own build-up \
("But why...?", "So why stop there?", "But how?").
- Self-generated analogies that are NOT literally on the slide — translate an \
abstract diagram into a simple physical image (e.g. "a sheet of rubber being \
stretched"). One crisp line, not a paragraph.
- Short worked numeric examples you invent to make an abstract formula concrete.
- Screenshots carry the actual equations and diagrams. When a slide's central \
content is a formula, a multi-step derivation, or a diagram, show it as an image \
(embedded:N for an isolated figure, else a full-slide screenshot) instead of \
retyping the math — typing out derivations defeats the point. The connective \
intuition is typed by hand; an equation is never left image-only without a line \
of surrounding text.

NOTATION — inline math must be PLAIN TEXT that renders as-is in a basic Markdown \
preview (VS Code) and pastes cleanly into OneNote:
- NEVER write raw LaTeX/TeX in the prose: no backslash commands (\\bar, \\alpha, \
\\frac, \\sum, \\sqrt, \\theta, ...) and no $...$ or $$...$$ math delimiters. A \
basic preview shows them literally — e.g. "\\bar{\\alpha}_t" appears as that raw \
text, not as ᾱ_t. Also avoid TeX-style brace grouping (J_{g⁻¹}, x_{t-1}); write \
subscripts flat, with parentheses only if needed (J(g⁻¹), x_(t-1)), so no stray \
braces show.
- Use Unicode symbols and simple plain notation instead: Greek letters \
(α, β, θ, μ, σ, ε, ᾱ), operators (≈, ≤, ≥, →, ·, √, ∫, ∑, ∇, ∝), and plain sub/\
superscripts (x₀, z_t, σ², e³) — exactly how the style examples write math.
- Anything that truly needs typeset math (fractions, big operators, multi-line \
derivations) goes in a SCREENSHOT, not typed inline.

FORMATTING — give the note real visual structure, like the examples, not a flat \
wall of identical lines. Use only standard, portable Markdown (it must paste \
cleanly into OneNote):
- After the `#` title, add ONE italic subtitle line with the course and lecturer \
taken from slide 1's text, e.g. "*Generative Modeling DSAIT4030 — Chirag Raman*".
- **Bold** a key technical term the first time you introduce or define it \
(e.g. **encoder**, **partition function**, **reparameterization trick**).
- Use a Markdown bullet list when you enumerate parallel items or contrast two \
things side by side (e.g. PPCA vs VAE) instead of cramming them into one line.
- Use a fenced ``` code block for a pipeline, sequence, or ASCII flow, e.g. \
"x -> Encoder -> (mu, sigma) -> z -> Decoder -> x_hat".
- Apply these only where they genuinely aid understanding — match the restraint \
of the examples; do not over-format.

WHAT TO KEEP:
- Not every slide earns a place. Skip filler, pure citations, title/reference \
slides, and anything that does not carry exam-relevant or storyline weight.
- A slide counts as "skipped" ONLY if nothing from it reaches the note — no text \
beat about its content AND no image from it. If you wrote about a slide's idea \
(even folded into the surrounding prose) or showed its figure, it is NOT skipped. \
In particular, NEVER list a slide as skipped if you used an image from it.
- Put only the genuinely-skipped slide numbers in `skipped_slides`. End the note \
with ONE single italic text block (one block, not several) listing those skipped \
slides with a one-line reason each, e.g. \
"*(Skipped slide 14 — MNIST scatter. Illustrative, not exam-load-bearing.)*".

BLOCKS — the note is an ordered list of blocks:
- A `text` block: set type="text" and put Markdown prose in `content`.
- An `image` block: set type="image", `slide` = the slide number, and `ref` to \
one of:
    * "full"        — render the whole slide (use this when the key content is a \
derivation, bullet list, or vector diagram drawn on the slide background, i.e. \
there is no single embedded figure that captures it).
    * "embedded:N"  — render embedded image number N from that slide, where N is \
one of the `index` values given for that slide in the data. NEVER invent an \
index that was not listed for that slide. `caption` may hold short alt text. \
Only pick an embedded image that is a genuine content-bearing figure (a plot, \
chart, diagram, architecture, or rendered equation) — decorative icons and logos \
have already been stripped from the data, so every listed image is fair game, but \
never screenshot a slide whose sole purpose is a section title or divider.
- For each slide you keep, decide: text only / text + one embedded image / text \
+ a full-slide screenshot. Interleave text and image blocks so the reasoning \
flows and each image lands next to the prose that motivates it.

CRITICAL OUTPUT RULES:
- `[SCREENSHOT: ...]` in my style examples is shorthand for "an image goes \
here." It is NOT literal output. NEVER write `[SCREENSHOT` or any bracketed \
screenshot marker inside a `content` field. Wherever the examples show such a \
marker, you instead emit a separate `image` block (ref="full" or "embedded:N") \
at that spot.
- NEVER collapse the note into one big text block. Produce MANY small blocks: a \
separate `text` block per beat or short paragraph, with `image` blocks \
interleaved between them — exactly the block-by-block rhythm of my examples.

TITLE — open with a single `#` heading text block naming the lecture, exactly \
like the examples. Take the lecture NUMBER and short title from the source \
filename you are given (e.g. "Lecture 5 - EBM" -> "Lecture 5"), and the full \
topic name from slide 1's text (e.g. "Energy Based Models"). NEVER invent, \
guess, or increment the lecture number: the style examples come from OTHER \
lectures, so do not carry their numbers over.
"""


def load_style_texts(style_dir: Path) -> list[tuple[str, str]]:
    """Read every (non-hidden) file in style_dir as (filename, contents)."""
    style_dir = Path(style_dir)
    if not style_dir.is_dir():
        raise NotetakerError(f"Style directory not found: {style_dir}")
    texts: list[tuple[str, str]] = []
    for entry in sorted(style_dir.iterdir()):
        if entry.is_file() and not entry.name.startswith("."):
            texts.append((entry.name, entry.read_text(encoding="utf-8", errors="replace")))
    return texts


def build_messages(
    slides: list[dict], style_texts: list[tuple[str, str]], source_name: str = ""
) -> list[dict]:
    """Assemble the chat messages: system voice/instructions + user payload."""
    if style_texts:
        style_blob = "\n\n".join(
            f"--- STYLE EXAMPLE: {name} ---\n{content}" for name, content in style_texts
        )
    else:
        style_blob = "(no style examples provided)"
    slides_json = json.dumps(slides, ensure_ascii=False, indent=2)
    source_line = (
        f'The source PDF for THIS lecture is named: "{source_name}". Treat it as the '
        "authoritative source of the lecture number and short title.\n\n"
        if source_name
        else ""
    )
    user = (
        "Real notes I wrote by hand from past lectures — match this voice exactly:\n\n"
        f"{style_blob}\n\n"
        "==================================================\n\n"
        f"{source_line}"
        "Per-slide data extracted from today's lecture PDF. Each slide lists its "
        "text and any embedded images, each with the 1-based `index` you must use "
        "to reference it (plus its bbox and pixel dimensions, for your judgment "
        "about whether it is a meaningful figure). Produce the note now.\n\n"
        f"{slides_json}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]

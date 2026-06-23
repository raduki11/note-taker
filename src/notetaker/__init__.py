"""notetaker — turn one lecture-slide PDF into a Markdown note in your style.

Pipeline (see buildkit/BUILD_PROMPT.md for the full spec):

    Step 1  Deterministic extraction (PyMuPDF only) — text + embedded-image bboxes.
    Step 2  One LLM call (OpenAI Structured Outputs) — selects what to keep and
            which image option to show. The LLM NEVER touches pixel coordinates;
            it only chooses among image options that Step 1 already found.
    Step 3  Deterministic rendering (PyMuPDF only) — full-page or cropped images.
    Step 4  Assemble the Markdown.
    Step 5  Self-contained HTML twin (images embedded) for pasting into OneNote.

The public CLI entry point is ``notetaker.cli.main``.
"""

__version__ = "0.1.0"

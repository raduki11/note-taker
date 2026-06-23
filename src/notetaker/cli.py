"""Command-line interface and run orchestration.

Parses arguments, resolves the (optionally interactive) PDF path, then walks the
five pipeline steps in order. The single LLM call happens before any file is
written, so a schema failure leaves no partial output behind.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from .assembly import (
    assemble_markdown,
    markdown_to_standalone_html,
    screenshot_placeholder_blocks,
)
from .auth import load_dotenv_if_present, require_api_key
from .config import DEFAULT_MODEL, DEFAULT_STYLE_DIR
from .errors import NotetakerError
from .extraction import extract_slides, has_text_layer, open_input_pdf
from .llm import generate_note
from .prompts import load_style_texts
from .rendering import render_all
from .summary import print_summary


def clean_path(raw: str) -> str:
    """Tidy a pasted / drag-dropped path: trim, strip wrapping quotes, unescape '\\ '."""
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        s = s[1:-1]
    s = s.replace("\\ ", " ")  # macOS drag-and-drop escapes spaces with a backslash
    return s.strip()


def resolve_pdf_path(pdf_arg: Optional[str]) -> str:
    """Return the PDF path, prompting interactively if it wasn't given on the CLI."""
    if pdf_arg:
        return clean_path(pdf_arg)
    try:
        entered = input("Path to the lecture PDF (you can drag it into the terminal): ")
    except EOFError:
        entered = ""
    path = clean_path(entered)
    if not path:
        raise NotetakerError("No PDF path provided.")
    return path


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="notetaker",
        description="Turn one lecture-slide PDF into a Markdown note in your style.",
    )
    parser.add_argument(
        "pdf",
        nargs="?",
        default=None,
        help="path to the lecture-slide PDF (if omitted, you'll be prompted to paste it)",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="directory for output notes (default: output)",
    )
    parser.add_argument(
        "--style-dir",
        default=DEFAULT_STYLE_DIR,
        help=f"directory of hand-written style examples (default: {DEFAULT_STYLE_DIR})",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"OpenAI model to use (default: {DEFAULT_MODEL})",
    )
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> None:
    # 0. Pick up OPENAI_API_KEY from a local .env if present (exported vars win).
    load_dotenv_if_present()

    # 1. Fail fast on a missing key, before any network use.
    api_key = require_api_key()

    # 2. Step 1 — deterministic extraction.
    pdf_path = Path(resolve_pdf_path(args.pdf))
    doc = open_input_pdf(pdf_path)
    slides = extract_slides(doc)
    if not has_text_layer(slides):
        raise NotetakerError(
            f"{pdf_path} has no extractable text layer (a scan?). "
            "OCR is out of scope for v1."
        )

    style_texts = load_style_texts(args.style_dir)

    # 3. Step 2 — the one LLM call. Done before any file is written so a schema
    #    failure leaves no partial output.
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    note, usage = generate_note(client, args.model, slides, style_texts, pdf_path.stem)

    leaked = screenshot_placeholder_blocks(note)
    if leaked:
        print(
            f"warning: the model wrote literal [SCREENSHOT: ...] placeholder text in "
            f"{len(leaked)} block(s) instead of real image blocks, so the note is "
            f"likely missing figures. Re-run to regenerate (output is non-deterministic).",
            file=sys.stderr,
        )

    # 4. Steps 3 & 4 — render images, then assemble the Markdown.
    lecture_stem = pdf_path.stem
    lecture_dir = Path(args.output_dir) / lecture_stem
    lecture_dir.mkdir(parents=True, exist_ok=True)
    rendered = render_all(doc, note, lecture_dir)
    md = assemble_markdown(note, rendered)
    md_path = lecture_dir / f"{lecture_stem}.md"
    md_path.write_text(md, encoding="utf-8")

    # Step 5 — a self-contained HTML twin with images embedded, for OneNote.
    html_doc = markdown_to_standalone_html(md, lecture_dir, lecture_stem)
    html_path = lecture_dir / f"{lecture_stem}.html"
    html_path.write_text(html_doc, encoding="utf-8")

    print_summary(slides, note, usage, args.model, md_path, html_path)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        run(args)
    except NotetakerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

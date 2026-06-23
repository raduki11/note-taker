"""Step 4 & 5 — assemble the Markdown and its self-contained HTML twin.

Step 4 walks the blocks in order into a Markdown document. Step 5 renders that
Markdown into one standalone HTML file with images inlined as base64, so the
note can be copy-pasted into OneNote with its figures intact. Also houses the
screenshot-placeholder leak detector used to warn about degraded runs.
"""

from __future__ import annotations

import base64
import html
import mimetypes
import re
from pathlib import Path

from .models import Note


# --------------------------------------------------------------------------- #
# Step 4 — assemble the Markdown
# --------------------------------------------------------------------------- #
def assemble_markdown(note: Note, rendered: dict[int, str]) -> str:
    """Walk blocks in order; text → paragraph, image → ![caption](path)."""
    parts: list[str] = []
    for i, block in enumerate(note.blocks):
        if block.type == "text":
            parts.append((block.content or "").strip())
        else:  # image
            path = rendered.get(i, "")
            caption = block.caption or ""
            parts.append(f"![{caption}]({path})")
    return "\n\n".join(p for p in parts if p) + "\n"


# --------------------------------------------------------------------------- #
# Step 5 — self-contained HTML (images embedded) for pasting into OneNote
# --------------------------------------------------------------------------- #
_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
          line-height: 1.5; max-width: 820px; margin: 2rem auto; padding: 0 1rem;
          color: #1a1a1a; }}
  h1 {{ font-size: 1.6rem; }}
  img {{ max-width: 100%; height: auto; display: block; margin: 0.6rem 0; }}
  pre {{ background: #f4f4f4; padding: 0.75rem; overflow-x: auto; }}
  code {{ font-family: "SFMono-Regular", Menlo, Consolas, monospace; }}
  em {{ color: #555; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def _inline_images_as_base64(html_text: str, base_dir: Path) -> str:
    """Replace <img src="relative/path"> with a base64 data URI.

    Relative image paths do not survive a clipboard copy into OneNote, but an
    embedded data URI does — so the exported HTML is fully self-contained.
    """

    def repl(match: "re.Match[str]") -> str:
        src = match.group(1)
        if src.startswith("data:"):
            return match.group(0)
        img_path = base_dir / src
        if not img_path.exists():
            return match.group(0)
        mime = mimetypes.guess_type(str(img_path))[0] or "image/png"
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        return f'src="data:{mime};base64,{b64}"'

    return re.sub(r'src="([^"]+)"', repl, html_text)


def _space_out_blocks(html_body: str) -> str:
    """Insert an empty paragraph between adjacent top-level blocks.

    OneNote collapses the gaps between consecutive <p>/<h*>/<ul>/<pre> elements on
    paste, turning the note into a wall of text. An explicit empty paragraph
    between blocks restores the blank-line breathing room.
    """
    boundary = re.compile(
        r"(</(?:p|h[1-6]|ul|ol|pre|blockquote|table)>)\s*\n"
        r"(?=<(?:p|h[1-6]|ul|ol|pre|blockquote|table|img)\b)"
    )
    return boundary.sub(r"\1\n<p>&nbsp;</p>\n", html_body)


def markdown_to_standalone_html(md_text: str, base_dir: Path, title: str) -> str:
    """Render the note's Markdown to one self-contained HTML document.

    Images are inlined as base64 data URIs so copy-pasting the rendered page into
    OneNote carries the figures along with the text.
    """
    import markdown as md_lib

    body = md_lib.markdown(
        md_text, extensions=["fenced_code", "tables", "sane_lists"]
    )
    body = _space_out_blocks(body)
    body = _inline_images_as_base64(body, Path(base_dir))
    return _HTML_TEMPLATE.format(title=html.escape(title), body=body)


def screenshot_placeholder_blocks(note: Note) -> list[int]:
    """Indices of text blocks that leaked a literal [SCREENSHOT: ...] marker.

    The style examples use that shorthand to mark where an image goes. If it
    shows up in the model's output, the model wrote placeholder text instead of
    real image blocks — a degraded run worth warning about.
    """
    return [
        i
        for i, b in enumerate(note.blocks)
        if b.type == "text" and b.content and "[SCREENSHOT:" in b.content.upper()
    ]

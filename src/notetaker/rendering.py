"""Step 3 — deterministic rendering (PyMuPDF only).

Turns the model's image blocks into PNGs. A full-page screenshot is the
universal fallback: any malformed ref, missing embedded index, or off-page bbox
degrades gracefully to a full render plus a stderr warning, so this never
crashes the run.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF

from .config import BBOX_PAD_PT, EMBEDDED_ZOOM, FULL_PAGE_ZOOM
from .models import Block, Note


def parse_ref(ref: Optional[str]) -> tuple[str, Optional[int]]:
    """Parse an image ref into ("full", None) or ("embedded", N).

    Raises ValueError for anything malformed so the renderer can fall back.
    """
    if ref == "full":
        return ("full", None)
    if isinstance(ref, str) and ref.startswith("embedded:"):
        n_str = ref.split(":", 1)[1]
        if n_str.isdigit():
            return ("embedded", int(n_str))
    raise ValueError(f"Unrecognized image ref: {ref!r}")


def render_block_image(doc: fitz.Document, block: Block, lecture_dir: Path, seq: int) -> str:
    """Render one image block to a PNG, returning its relative path.

    Saves to <lecture_dir>/images/NN_slideMM.png and returns "images/NN_slideMM.png".
    A full-page screenshot is the universal fallback: an unrecognized ref, an
    embedded index that does not exist, or a bbox with no usable on-page area all
    degrade gracefully to a full render plus a stderr warning. This never crashes.
    """
    slide = block.slide
    page = doc[slide - 1]
    images_dir = Path(lecture_dir) / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    name = f"{seq:02d}_slide{slide:02d}.png"
    out_path = images_dir / name
    rel_path = f"images/{name}"

    def render_full() -> str:
        pix = page.get_pixmap(matrix=fitz.Matrix(FULL_PAGE_ZOOM, FULL_PAGE_ZOOM))
        pix.save(str(out_path))
        return rel_path

    try:
        kind, n = parse_ref(block.ref)
    except ValueError:
        print(
            f"warning: slide {slide} image ref {block.ref!r} is unrecognized; "
            f"falling back to a full-page screenshot.",
            file=sys.stderr,
        )
        return render_full()

    if kind == "full":
        return render_full()

    # kind == "embedded" — re-derive the bbox deterministically, same indexing
    # as Step 1, and clip-render it.
    page_images = page.get_images(full=True)
    if n < 1 or n > len(page_images):
        print(
            f"warning: slide {slide} has no embedded image #{n} "
            f"(only {len(page_images)} present); falling back to a full-page screenshot.",
            file=sys.stderr,
        )
        return render_full()

    xref = page_images[n - 1][0]
    rects = page.get_image_rects(xref)
    clip = None
    if rects:
        bbox = fitz.Rect(rects[0])
        clip = fitz.Rect(
            bbox.x0 - BBOX_PAD_PT,
            bbox.y0 - BBOX_PAD_PT,
            bbox.x1 + BBOX_PAD_PT,
            bbox.y1 + BBOX_PAD_PT,
        )
        clip.intersect(page.rect)  # keep only the part that is actually on the page

    if clip is None or clip.is_empty or clip.is_infinite or clip.get_area() <= 0:
        print(
            f"warning: embedded image #{n} on slide {slide} has no usable on-page "
            f"bounding box; falling back to a full-page screenshot.",
            file=sys.stderr,
        )
        return render_full()

    pix = page.get_pixmap(matrix=fitz.Matrix(EMBEDDED_ZOOM, EMBEDDED_ZOOM), clip=clip)
    pix.save(str(out_path))
    return rel_path


def render_all(doc: fitz.Document, note: Note, lecture_dir: Path) -> dict[int, str]:
    """Render every image block in order. Returns {block_index: relative_path}.

    The images directory is wiped first so a re-run never leaves orphan PNGs from
    a previous run (block counts and sequence numbers shift between runs).
    """
    images_dir = Path(lecture_dir) / "images"
    if images_dir.exists():
        shutil.rmtree(images_dir)
    rendered: dict[int, str] = {}
    seq = 0
    for i, block in enumerate(note.blocks):
        if block.type == "image":
            seq += 1
            rendered[i] = render_block_image(doc, block, lecture_dir, seq)
    return rendered

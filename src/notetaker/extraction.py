"""Step 1 — deterministic extraction (PyMuPDF only).

One JSON-serializable record per page: text plus embedded-image bboxes. The LLM
never touches pixel coordinates; it only chooses among the image options found
here.
"""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF

from .config import DECOR_MIN_AREA_FRAC
from .errors import NotetakerError


def open_input_pdf(path: Path) -> fitz.Document:
    """Open and validate the input PDF, or raise NotetakerError."""
    path = Path(path)
    if not path.exists():
        raise NotetakerError(f"Input file not found: {path}")
    try:
        doc = fitz.open(path)
    except Exception as exc:  # malformed / unreadable file
        raise NotetakerError(f"Could not open {path} as a PDF: {exc}") from exc
    if not doc.is_pdf:
        raise NotetakerError(f"Not a PDF file: {path}")
    return doc


def is_decorative_image(area_frac: float) -> bool:
    """True for clip-art too small to be a real figure (logos, divider icons)."""
    return area_frac < DECOR_MIN_AREA_FRAC


def extract_slides(doc: fitz.Document) -> list[dict]:
    """One JSON-serializable record per page: text + embedded-image bboxes.

    Follows the spec's extraction loop exactly. Vector-drawn diagrams and
    equations rendered as PDF operators are deliberately NOT isolated — their
    only image option is a full-page screenshot. Decorative clip-art (tiny
    logos / section-divider icons) is dropped here so the model is never offered
    a meaningless crop; the surviving images keep their TRUE 1-based index so the
    renderer's `get_images` indexing stays correct.
    """
    slides: list[dict] = []
    for pno in range(doc.page_count):
        page = doc[pno]
        text = page.get_text("text")
        page_area = page.rect.width * page.rect.height
        images: list[dict] = []
        for idx, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            rects = page.get_image_rects(xref)
            if not rects:
                continue
            bbox = rects[0]  # first instance is fine
            area_frac = (bbox.width * bbox.height) / page_area if page_area else 0.0
            if is_decorative_image(area_frac):
                continue  # drop decorative clip-art; keep true `idx` on the rest
            images.append(
                {
                    "index": idx,
                    "bbox": [bbox.x0, bbox.y0, bbox.x1, bbox.y1],
                    "width": img[2],
                    "height": img[3],
                }
            )
        slides.append({"slide": pno + 1, "text": text, "images": images})
    return slides


def has_text_layer(slides: list[dict]) -> bool:
    """True if any slide has extractable text (document-wide check).

    A single image-only slide is normal; only a document with no text anywhere
    (e.g. a scan) is rejected.
    """
    return any(s["text"].strip() for s in slides)

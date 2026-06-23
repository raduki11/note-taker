"""Output schema (Step 2) — used directly as the Structured Outputs target."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel


class Block(BaseModel):
    type: Literal["text", "image"]
    content: Optional[str] = None  # markdown text; required if type == "text"
    slide: Optional[int] = None    # required if type == "image"
    ref: Optional[str] = None      # "full" or "embedded:N"; required if type == "image"
    caption: Optional[str] = None  # optional short alt text


class Note(BaseModel):
    blocks: list[Block]
    skipped_slides: list[int]

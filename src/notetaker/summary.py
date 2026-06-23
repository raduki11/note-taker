"""Run summary — token usage, a friendly cost estimate, and output paths."""

from __future__ import annotations

from typing import Optional

from .config import PRICING


def estimate_cost(model: str, usage) -> Optional[float]:
    """USD estimate from a usage object, or None if pricing is unknown."""
    if usage is None:
        return None
    rate = None
    for key in sorted(PRICING, key=len, reverse=True):
        if model == key or model.startswith(key):
            rate = PRICING[key]
            break
    if rate is None:
        return None
    in_rate, out_rate = rate
    prompt = getattr(usage, "prompt_tokens", 0) or 0
    completion = getattr(usage, "completion_tokens", 0) or 0
    return prompt / 1e6 * in_rate + completion / 1e6 * out_rate


def print_summary(slides, note, usage, model, md_path, html_path=None) -> None:
    n_text = sum(1 for b in note.blocks if b.type == "text")
    n_img = sum(1 for b in note.blocks if b.type == "image")
    print("\n=== notetaker run summary ===")
    print(f"slides in:   {len(slides)}")
    print(f"blocks out:  {len(note.blocks)}  ({n_text} text, {n_img} image)")
    if note.skipped_slides:
        skipped = ", ".join(str(s) for s in note.skipped_slides)
        print(f"skipped:     {skipped}  (reasons in the note's closing line)")
    else:
        print("skipped:     none")
    if usage is not None:
        prompt = getattr(usage, "prompt_tokens", None)
        completion = getattr(usage, "completion_tokens", None)
        total = getattr(usage, "total_tokens", None)
        print(f"tokens:      prompt={prompt} completion={completion} total={total}")
        cost = estimate_cost(model, usage)
        if cost is not None:
            print(f"est. cost:   ${cost:.4f}  (model {model})")
    print(f"written to:  {md_path}")
    if html_path is not None:
        print(f"for OneNote: {html_path}")
        print("             (open in a browser, ⌘A, ⌘C, then paste into OneNote)")

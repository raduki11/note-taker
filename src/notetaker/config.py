"""Tunable constants: default model, pricing, and rendering thresholds."""

from __future__ import annotations

# Default model. gpt-5.4 gives the best voice/judgment for this note-writing
# task; drop to gpt-5.4-mini with --model for cheaper bulk runs (see README for
# the rationale and current pricing). Both support Structured Outputs.
DEFAULT_MODEL = "gpt-5.4"

# Default style-example directory: committed hand-written notes ship here as the
# out-of-the-box voice. Point --style-dir at a sibling folder (e.g.
# style_examples/mine) to use your own. See style_examples/README.md.
DEFAULT_STYLE_DIR = "style_examples/default"

# (input, output) USD per 1,000,000 tokens. Used only for a friendly cost
# estimate in the run summary; unknown models simply skip the estimate.
PRICING = {
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.4": (2.50, 15.00),
    "gpt-5.5": (5.00, 30.00),
}

FULL_PAGE_ZOOM = 2.5   # full-slide screenshots
EMBEDDED_ZOOM = 4.0    # cropped embedded figures (rendered larger, then clipped)
BBOX_PAD_PT = 8        # padding around an embedded image's bbox, in PDF points

# An embedded image smaller than this fraction of the slide area is treated as
# decorative clip-art (logos, section-divider icons like a lightbulb) and is
# never offered to the model as a figure option. Real figures sit far above this
# floor — across the sample decks, decorations were <=0.7% of the slide while
# every genuine figure was >=2.2%.
DECOR_MIN_AREA_FRAC = 0.015

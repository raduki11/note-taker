"""Step 2 — the single Structured-Outputs LLM call.

The OpenAI client is constructed and passed in by the caller (see cli.run) so
this module never needs to know about API keys or import the SDK at module load.
"""

from __future__ import annotations

from .errors import NotetakerError
from .models import Note
from .prompts import build_messages


def generate_note(client, model: str, slides: list[dict], style_texts, source_name: str = ""):
    """Run the single Structured-Outputs LLM call. Returns (Note, usage)."""
    messages = build_messages(slides, style_texts, source_name)
    try:
        completion = client.chat.completions.parse(
            model=model,
            messages=messages,
            response_format=Note,
        )
    except Exception as exc:
        # Schema-validation failures and API errors both land here. Surface the
        # raw detail for debugging; main() writes no partial output.
        raise NotetakerError(
            f"LLM call failed or response did not match the schema.\n"
            f"  model: {model}\n  detail: {exc}"
        ) from exc

    message = completion.choices[0].message
    if getattr(message, "refusal", None):
        raise NotetakerError(f"The model refused the request: {message.refusal}")
    note = message.parsed
    if note is None:
        raise NotetakerError(
            "The model returned no schema-valid content. Raw response:\n"
            f"{message.content!r}"
        )
    return note, completion.usage

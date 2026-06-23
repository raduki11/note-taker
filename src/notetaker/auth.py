"""Authentication — load a local .env and require the OpenAI API key.

Both helpers run before any network call so a missing key fails fast with a
clear message instead of deep inside the SDK.
"""

from __future__ import annotations

from .errors import NotetakerError


def load_dotenv_if_present() -> None:
    """Load a local .env into the environment if python-dotenv is installed.

    Real environment variables always win — .env only fills what's unset. A
    missing python-dotenv or a missing .env file is a silent no-op, so the tool
    still runs fine from plain exported environment variables.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()  # searches CWD and parents; never overrides an existing var


def require_api_key() -> str:
    """Return OPENAI_API_KEY or raise NotetakerError before any network call."""
    import os

    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise NotetakerError(
            "OPENAI_API_KEY is not set. Put it in a .env file as\n"
            "  OPENAI_API_KEY=sk-...\n"
            "or export it before running:\n"
            "  export OPENAI_API_KEY='sk-...'"
        )
    return key

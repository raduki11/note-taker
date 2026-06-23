"""The single user-facing exception type for the tool."""

from __future__ import annotations


class NotetakerError(Exception):
    """A user-facing error that should print a clear message and exit non-zero."""

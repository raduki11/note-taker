"""Authentication — the OpenAI API-key requirement."""

import pytest

from notetaker import auth
from notetaker.errors import NotetakerError


def test_require_api_key_missing(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(NotetakerError):
        auth.require_api_key()


def test_require_api_key_present(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    assert auth.require_api_key() == "sk-test-123"

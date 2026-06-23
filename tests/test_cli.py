"""CLI — argument defaults and the interactive PDF-path prompt."""

import pytest

from notetaker import cli
from notetaker.errors import NotetakerError


def test_parse_args_defaults():
    args = cli.parse_args([])
    assert args.pdf is None  # optional now; prompted for if missing
    assert args.style_dir == "style_examples/default"
    assert args.model == "gpt-5.4"


def test_clean_path_strips_quotes_and_escapes():
    assert cli.clean_path('  "a/b c.pdf" ') == "a/b c.pdf"
    assert cli.clean_path("'/x/y.pdf'") == "/x/y.pdf"
    # macOS drag-and-drop escapes spaces with a backslash
    assert cli.clean_path("/p/Lecture\\ 5\\ -\\ EBM.pdf") == "/p/Lecture 5 - EBM.pdf"


def test_resolve_pdf_path_uses_arg_without_prompting(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("should not prompt when the path is given on the CLI")

    monkeypatch.setattr("builtins.input", boom)
    assert cli.resolve_pdf_path("foo.pdf") == "foo.pdf"


def test_resolve_pdf_path_prompts_when_missing(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a, **k: '  "my lecture.pdf" ')
    assert cli.resolve_pdf_path(None) == "my lecture.pdf"


def test_resolve_pdf_path_blank_input_raises(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a, **k: "   ")
    with pytest.raises(NotetakerError):
        cli.resolve_pdf_path(None)

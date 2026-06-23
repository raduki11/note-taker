"""Step 2 inputs — style loading, message assembly, and the system prompt."""

from notetaker import prompts as pr


# --------------------------------------------------------------------------- #
# style loading + prompt assembly
# --------------------------------------------------------------------------- #
def test_load_style_texts_reads_files(tmp_path):
    (tmp_path / "a.md").write_text("Style A content")
    (tmp_path / "b.md").write_text("Style B content")
    (tmp_path / ".DS_Store").write_text("junk")
    texts = pr.load_style_texts(tmp_path)
    contents = [c for _, c in texts]
    assert "Style A content" in contents
    assert "Style B content" in contents
    assert all(name != ".DS_Store" for name, _ in texts)


def test_build_messages_includes_slides_and_style():
    slides = [{"slide": 1, "text": "Bayes rule here", "images": []}]
    style = [("ex.md", "MY_UNIQUE_STYLE_MARKER")]
    messages = pr.build_messages(slides, style)
    blob = "\n".join(str(m["content"]) for m in messages)
    assert "Bayes rule here" in blob
    assert "MY_UNIQUE_STYLE_MARKER" in blob
    assert any(m["role"] == "system" for m in messages)


def test_build_messages_includes_source_name():
    # The lecture number lives only in the filename, so it must reach the model.
    slides = [{"slide": 1, "text": "Energy Based Models", "images": []}]
    messages = pr.build_messages(slides, [], source_name="Lecture 5 - EBM")
    blob = "\n".join(str(m["content"]) for m in messages)
    assert "Lecture 5 - EBM" in blob


# --------------------------------------------------------------------------- #
# system prompt encodes the flowing-voice + formatting guidance
# --------------------------------------------------------------------------- #
def test_system_prompt_encodes_concise_voice_and_formatting():
    p = pr.SYSTEM_PROMPT.lower()
    assert "concise" in p
    assert "bullet" in p
    assert "code block" in p


def test_system_prompt_forbids_raw_latex_math():
    p = pr.SYSTEM_PROMPT
    assert "LaTeX" in p
    assert "$...$" in p
    assert "\\bar" in p  # the prompt names \bar among the banned TeX commands

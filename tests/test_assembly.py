"""Step 4 & 5 — Markdown assembly, HTML export, and the placeholder detector."""

from pathlib import Path

from notetaker import assembly as asm
from notetaker.models import Block, Note


# --------------------------------------------------------------------------- #
# assemble_markdown
# --------------------------------------------------------------------------- #
def test_assemble_markdown_text_block():
    note = Note(blocks=[Block(type="text", content="Hello world.")], skipped_slides=[])
    assert "Hello world." in asm.assemble_markdown(note, {})


def test_assemble_markdown_image_block():
    note = Note(
        blocks=[Block(type="image", slide=1, ref="full", caption="A diagram")],
        skipped_slides=[],
    )
    md = asm.assemble_markdown(note, {0: "images/01_slide01.png"})
    assert "![A diagram](images/01_slide01.png)" in md


def test_assemble_markdown_preserves_order():
    note = Note(
        blocks=[
            Block(type="text", content="First."),
            Block(type="image", slide=1, ref="full", caption="Fig"),
            Block(type="text", content="Last."),
        ],
        skipped_slides=[],
    )
    md = asm.assemble_markdown(note, {1: "images/01_slide01.png"})
    assert md.index("First.") < md.index("01_slide01.png") < md.index("Last.")


# --------------------------------------------------------------------------- #
# screenshot-placeholder leak detector
# --------------------------------------------------------------------------- #
def test_screenshot_placeholder_blocks_detects_literal_marker():
    note = Note(
        blocks=[
            Block(type="text", content="Intro text."),
            Block(type="text", content="Look here.\n[SCREENSHOT: slide 3 the thing]"),
        ],
        skipped_slides=[],
    )
    assert asm.screenshot_placeholder_blocks(note) == [1]


def test_screenshot_placeholder_blocks_none_when_clean():
    note = Note(
        blocks=[
            Block(type="text", content="Clean prose, no markers."),
            Block(type="image", slide=1, ref="full"),
        ],
        skipped_slides=[],
    )
    assert asm.screenshot_placeholder_blocks(note) == []


# --------------------------------------------------------------------------- #
# self-contained HTML export (for pasting into OneNote)
# --------------------------------------------------------------------------- #
def test_html_converts_markdown_structure():
    html = asm.markdown_to_standalone_html("# Title\n\nSome **bold** word.", Path("."), "T")
    assert "<!DOCTYPE html>" in html
    assert "<h1>Title</h1>" in html
    assert "<strong>bold</strong>" in html


def test_html_renders_list_and_code_fence():
    md = "Items:\n\n- one\n- two\n\n```\nx -> y\n```\n"
    html = asm.markdown_to_standalone_html(md, Path("."), "T")
    assert "<li>one</li>" in html
    assert "<pre>" in html and "x -&gt; y" in html


def test_html_embeds_images_as_base64(tmp_path):
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "01_slide01.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    md = "Look:\n\n![a fig](images/01_slide01.png)\n"
    html = asm.markdown_to_standalone_html(md, tmp_path, "T")
    assert "data:image/png;base64," in html
    assert 'src="images/01_slide01.png"' not in html  # relative path was replaced


def test_html_missing_image_left_as_is(tmp_path):
    html = asm.markdown_to_standalone_html("![x](images/nope.png)", tmp_path, "T")
    assert 'src="images/nope.png"' in html  # graceful: untouched, no crash


def test_html_adds_blank_line_between_blocks():
    # OneNote collapses paragraph gaps on paste; an empty paragraph restores them.
    html = asm.markdown_to_standalone_html("First beat.\n\nSecond beat.\n", Path("."), "T")
    assert "<p>&nbsp;</p>" in html
    assert html.index("First beat") < html.index("&nbsp;") < html.index("Second beat")

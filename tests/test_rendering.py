"""Step 3 — ref parsing and deterministic image rendering."""

import pytest

from notetaker import rendering as rd
from notetaker.models import Block, Note


# --------------------------------------------------------------------------- #
# parse_ref
# --------------------------------------------------------------------------- #
def test_parse_ref_full():
    assert rd.parse_ref("full") == ("full", None)


def test_parse_ref_embedded():
    assert rd.parse_ref("embedded:3") == ("embedded", 3)


@pytest.mark.parametrize("bad", ["embedded:abc", "embedded:", "garbage", "", None])
def test_parse_ref_malformed_raises(bad):
    with pytest.raises(ValueError):
        rd.parse_ref(bad)


# --------------------------------------------------------------------------- #
# rendering
# --------------------------------------------------------------------------- #
def test_render_full_creates_png(lecture4_doc, tmp_path):
    block = Block(type="image", slide=1, ref="full")
    rel = rd.render_block_image(lecture4_doc, block, tmp_path, seq=1)
    assert rel == "images/01_slide01.png"
    out = tmp_path / rel
    assert out.exists() and out.stat().st_size > 1000


def test_render_all_clears_stale_images(lecture4_doc, tmp_path):
    # A prior run's orphan PNGs must not survive into a fresh run's images dir.
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    orphan = images_dir / "99_slide99.png"
    orphan.write_bytes(b"stale")
    note = Note(blocks=[Block(type="image", slide=1, ref="full")], skipped_slides=[])
    rd.render_all(lecture4_doc, note, tmp_path)
    assert not orphan.exists()
    assert (tmp_path / "images" / "01_slide01.png").exists()


def test_render_embedded_valid_creates_png(lecture4_doc, tmp_path):
    # slide 1 / image 1 has an on-page bbox (62,181,378,319)
    block = Block(type="image", slide=1, ref="embedded:1")
    rel = rd.render_block_image(lecture4_doc, block, tmp_path, seq=1)
    assert (tmp_path / rel).exists() and (tmp_path / rel).stat().st_size > 1000


def test_render_embedded_bad_index_falls_back(lecture4_doc, tmp_path, capsys):
    block = Block(type="image", slide=1, ref="embedded:99")
    rel = rd.render_block_image(lecture4_doc, block, tmp_path, seq=1)
    assert (tmp_path / rel).exists()  # did not crash; produced a fallback render
    assert "99" in capsys.readouterr().err  # warned to stderr


def test_render_embedded_offpage_falls_back(lecture4_doc, tmp_path, capsys):
    # slide 3 / image 1 has an entirely off-page (negative-y) bbox
    block = Block(type="image", slide=3, ref="embedded:1")
    rel = rd.render_block_image(lecture4_doc, block, tmp_path, seq=2)
    assert (tmp_path / rel).exists()
    assert capsys.readouterr().err.strip() != ""  # warned about the fallback


def test_render_malformed_ref_falls_back(lecture4_doc, tmp_path, capsys):
    block = Block(type="image", slide=1, ref="embedded:bogus")
    rel = rd.render_block_image(lecture4_doc, block, tmp_path, seq=1)
    assert (tmp_path / rel).exists()
    assert capsys.readouterr().err.strip() != ""

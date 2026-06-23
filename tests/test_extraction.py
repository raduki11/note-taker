"""Step 1 — deterministic extraction and the decorative-clip-art filter."""

import pytest

from notetaker import extraction as ex
from notetaker.errors import NotetakerError


# --------------------------------------------------------------------------- #
# extract_slides
# --------------------------------------------------------------------------- #
def test_extract_slides_record_per_page(lecture4_doc):
    slides = ex.extract_slides(lecture4_doc)
    assert len(slides) == lecture4_doc.page_count == 5
    assert [s["slide"] for s in slides] == [1, 2, 3, 4, 5]


def test_extract_slides_image_record_shape(lecture4_doc):
    slides = ex.extract_slides(lecture4_doc)
    imgs = slides[0]["images"]
    assert len(imgs) >= 1
    first = imgs[0]
    assert set(first) == {"index", "bbox", "width", "height"}
    assert first["index"] == 1
    assert len(first["bbox"]) == 4
    assert isinstance(first["width"], int) and isinstance(first["height"], int)


def test_extract_slides_captures_text(lecture4_doc):
    slides = ex.extract_slides(lecture4_doc)
    assert "PPCA" in slides[0]["text"]
    assert slides[4]["text"].strip() == ""  # page 5 is image-only


# --------------------------------------------------------------------------- #
# has_text_layer (document-wide)
# --------------------------------------------------------------------------- #
def test_has_text_layer_true_for_real_pdf(lecture4_doc):
    assert ex.has_text_layer(ex.extract_slides(lecture4_doc)) is True


def test_has_text_layer_false_when_all_blank():
    slides = [{"slide": 1, "text": "  \n ", "images": []}]
    assert ex.has_text_layer(slides) is False


# --------------------------------------------------------------------------- #
# open_input_pdf
# --------------------------------------------------------------------------- #
def test_open_input_pdf_missing(tmp_path):
    with pytest.raises(NotetakerError):
        ex.open_input_pdf(tmp_path / "nope.pdf")


def test_open_input_pdf_not_a_pdf(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_text("just text, definitely not a pdf")
    with pytest.raises(NotetakerError):
        ex.open_input_pdf(f)


def test_open_input_pdf_valid_returns_doc(lecture4_path):
    doc = ex.open_input_pdf(lecture4_path)
    assert doc.page_count == 5


# --------------------------------------------------------------------------- #
# decorative-image filtering
# --------------------------------------------------------------------------- #
def test_is_decorative_image_tiny_is_decorative():
    # Lightbulb/icon clip-art occupies a tiny fraction of the slide.
    assert ex.is_decorative_image(0.001) is True
    assert ex.is_decorative_image(0.007) is True


def test_is_decorative_image_real_figure_kept():
    # Genuine figures are comfortably larger than the threshold.
    assert ex.is_decorative_image(0.022) is False
    assert ex.is_decorative_image(0.20) is False


def test_extract_slides_drops_decorative_lightbulb(ebm_doc):
    slides = ex.extract_slides(ebm_doc)
    # Slide 6 carries only the recurring lightbulb icon -> no figure offered.
    assert slides[5]["images"] == []
    # Slide 5 keeps its two real figures, with their true 1-based indices.
    assert {im["index"] for im in slides[4]["images"]} == {1, 2}
    # Slide 2's lightbulb (index 1) is dropped; the real figures (2, 3) remain.
    s2 = {im["index"] for im in slides[1]["images"]}
    assert 1 not in s2 and {2, 3} <= s2

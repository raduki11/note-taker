"""Shared test fixtures.

The content-specific tests need the author's exact lecture decks (see
tests/fixtures/README.md). Those PDFs are not committed, so the fixtures below
skip with an instructive message when a deck is absent — the pure-logic tests
still run for everyone.
"""

from pathlib import Path

import fitz
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"

LECTURE4_PDF = (
    FIXTURES_DIR
    / "Lecture 4 - Non-Linear Latent Variable Models & Variational Auto-Encoders.pdf"
)
EBM_PDF = FIXTURES_DIR / "Lecture 5 - EBM.pdf"


def _require(pdf_path: Path):
    """Return an opened fitz doc, or skip with a pointer to the fixtures README."""
    if not pdf_path.exists():
        pytest.skip(
            f"Missing test fixture: {pdf_path.name}\n"
            f"This test needs the author's specific lecture deck. Drop it into "
            f"{FIXTURES_DIR}/ to run — see tests/fixtures/README.md."
        )
    return fitz.open(pdf_path)


@pytest.fixture
def lecture4_path() -> Path:
    """Path to the Lecture 4 fixture PDF, skipping the test if it's absent."""
    if not LECTURE4_PDF.exists():
        pytest.skip(
            f"Missing test fixture: {LECTURE4_PDF.name}. Drop it into "
            f"{FIXTURES_DIR}/ to run — see tests/fixtures/README.md."
        )
    return LECTURE4_PDF


@pytest.fixture
def lecture4_doc(lecture4_path):
    """An opened fitz document for the Lecture 4 fixture."""
    return fitz.open(lecture4_path)


@pytest.fixture
def ebm_doc():
    """An opened fitz document for the Lecture 5 (EBM) fixture, used by the
    decorative-clip-art filtering test."""
    return _require(EBM_PDF)

# Test fixtures

Most of the deterministic tests (PDF extraction, image rendering, the decorative
filter) assert against **specific lecture decks** — exact page counts, the text
on a given slide, the bounding box of a particular embedded figure. They can't
run on an arbitrary PDF, so the decks themselves are **not committed** (they're
the author's lecture slides).

If you don't have these files, the tests that need them **skip** with a message
pointing back here. The pure-logic tests (ref parsing, markdown/HTML assembly,
the decorative threshold, path cleaning, API-key handling) run regardless.

## To run the full suite

Drop these PDFs into this directory (`tests/fixtures/`):

| File | Used by |
| --- | --- |
| `Lecture 4 - Non-Linear Latent Variable Models & Variational Auto-Encoders.pdf` | extraction, rendering, `has_text_layer` |
| `Lecture 5 - EBM.pdf` | decorative-clip-art filtering |

These are the author's own decks. Substituting a different PDF will make the
content-specific assertions fail, not pass — the fixtures encode known-good
values for these exact files. Everything in this directory except this README is
gitignored.

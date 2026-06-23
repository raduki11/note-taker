# Style examples

The notetaker writes in a *voice* it learns from real, hand-written notes you
feed it as examples. Each subdirectory here is one self-contained set of style
examples; the tool reads every (non-hidden) file in the directory you point it
at and shows them to the model as "this is how I write."

## Default

`default/` ships with the project and is used when you don't pass `--style-dir`.
It contains the author's own hand-written lecture notes. Out of the box, your
notes will come out in that voice.

## Using your own voice

1. Make a sibling folder, e.g. `style_examples/mine/`.
2. Drop in a few of your own hand-written notes (plain `.md`/`.txt` is ideal —
   the more they sound like *you*, the better the match).
3. Run with `--style-dir`:

   ```bash
   notetaker lecture.pdf --style-dir style_examples/mine
   ```

`--style-dir` accepts any path, so the folder doesn't have to live here — this
directory is just the conventional home for them.

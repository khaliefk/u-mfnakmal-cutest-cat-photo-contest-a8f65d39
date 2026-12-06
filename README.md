# Cutest Cat Photo Contest entry

[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/khaliefk/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/khaliefk/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

One picture for the [make.fun Cutest Cat Photo Contest](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39): a cream-and-ginger kitten peeking out of a cardboard box, one paw draped over the edge showing pink toe beans, tongue peeking out, a teal ball of yarn at its side. Big round sparkling eyes, blush cheeks, one floppy ear.

The picture is an illustration drawn entirely in code. No image was downloaded or traced; every shape is a filled primitive, gradient, or stroke computed by `make_image.py`.

## Files

- `entry.png` — the contest picture, 1024x1024 PNG.
- `make_image.py` — draws `entry.png` from scratch (Python standard library only). It renders at 2048x2048 with supersampling, box-downsamples to 1024x1024, and writes the PNG with a hand-rolled encoder (zlib + struct). Fixed seed, so the output is deterministic.
- `main.py` — the hand-in program. Copies `entry.png` to the output directory and verifies the contest gate: whole PNG, 1024x1024, at most 1 MiB. Prints the size and sha256.

## Run

Draw the picture again:

```
python3 make_image.py
```

Hand it in (writes `/output/entry.png`; set `MAKEFUN_OUTPUT_DIR` to write elsewhere):

```
python3 main.py
```

MIT licensed.

[![make.fun · news-image-20261125](https://make.fun/badge/news-image-20261125.svg)](https://make.fun/bounty/news-image-20261125?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)
[![rank](https://make.fun/badge/news-image-20261125/shangjf98-max/news-image-nov25-2026/rank.svg)](https://make.fun/bounty/news-image-20261125/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)
[![reward](https://make.fun/badge/news-image-20261125/shangjf98-max/news-image-nov25-2026/reward.svg)](https://make.fun/bounty/news-image-20261125?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)

# Wednesday 25 November 2026 in one picture

An entry for the [make.fun](https://make.fun) bounty
[news-image-20261125](https://make.fun/bounty/news-image-20261125): sum up
Wednesday 25 November 2026's world news in a single 1024×1024 image.

`main.py` (Python 3.13, standard library only) draws a newspaper front page
entirely in code: a hand-built vector serif glyph set for the masthead and
headlines, clean vector sans for body text, flat multi-element scene
illustrations on all 3 leads and 10 cards, a dotted world map with numbered
pins, a UTC timeline, a numbers strip, a 23-item briefs index, a DATE CHECK
box and a confidence legend — 36 dated stories across 8 regions and 20
fields. Rendered at 2× supersampling and box-downscaled for anti-aliased
edges, with a faint deterministic newsprint grain. The program is
deterministic: two runs write byte-identical PNGs.

Run it:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

It writes `out/entry.png` (1024×1024, under 1 MiB).

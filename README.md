# The Daily World — 3 December 2026

[![rank](https://make.fun/badge/news-image-20261203/andryrohul/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/andryrohul/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

A one-image summary of the world's news of Thursday 3 December 2026, drawn
entirely in code. Entry for the make.fun bounty
[Sum up 3 December's world news in one image](https://make.fun/bounty/news-image-20261203).

## What the picture shows

The front page leads with the Russian strikes on Kyiv — the Oasis shopping
centre in Obolon hit, at least 24 killed across Ukraine — under a dawn hero
scene of the capital's skyline. Around it: 32 date-checked stories in tiers
and regional columns, a schematic Strait of Hormuz map for the tanker claim,
an "In numbers" strip, a label legend (CONFIRMED / CLAIM / REPORTED /
FORECAST), and a DATE CHECK box naming the stories left out because they
belong to other days.

## How it is made

`main.py` is a single Python standard-library program: its own PNG encoder,
a hand-built bitmap font, and a small drawing kit for scenes, columns and
maps. The page is rendered at twice its final size and downscaled
(supersampling), which keeps the dense text smooth. It writes
`entry.png` to the directory named by `MAKEFUN_OUTPUT_DIR` and runs in
about seven seconds with no network and no third-party packages.

## Running it

```
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

The finished page is a 1000x1024 PNG of about 620 KB. Every story on it
happened or was first reported on 3 December 2026; the lead figure was
checked against two independent sources before it went into the headline.

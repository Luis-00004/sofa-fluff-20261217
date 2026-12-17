# Sofa Fluff Denial: The Meditating Retriever

[![Sofa Fluff Denial](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![Rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/Luis-00004/sofa-fluff-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![Reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/Luis-00004/sofa-fluff-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

An editorial-cartoon entry: a golden retriever sits in perfect zen
meditation — eyes serenely closed, front paws raised in mudra, prayer
beads on his chest, a glowing halo overhead and small angel wings of
cushion fluff on his back — in the middle of a sofa that has plainly
exploded. Stuffing bursts from torn armrests, fluff clouds fill the
air and pile up around his hind paws, and one stray tuft is still
stuck to the top of his head. The caption delivers his entire defence:
**MEDITATING.**

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024), creating the parent directory
if needed. An optional output path may be passed for local testing:
`python3 main.py entry.png`.

Pure Python standard library — a small fresh rasterizer renders the
scene at 2048×2048 and box-downscales to 1024×1024. No network, no
third-party packages, fully deterministic: repeated runs produce a
byte-identical PNG.

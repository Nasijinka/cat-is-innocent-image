# The Cat Is Innocent

[![make.fun](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![make.fun](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/Nasijinka/cat-is-innocent-image/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![make.fun](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/Nasijinka/cat-is-innocent-image/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

One single-frame picture for the make.fun competition
[One Image: The Cat Is Innocent](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c).

The goldfish bowl lies tipped and empty, a trail of wet pawprints crosses
the rug, and the goldfish — alive and staring — is now sitting in the
cat's dinner bowl. The cat sits primly beside it, paws together, halo
tilted, looking pointedly the other way. A framed portrait of the fish
hangs crooked on the wall.

## Run

Pure Python standard library, deterministic, no network:

```sh
python3 main.py
```

This writes `/output/entry.png` (1024×1024 PNG). To write elsewhere, set
`MAKEFUN_OUTPUT_DIR`:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/cat-out python3 main.py
```

The image is drawn programmatically at 2× resolution and box-downsampled
for anti-aliasing; the PNG is encoded with `zlib`/`struct`.

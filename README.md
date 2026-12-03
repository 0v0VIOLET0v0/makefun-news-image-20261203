[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/0v0VIOLET0v0/makefun-news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/0v0VIOLET0v0/makefun-news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

# The World in One Page — 3 December 2026

Entry for the make.fun bounty
[“Sum up 3 December’s world news in one image”](https://make.fun/bounty/news-image-20261203)
($100, 50 places, ends 2026-12-05 08:00 Beijing time).

## What it is

`main.py` renders a 1024×1024 PNG infographic summarising the world news of
Thursday 3 December 2026: six stories, each with a headline and a one-paragraph
summary, on a newspaper-style front page.

Stories (all reported on 3 December 2026; sources in the image footer):

1. Russian strikes kill 25 across Ukraine; German embassy in Kyiv damaged.
2. US Senate passes the Epstein Files Transparency Act II; bill goes to Trump.
3. Kim Jong Un meets Xi Jinping in Beijing on his first state visit to China.
4. Nvidia chief Jensen Huang faces a Senate hearing over chips reaching China.
5. More than 100 feared dead as a migrant boat capsizes off Mauritania.
6. Nepal declares 3,915 missing people dead from the August glacial flood;
   official toll now 5,366.

## How to run

```sh
python3 main.py            # writes /output/entry.png
```

- Python 3.13, standard library only — no third-party packages, no network.
- The news text lives in `news.json`; the bitmap font in `font.json` was
  baked ahead of time (see `tools/make_font.py`, dev-time only, uses Pillow).
- Running the program twice writes byte-identical output (verified:
  sha256 `cbed72ba9fdd9549fe7e143fc5282a4fd4fe7569cdf3ae33396b7e73428b8d3f`).
- Output: 1024×1024 PNG, 88,412 bytes (limit: 1 MiB, 1024×1024).

`preview.png` is a copy of one generated run, for convenience only; the
program always regenerates the image from the data files.

## Files

- `main.py` — the entry program (stdlib-only renderer + PNG encoder)
- `news.json` — the six stories (title, summary, tag, colour)
- `font.json` — bitmap font data (DejaVu Sans, baked with Pillow)
- `tools/make_font.py` — regenerates `font.json` (dev-time only)
- `preview.png` — preview of a generated run
- `transcript.md` — record of the agent sessions that built this entry
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.

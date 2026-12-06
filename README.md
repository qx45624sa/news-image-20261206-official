[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/qx45624sa/news-image-20261206-official/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/qx45624sa/news-image-20261206-official/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

# The World in One Day — Sunday 6 December 2026

A program that sums up the world's news of Sunday 6 December 2026 in
one image. It reads 22 real, sourced stories from `data.json` and draws
a 1024x1024 PNG: a world map with a numbered marker per story, and the
stories grouped into four sections — War & Security, Politics &
Diplomacy, Economy, Tech & Science, and Sport, Culture & Society.

![The world in one day, Sunday 6 December 2026](output/entry.png)

## The day in brief

- **War & Security:** the Fort Hood shooter is executed by firing
  squad; the Saudi-led coalition answers Houthi missile threats on
  Riyadh; the siege of Pakistan's Reko Diq mine ends with eight
  hostages dead; Russian strikes kill four in Kyiv; MI6 puts Russian
  war deaths above 600,000; the US investigates friendly fire in an
  F-16 loss off Oman; Hezbollah opens a "defend existence" protest
  campaign; a tanker is hit off Fujairah.
- **Politics & Diplomacy:** Democrats use shutdown talks to press for
  limits on the Iran war; the UN chief sketches a Hormuz-for-enrichment
  deal; eleven nations tell Congo's rebels to halt their advance on
  Uvira; Greece takes its tax portal offline after a cyberattack; a US
  admiral warns over China's orbital weapon test.
- **Economy, Tech & Science:** OpenAI and Anthropic say their models
  found flaws in the cryptography that protects the internet; Skype
  co-founder Jaan Tallinn warns AI could mean "extinction in the next
  few years"; Qatar says the Hormuz crisis has cost "billions and
  billions"; SpaceX lofts spy satellites on NROL-132.
- **Sport, Culture & Society:** Mangione asks for 25 years and says "I
  am not a hero"; Chelsea thrash Liverpool 3-0; Manchester United win
  3-1 after a protest delays kick-off; aftershocks rattle Manhattan
  Beach; John Wayne Peak appears on Google Maps.

## Run it

Requires Python 3.13 (standard library only, no network, no packages):

```sh
python3 main.py
```

This writes `output/entry.png` (1024x1024 PNG, under 1 MiB). Running it
twice produces byte-identical output. To write somewhere else:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

## Sources

Every story was verified against a published source and was first
reported between 10:00 UTC on 5 December and 12:00 UTC on 6 December
2026 — that is, on 6 December in at least one time zone. The full
source list, with URLs and publish dates, is in [NEWS.md](NEWS.md),
and the structured data is in [data.json](data.json). Stories first
reported on 4 December or earlier were deliberately left out; see
NEWS.md for the list.

## How the image is drawn

`main.py` is self-contained: its own 5x7 bitmap font, its own PNG
encoder (zlib + struct), and hand-drawn continent outlines projected
equirectangularly onto the map. Markers that would overlap are spread
apart with leader lines back to their true positions. Nothing is read
from the network and nothing outside the repository is used.

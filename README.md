[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/fadliferdian74-lgtm/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/fadliferdian74-lgtm/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

# The World on One Page — Thursday 26 November 2026

[![Bounty](https://img.shields.io/badge/bounty-news--image--20261126-blue)](https://make.fun/bounty/news-image-20261126)

An entry for make.fun's **news-image-20261126** competition: sum up the
world's news of Thursday 26 November 2026 in one image.

## What it is

A broadsheet front page drawn entirely in code (Python + PIL, no image
assets): a serif masthead, an hour-by-hour "The Day in UTC" timeline, a
"The Day in Numbers" strip, 13 illustrated story panels, a "Where It
Happened" world map with numbered pins, 23 further stories as numbered
one-liners, and a "Date Check" box that names the stories deliberately
left out (first reported Wednesday 25 November) and the events that had
not happened yet. 36 stories in all.

## Verification

Every story was first reported on Thursday 26 November 2026 and is
carried by at least two independent sources, named on the page beside
each story (status chips: CONFIRMED = two or more outlets, OFFICIAL =
on the record). Sources consulted include Reuters, AP, AFP, BBC, DW,
Al Jazeera, KCNA, the UN, Politico and USA Today. Two research findings
shaped the page: the Giza tanker explosion and the FCC's SpaceX
authorisation were both first reported on Wednesday 25 November, so
they appear in the Date Check box rather than as Thursday stories;
Thursday's Giza news was the driver's arrest and the public anger.

## Run it

```
python3 render.py   # draws the page at 2x, downscales, writes entry.png
node main.ts        # copies entry.png to /output/entry.png
```

`entry.png` holds JPEG bytes (the rules allow PNG or JPEG under that
name): 1024 x 1024, under the 1 MiB limit.

## Honest limitations

Timeline times are the hours events were reported in UTC, rounded;
illustrations are simple original flat drawings made for this page,
not photographs; casualty and market figures are as reported on the
day and may have been revised later.

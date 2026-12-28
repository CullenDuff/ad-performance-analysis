# Digital Ad Performance Analysis

**Excel · SQL (SQLite) · Python (pandas) · Tableau** | Data through Dec 27, 2026

I make short-form video ads for brands. This project analyzes **1,096 of those videos** (1.88M views) made for 9 products and posted on Instagram, YouTube Shorts, Facebook and TikTok, to find out which platforms, formats and opening hooks get the most reach.

> Client names and rates are confidential. Products are described by type, accounts are lettered, and cost is shown only relative to the cheapest campaign.

## Dashboard
[![Ad performance dashboard](images/dashboard.png)](https://public.tableau.com/app/profile/cullen.duff6213/viz/DigitalAdPerformanceAnalysis/AdPerformanceDashboard)

**[Open the interactive dashboard](https://public.tableau.com/app/profile/cullen.duff6213/viz/DigitalAdPerformanceAnalysis/AdPerformanceDashboard)** on Tableau Public. It has five linked pages: click a format, product or platform to see the videos behind it, and filter by platform, product or month. The published dashboard shows data through Dec 17; the numbers below are newer.

## Headline numbers
| KPI | Value |
|---|---|
| Videos analyzed | 1,096 |
| Total views | 1.88M |
| Average views per video | 1,716 |
| Median views per video | 1,000 |
| Engagement rate (213 Instagram videos with engagement data) | 2.2% |

## What I found
1. **A few hits carry the total.** The top 11 videos (1%) brought in 34% of all views.
2. **The best platform depends on the product.** For the tech app, a typical YouTube Short gets 1,250 views and a typical Instagram video 239. For the selling platform it flips: 1,500 on Instagram, 980 on YouTube.
3. **Clip reactions are the clear winner among formats.** They get 3.5x the views of similar videos, based on 24 videos for one product. Green screen videos have a small edge (1.3x) and plain talking head videos trail slightly (0.8x). The green screen edge only became clear with the newest week of data, so I'm still watching it.
4. **"How did I not know about this?" hooks do worst,** at less than half the views of similar videos.

### Why "similar videos" matters
Compared with everything else, green screen videos seem to get 1.9x the views. But nearly all of them were made for one popular product. Compared only with videos for the same product on the same platform, the gap shrinks to 1.3x. Every format and hook result here uses that fairer comparison, with a 95% range and a correction for testing many groups at once. See `scripts/compare.py`.

## Views by platform and month
![Median views by platform](images/views_by_platform.png)
![Total views by month](images/views_by_month.png)

_December is partial (through Dec 27)._

## Relative cost per view
| Product | Cost index |
|---|---|
| Selling platform | 1.0x |
| Fitness app | 2.1x |
| Tech app | 4.0x |
| Online business builder | 5.7x |
| Wellness assistant | 6.6x |
| Telehealth program | 13.2x (based on 7 videos) |

## How it works
1. **Collect:** per-video stats from a creator campaign dashboard and the Instagram professional dashboard, in `data/raw/`.
2. **Clean:** 1,183 raw rows become 1,096. The script parses counts like "12.3K", drops 59 posts with zero views, replaces 28 older rows with newer numbers and checks for duplicates.
3. **Query:** SQLite queries compare platform, format, hook and product, and track the monthly trend.
4. **Compare:** each platform, format and hook against similar videos.
5. **Report:** an Excel workbook with live KPI formulas, summary tables and the query results, plus the Tableau dashboard.

```
data/raw/            raw exports (anonymized)
data/                cleaned dataset and relative campaign costs
sql/                 schema and analysis queries
scripts/build.py     runs the whole pipeline
scripts/compare.py   like-for-like comparisons
tests/               checks on the data and the math
output/              Excel workbook
tableau/             Tableau workbook and data source
```

Run it with `pip install -r requirements.txt`, then `python scripts/build.py`. Check it with `pytest`.

**Adding data:** drop a new CSV into `data/raw/` and run the build again. The dataset, workbook, comparisons and charts all update. The Tableau dashboard is republished separately. If a video is already there, the newest file wins.

## Limitations
- Most posts only report views. Engagement is available for 213 Instagram videos.
- The newest posts were only hours or days old when counted, so their views were still growing.
- YouTube's video list doesn't show dates. The 32 newest YouTube videos are dated by the matching Instagram post, since each one was posted to both within the hour.
- Hook and format labels come from captions, so they are judgment calls.
- This is past data, not a controlled experiment. Matching by product and platform removes the biggest bias, but not every one (posting date, for example).

# Digital Ad Performance Analysis

**Excel · SQL (SQLite) · Python (pandas) · Tableau** | Data through Dec 17, 2026

I make short-form video ads for brands. This project analyzes **957 of those videos** (1.55M views) made for 8 products and posted on Instagram, YouTube Shorts, Facebook and TikTok, to find out which platforms, formats and opening hooks get the most reach.

> Client names and rates are confidential. Products are described by type, accounts are lettered, and cost is shown only relative to the cheapest campaign.

## Headline numbers
| KPI | Value |
|---|---|
| Videos analyzed | 957 |
| Total views | 1.55M |
| Average views per video | 1,622 |
| Median views per video | 935 |
| Engagement rate (111 Instagram videos with engagement data) | 3.2% |

## Views by platform and month
![Median views by platform](images/views_by_platform.png)
![Total views by month](images/views_by_month.png)

_December is partial (through Dec 17)._

## Relative cost per view
| Product | Cost index |
|---|---|
| Selling platform | 1.0x |
| Fitness app | 2.1x |
| Tech app | 4.0x |
| Online business builder | 5.7x |
| Wellness assistant | 6.6x |
| Telehealth program | 13.2x (only 7 videos) |

## How it works
1. **Collect:** per-video stats from a creator campaign dashboard and the Instagram professional dashboard, in `data/raw/`.
2. **Clean:** 1,025 raw rows become 957. The script parses counts like "12.3K", drops 59 posts with zero views and removes 9 duplicates.
3. **Query:** SQLite queries compare platform, format, hook and product, and track the monthly trend.
4. **Report:** an Excel workbook with live KPI formulas, summary tables and the query results.

```
data/raw/            raw exports (anonymized)
data/                cleaned dataset and relative campaign costs
sql/                 schema and analysis queries
scripts/build.py     runs the whole pipeline
output/              Excel workbook
tableau/             Tableau data source
```

Run it with `pip install -r requirements.txt`, then `python scripts/build.py`.

## Limitations
- Most posts only report views. Engagement is available for 111 Instagram videos.
- Hook and format labels come from captions, so they are judgment calls.
- The group comparisons in the workbook are not adjusted for product or platform. A format used mostly for one popular product will look better than it is.

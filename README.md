# Digital Ad Performance Analysis (Aug – Dec 2026)

**Tools:** Excel · SQL (SQLite) · Python (pandas) · Tableau

I analyzed **957 short-form UGC ad videos** that I made for 8 brands (CutAI, Bidslam, Vertus, TRAK, MadeThis, Stella, Imaysellit and Telemed), posted across Instagram, YouTube Shorts, Facebook and TikTok. The goal was to find which **platforms, video formats and opening hooks** get the most reach. Then I shifted my production toward the winners.

🔗 **Interactive dashboard:** [Digital Ad Performance Analysis on Tableau Public](https://public.tableau.com/app/profile/cullen.duff6213/viz/DigitalAdPerformanceAnalysis/AdPerformanceDashboard)

## Headline numbers
| KPI | Value |
|---|---|
| Videos analyzed | 957 |
| Total views | 1.55M |
| Avg views / video | 1,622 |
| Engagement rate (Instagram videos with engagement data) | 3.2% |
| Brand spend tracked | $6,205 |
| Cost per 1,000 views (CPM) | $5.77 |

## Key findings (A/B comparisons, Mann-Whitney U test)
1. **Platform:** Instagram earned **40% higher median views** than YouTube Shorts (p < 0.001). Facebook and TikTok trailed far behind.
2. **Format:** green-screen / photo-background videos got **2.6x the median views** of every other format (p < 0.001), with a 4.4% engagement rate. Ranking/tier-list and clip-reaction videos followed.
3. **Hooks:** "People always tell me…" objection hooks (+94%) and ranking / hot-take hooks (+82%) beat the rest. "How did I not know about this?" discovery hooks underperformed by 73%.
4. **Cost efficiency:** CPM ranged from **$2.89** (Bidslam) to **$19.04** (Stella), which shows where brand budgets went furthest.

![Median views by hook type](images/views_by_hook.png)
![Median views by format](images/views_by_format.png)
![Median views by platform](images/views_by_platform.png)
![Total views by month](images/views_by_month.png)
_December is partial (data through Dec 17)._

## How it was built
1. **Collect & clean (Excel + Python):** I combined per-video stats from the Sideshift creator dashboard (views and payouts) and the Instagram professional dashboard (views, likes, comments, shares). Cleaning parsed "12.3K"-style numbers, removed duplicate cross-posts and dropped posts missing views or dates (1,025 rows down to 957). → `data/videos_clean.csv`
2. **Tag:** I labeled each video with a **hook type** and **format**.
3. **SQL:** I loaded the data into SQLite and wrote 11 queries comparing platform, format, hook and brand, plus a monthly trend, the hook mix by month, a top-videos ranking and each video vs. its platform average. → `sql/analysis.sql`
4. **KPIs & pivots (Excel):** I built a KPI dashboard with live formulas (avg views, engagement rate, CPM) and summary tables by platform, format and hook. → `output/Ad_Performance_Analysis.xlsx`
5. **A/B tests:** I compared each hook, format and platform against the rest using median-view lift and a Mann-Whitney U test, chosen because view counts are heavily skewed. → `AB_Tests` sheet
6. **Tableau:** I built an interactive dashboard that tracks weekly views by platform, median views by hook type, format and platform, and cost per 1,000 views by brand.

## Repo contents
```
data/videos_clean.csv            cleaned dataset (account handles anonymized)
sql/schema.sql, analysis.sql     table definition + analysis queries
scripts/build.py                 cleaning → SQLite → A/B tests → Excel/Tableau exports
output/Ad_Performance_Analysis.xlsx
tableau/videos_tableau.csv       Tableau data source
tableau/Ad Performance Dashboard.twbx   Tableau workbook (open in Tableau Public)
images/                          charts used above
```
Re-run everything with `pip install pandas scipy openpyxl` and then `python scripts/build.py`.

## Notes & limitations
- Engagement data was only available for Instagram videos from the IG dashboard. Sideshift reports views only.
- CPM uses campaign payouts spread evenly across each campaign's posts, and campaigns without payout data are excluded.
- Hook and format labels were assigned from captions, so they are judgment calls.

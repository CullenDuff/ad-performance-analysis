# Build the Tableau dashboard (about 20 minutes)

**What you need:** the free **Tableau Public** desktop app (public.tableau.com → Create → Download Tableau Public) and a free Tableau Public account. Then you need `videos_tableau.csv` from this folder. It has one row per video (957 videos, Aug 11 – Dec 17, 2026).

## 1. Connect the data
1. Open Tableau Public, and under Connect choose **Text file**. Pick `videos_tableau.csv`.
2. On the Data Source tab, check that `post_date` is a Date (click the icon above the column if it isn't). Check that `views`, `likes`, `comments`, `shares`, `engagements`, `pay_usd` and `cpm_usd` are numbers.
3. (Optional) Add `ab_tests.csv` as a second connection for the A/B table in step 4.

## 2. Create 4 calculated fields
Go to Analysis → Create Calculated Field and make these four:

| Name | Formula |
|---|---|
| Engagement Rate | `SUM([Engagements]) / SUM(IF NOT ISNULL([Engagements]) THEN [Views] END)` |
| CPM (Cost per 1K Views) | `SUM([Pay Usd]) / SUM(IF NOT ISNULL([Pay Usd]) THEN [Views] END) * 1000` |
| Avg Views | `AVG([Views])` |
| Videos | `COUNTD([Video Id])` |

Set the number format to Percentage for Engagement Rate and to Currency for CPM. Engagement only exists for the Instagram dashboard videos, and pay only exists for the paid campaigns. The formulas above already ignore the blanks.

## 3. Build 6 sheets
1. **KPIs:** drag Measure Values onto Text. Keep only SUM(Views), Videos, Avg Views, Engagement Rate and CPM, and put Measure Names on Columns. Make the font big.
2. **Views Over Time:** put `Post Date` on Columns, then right-click it and choose Week (the continuous one). Put SUM(Views) on Rows, put `Platform` on Color, and set the mark type to Line.
3. **Hook Type Performance:** put `Hook Type` on Rows and Avg Views on Columns, then sort descending. Drag Videos onto Label, and put Engagement Rate on Color.
4. **Format Performance:** same as sheet 3, but use `Format` instead of Hook Type.
5. **Platform & Cost:** put `Platform` on Rows, then Avg Views and CPM side by side on Columns. Do the same with `Brand` if you want a cost-by-brand view.
6. **Production Shift:** put `Post Month` on Columns, Videos on Rows and `Hook Type` on Color. Then go to Analysis → Percentage of → Column. This shows the mix of hooks changing month to month.

(Optional) **A/B Tests:** from `ab_tests.csv`, put dimension, variant_a, variant_b, view_lift_pct and significant_95 on Rows as a text table.

## 4. Assemble the dashboard
1. Click New Dashboard, then set Size to Fixed at 1200 × 900.
2. Lay it out with the KPIs across the top, Views Over Time under them, and Hook Type, Format and Platform & Cost in a row below. Put Production Shift at the bottom.
3. Add filters for **Platform**, **Brand** and **Post Date**. For each one, click the filter's dropdown and choose Apply to Worksheets → All Using This Data Source.
4. Click Hook Type and Format, choose "Use as Filter" (the funnel icon), and clicking a bar will filter everything else.
5. Title it "Digital Ad Performance Analysis, Aug–Dec 2026".

## 5. Publish
File → Save to Tableau Public As… → sign in → name it. It opens in your browser with a shareable link you can put on your resume or LinkedIn.

## Takeaways to call out (from the Excel A/B sheet)
- Instagram drove 40% higher median views than YouTube Shorts (p < 0.001).
- The green-screen/photo-background format got about 2.6x the median views of other formats, at a 4.4% engagement rate.
- "People tell me…" and ranking/hot-take hooks got about 1.8x median views. "How did I not know this" hooks underperformed by about 73%.
- The blended cost per 1,000 views was $5.77, ranging from $2.89 for Bidslam to $19.04 for Stella.

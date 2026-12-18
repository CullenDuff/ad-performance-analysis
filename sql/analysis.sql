-- Each query below is preceded by a name marker line so build.py can export it.

-- name: kpi_overall
SELECT COUNT(*)                                   AS videos,
       SUM(views)                                 AS total_views,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(SUM(pay_usd), 2)                     AS total_spend_usd,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos;

-- name: by_platform
SELECT platform,
       COUNT(*)                                   AS videos,
       SUM(views)                                 AS total_views,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos
GROUP BY platform
ORDER BY avg_views DESC;

-- name: by_format
SELECT format,
       COUNT(*)                                   AS videos,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(1.0 * SUM(shares) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4)   AS share_rate,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos
GROUP BY format
ORDER BY avg_views DESC;

-- name: by_hook
SELECT hook_type,
       COUNT(*)                                   AS videos,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos
GROUP BY hook_type
ORDER BY avg_views DESC;

-- name: platform_x_format
SELECT platform, format,
       COUNT(*)                                   AS videos,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate
FROM videos
GROUP BY platform, format
HAVING COUNT(*) >= 2
ORDER BY platform, avg_views DESC;

-- name: hook_x_format
SELECT hook_type, format,
       COUNT(*)                                   AS videos,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate
FROM videos
GROUP BY hook_type, format
HAVING COUNT(*) >= 2
ORDER BY avg_views DESC;

-- name: by_brand
SELECT brand,
       COUNT(*)                                   AS videos,
       SUM(views)                                 AS total_views,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(SUM(pay_usd), 2)                     AS spend_usd,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos
GROUP BY brand
ORDER BY total_views DESC;

-- name: monthly_trend
SELECT post_month,
       COUNT(*)                                   AS videos,
       SUM(views)                                 AS total_views,
       ROUND(AVG(views), 0)                       AS avg_views,
       ROUND(1.0 * SUM(engagements) / NULLIF(SUM(CASE WHEN engagements IS NOT NULL THEN views END), 0), 4) AS engagement_rate,
       ROUND(1000.0 * SUM(pay_usd) / NULLIF(SUM(CASE WHEN pay_usd IS NOT NULL THEN views END), 0), 2) AS cpm_usd
FROM videos
GROUP BY post_month
ORDER BY post_month;

-- name: hook_share_by_month
-- Shows the production shift: % of each month's videos that used each hook
SELECT post_month, hook_type,
       COUNT(*) AS videos,
       ROUND(1.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY post_month), 3) AS share_of_month
FROM videos
GROUP BY post_month, hook_type
ORDER BY post_month, videos DESC;

-- name: top_videos
SELECT video_id, post_date, brand, platform, format, hook_type, views,
       ROUND(engagement_rate, 4) AS engagement_rate,
       RANK() OVER (ORDER BY views DESC) AS views_rank
FROM videos
ORDER BY views DESC
LIMIT 15;

-- name: vs_platform_avg
-- Each video's views compared with its platform's average (above/below baseline)
SELECT v.video_id, v.platform, v.format, v.hook_type, v.views,
       ROUND(p.avg_views, 0) AS platform_avg_views,
       ROUND(1.0 * v.views / p.avg_views, 2) AS index_vs_platform
FROM videos v
JOIN (SELECT platform, AVG(views) AS avg_views FROM videos GROUP BY platform) p
  ON v.platform = p.platform
ORDER BY index_vs_platform DESC;

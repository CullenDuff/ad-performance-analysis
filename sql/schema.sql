-- One row per posted video (a video cross-posted to 2 platforms = 2 rows)
CREATE TABLE IF NOT EXISTS videos (
    video_id          TEXT PRIMARY KEY,
    post_date         DATE NOT NULL,
    post_month        TEXT NOT NULL,      -- YYYY-MM
    brand             TEXT NOT NULL,
    platform          TEXT NOT NULL,      -- TikTok | Instagram | YouTube Shorts
    format            TEXT NOT NULL,      -- e.g. Talking Head, Green Screen, Split Screen, Tier List
    hook_type         TEXT NOT NULL,      -- e.g. Question, Bold Claim, POV, Curiosity Gap, Ranking
    video_length_sec  REAL,
    views             INTEGER NOT NULL,
    likes             INTEGER DEFAULT 0,
    comments          INTEGER DEFAULT 0,
    shares            INTEGER DEFAULT 0,
    saves             INTEGER DEFAULT 0,
    engagements       INTEGER,            -- likes + comments + shares + saves (NULL when the source only reports views)
    engagement_rate   REAL,               -- engagements / views
    pay_usd           REAL,               -- what the brand paid for this video
    cpm_usd           REAL                -- pay_usd / views * 1000 (cost per 1,000 views)
);

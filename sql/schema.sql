-- One row per posted video (a video cross-posted to 2 platforms = 2 rows)
CREATE TABLE IF NOT EXISTS videos (
    video_id          TEXT PRIMARY KEY,
    post_date         DATE NOT NULL,
    post_month        TEXT NOT NULL,      -- YYYY-MM
    product           TEXT NOT NULL,      -- type of product advertised (client names withheld)
    platform          TEXT NOT NULL,      -- TikTok | Instagram | YouTube Shorts | Facebook
    account           TEXT,               -- anonymized posting account
    format            TEXT NOT NULL,      -- e.g. Talking Head, Green Screen, Split Screen, Tier List
    hook_type         TEXT NOT NULL,      -- e.g. Question, Bold Claim, POV, Curiosity Gap, Ranking
    video_length_sec  REAL,
    views             INTEGER NOT NULL,
    likes             INTEGER DEFAULT 0,
    comments          INTEGER DEFAULT 0,
    shares            INTEGER DEFAULT 0,
    saves             INTEGER DEFAULT 0,
    engagements       INTEGER,            -- likes + comments + shares + saves (NULL when the source only reports views)
    engagement_rate   REAL                -- engagements / views
);

-- Cost per view of each paid campaign relative to the cheapest one (1.0 = cheapest)
CREATE TABLE IF NOT EXISTS product_costs (
    product           TEXT PRIMARY KEY,
    cost_index        REAL NOT NULL
);

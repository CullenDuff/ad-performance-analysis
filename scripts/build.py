"""
Digital Ad Performance Analysis - build pipeline.

    python scripts/build.py                     # reads every CSV/XLSX in data/raw/
    python scripts/build.py --raw path/to/dir   # or another folder

Steps
 1. Clean: merge raw exports, standardise names, parse "12.3K" style numbers,
    drop duplicates / rows without views, compute engagement.
 2. SQL: load into SQLite (output/ad_performance.db) and run sql/analysis.sql.
 3. A/B: compare each hook type and format against the rest (Mann-Whitney U,
    because view counts are heavily skewed) and the top two head to head.
 4. Excel: output/Ad_Performance_Analysis.xlsx (clean data table, KPI sheet with
    live formulas, summary tables, SQL results, A/B results).
 5. Tableau: tableau/videos_tableau.csv (one row per video, ready to connect).
 6. Charts: images/*.png for the README.
"""
import argparse
import re
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import mannwhitneyu
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = ["video_id", "post_date", "product", "platform", "account", "format", "hook_type",
           "video_length_sec", "views", "likes", "comments", "shares", "saves"]
COUNT_COLS = ["views", "likes", "comments", "shares", "saves"]

# Map messy export headers onto the template
HEADER_ALIASES = {
    "date": "post_date", "posted": "post_date", "publish_time": "post_date",
    "video_views": "views", "plays": "views", "play_count": "views",
    "total_views": "views", "reach": "views",
    "likes_count": "likes", "hearts": "likes",
    "comment_count": "comments", "share_count": "shares", "shares_count": "shares",
    "favorites": "saves", "bookmarks": "saves", "saved": "saves",
    "duration": "video_length_sec", "length": "video_length_sec",
    "hook": "hook_type", "type": "format", "client": "product", "campaign": "product",
}
PLATFORM_ALIASES = {
    "tiktok": "TikTok", "tt": "TikTok", "tik tok": "TikTok",
    "instagram": "Instagram", "ig": "Instagram", "insta": "Instagram",
    "instagram reels": "Instagram", "reels": "Instagram",
    "youtube": "YouTube Shorts", "yt": "YouTube Shorts", "shorts": "YouTube Shorts",
    "youtube shorts": "YouTube Shorts",
    "fb": "Facebook", "facebook": "Facebook", "facebook reels": "Facebook",
}


def parse_count(value):
    """'12.3K' -> 12300, '1,204' -> 1204, '2.1M' -> 2100000, '' -> NaN."""
    if pd.isna(value):
        return float("nan")
    s = str(value).strip().replace(",", "").replace("$", "").lower()
    if s in ("", "-", "n/a", "na", "none"):
        return float("nan")
    m = re.fullmatch(r"([\d.]+)\s*([km]?)", s)
    if not m:
        return float("nan")
    mult = {"": 1, "k": 1_000, "m": 1_000_000}[m.group(2)]
    return float(m.group(1)) * mult


def tidy_label(value):
    s = re.sub(r"_+", " ", str(value)).strip()
    if not s or s.lower() in ("nan", "<na>"):
        return "Unknown"
    return s.title() if s == s.lower() else s  # leave names that already have capitals


def load_raw(raw_dir: Path) -> pd.DataFrame:
    frames = []
    for path in sorted(raw_dir.glob("*")):
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path, dtype=str)
        elif path.suffix.lower() in (".xlsx", ".xls"):
            df = pd.read_excel(path, dtype=str)
        else:
            continue
        df.columns = [re.sub(r"\W+", "_", c.strip().lower()).strip("_") for c in df.columns]
        df = df.rename(columns={k: v for k, v in HEADER_ALIASES.items() if k in df.columns and v not in df.columns})
        df["source_file"] = path.name
        frames.append(df)
    if not frames:
        raise SystemExit(f"No CSV/XLSX files found in {raw_dir}")
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"raw_rows": len(df)}
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    df["platform"] = df["platform"].map(
        lambda p: PLATFORM_ALIASES.get(str(p).strip().lower(), tidy_label(p)))
    for col in ("product", "format", "hook_type"):
        df[col] = df[col].map(tidy_label)

    df["post_date"] = pd.to_datetime(df["post_date"], errors="coerce")
    for col in COUNT_COLS + ["video_length_sec"]:
        df[col] = df[col].map(parse_count)

    before = len(df)
    df = df.dropna(subset=["views", "post_date"])
    df = df[df["views"] > 0]
    log["dropped_missing_views_or_date"] = before - len(df)

    # Campaign posts only report views: keep engagement blank there instead of 0
    df["_has_eng"] = df[COUNT_COLS[1:]].notna().any(axis=1)
    for col in COUNT_COLS[1:]:
        df[col] = df[col].fillna(0)
    df[COUNT_COLS] = df[COUNT_COLS].astype("int64")

    before = len(df)
    df = df.drop_duplicates(subset=["post_date", "product", "platform", "views", "likes"])
    log["dropped_duplicates"] = before - len(df)

    df = df.sort_values(["post_date", "platform"]).reset_index(drop=True)
    missing_id = df["video_id"].isna() | (df["video_id"].astype(str).str.strip() == "")
    df.loc[missing_id, "video_id"] = [f"V{i + 1:04d}" for i in df.index[missing_id]]
    df["video_id"] = df["video_id"].astype(str)
    dup_id = df["video_id"].duplicated(keep=False)
    df.loc[dup_id, "video_id"] = df.loc[dup_id, "video_id"] + "-" + df.loc[dup_id, "platform"].str[:2].str.upper()

    df["post_month"] = df["post_date"].dt.strftime("%Y-%m")
    df["engagements"] = df[["likes", "comments", "shares", "saves"]].sum(axis=1).where(df["_has_eng"])
    for col in COUNT_COLS[1:]:
        df[col] = df[col].astype("Int64").where(df["_has_eng"])
    df["engagement_rate"] = df["engagements"] / df["views"]
    df["post_date"] = df["post_date"].dt.date

    log["clean_rows"] = len(df)
    order = ["video_id", "post_date", "post_month", "product", "platform", "account", "format",
             "hook_type", "video_length_sec", "views", "likes", "comments", "shares",
             "saves", "engagements", "engagement_rate"]
    return df[order], log


def run_sql(df: pd.DataFrame, db_path: Path) -> dict[str, pd.DataFrame]:
    db_path.unlink(missing_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    df.assign(post_date=df["post_date"].astype(str)) \
      .to_sql("videos", con, if_exists="append", index=False)
    pd.read_csv(ROOT / "data" / "cost_index.csv").to_sql("product_costs", con, if_exists="append", index=False)
    results = {}
    for block in (ROOT / "sql" / "analysis.sql").read_text().split("-- name:")[1:]:
        name, query = block.split("\n", 1)
        results[name.strip()] = pd.read_sql_query(query, con)
    con.close()
    return results


def ab_tests(df: pd.DataFrame, min_n: int = 3) -> pd.DataFrame:
    """Each group vs everything else, plus the top two groups head to head."""
    rows = []
    for dim in ("hook_type", "format", "platform"):
        counts = df[dim].value_counts()
        groups = [g for g in counts.index if counts[g] >= min_n]
        for g in groups:
            a, b = df[df[dim] == g], df[df[dim] != g]
            if len(b) < min_n:
                continue
            rows.append(_compare(dim, g, "All others", a, b))
        ranked = sorted(groups, key=lambda g: df.loc[df[dim] == g, "views"].median(), reverse=True)
        if len(ranked) >= 2:
            a, b = df[df[dim] == ranked[0]], df[df[dim] == ranked[1]]
            rows.append(_compare(dim, ranked[0], ranked[1], a, b))
    out = pd.DataFrame(rows)
    return out.sort_values(["dimension", "view_lift_pct"], ascending=[True, False]) if len(out) else out


def _eng(d):
    d = d[d["engagements"].notna()]
    return round(d["engagements"].sum() / d["views"].sum(), 4) if len(d) else None


def _compare(dim, name_a, name_b, a, b):
    p_views = mannwhitneyu(a["views"], b["views"], alternative="two-sided").pvalue
    ea, eb = a["engagement_rate"].dropna(), b["engagement_rate"].dropna()
    p_eng = mannwhitneyu(ea, eb, alternative="two-sided").pvalue if len(ea) >= 3 and len(eb) >= 3 else None
    med_a, med_b = a["views"].median(), b["views"].median()
    return {
        "dimension": dim, "variant_a": name_a, "variant_b": name_b,
        "n_a": len(a), "n_b": len(b),
        "median_views_a": round(med_a), "median_views_b": round(med_b),
        "view_lift_pct": round((med_a / med_b - 1) * 100, 1) if med_b else None,
        "eng_rate_a": _eng(a), "eng_rate_b": _eng(b),
        "p_value_views": round(p_views, 4), "p_value_eng_rate": round(p_eng, 4) if p_eng is not None else None,
        "significant_95": "Yes" if p_views < 0.05 else "No",
    }


# ---------- Excel ----------
HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=14)
PCT_COLS = {"engagement_rate", "share_rate", "eng_rate_a", "eng_rate_b", "share_of_month"}
INDEX_COLS = {"cost_index"}


def _write_df(ws, df, start_row=1, start_col=1, table_name=None):
    for j, col in enumerate(df.columns):
        c = ws.cell(row=start_row, column=start_col + j, value=col)
        c.fill, c.font = HEADER_FILL, HEADER_FONT
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, val in enumerate(row):
            if pd.isna(val):
                val = None
            c = ws.cell(row=start_row + i, column=start_col + j, value=val)
            col = df.columns[j]
            if col in PCT_COLS:
                c.number_format = "0.00%"
            elif col in INDEX_COLS:
                c.number_format = '0.0"x"'
            elif isinstance(val, (int, float)) and col not in ("p_value_views", "p_value_eng_rate"):
                c.number_format = "#,##0"
    if table_name and len(df):
        ref = f"{get_column_letter(start_col)}{start_row}:{get_column_letter(start_col + len(df.columns) - 1)}{start_row + len(df)}"
        t = Table(displayName=table_name, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(t)
    for j, col in enumerate(df.columns):
        width = max(len(str(col)), *(len(str(v)) for v in df.iloc[:, j].head(200))) if len(df) else len(col)
        ws.column_dimensions[get_column_letter(start_col + j)].width = min(max(10, width + 2), 40)


def _summary_block(ws, title, dim, values, row):
    """Live-formula summary (AVERAGEIFS / SUMIFS on the Videos table)."""
    ws.cell(row=row, column=1, value=title).font = Font(bold=True, size=12)
    headers = [dim.replace("_", " ").title(), "Videos", "Avg Views", "Total Views",
               "Engagement Rate"]
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=row + 1, column=j, value=h)
        c.fill, c.font = HEADER_FILL, HEADER_FONT
    for i, v in enumerate(values, start=row + 2):
        k = f"$A{i}"
        ws.cell(row=i, column=1, value=v)
        ws.cell(row=i, column=2, value=f"=COUNTIFS(Videos[{dim}],{k})")
        ws.cell(row=i, column=3, value=f"=AVERAGEIFS(Videos[views],Videos[{dim}],{k})").number_format = "#,##0"
        ws.cell(row=i, column=4, value=f"=SUMIFS(Videos[views],Videos[{dim}],{k})").number_format = "#,##0"
        ws.cell(row=i, column=5, value=f'=IFERROR(SUMIFS(Videos[engagements],Videos[{dim}],{k})/SUMIFS(Videos[views],Videos[{dim}],{k},Videos[engagements],"<>"),"n/a")').number_format = "0.00%"
    return row + 2 + len(values) + 1


def _bar_chart(ws, title, cat_col, val_col, first_row, last_row, anchor, y_title):
    ch = BarChart()
    ch.title, ch.y_axis.title, ch.legend = title, y_title, None
    ch.add_data(Reference(ws, min_col=val_col, min_row=first_row - 1, max_row=last_row), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=cat_col, min_row=first_row, max_row=last_row))
    ch.height, ch.width = 7, 14
    ws.add_chart(ch, anchor)


def build_excel(df, sql_results, ab, log, path: Path):
    wb = Workbook()

    ws = wb.active
    ws.title = "README"
    lines = [
        ("Digital Ad Performance Analysis", TITLE_FONT),
        (f"{log['clean_rows']} videos  |  {df['post_date'].min()} to {df['post_date'].max()}  |  "
         f"{df['platform'].nunique()} platforms, {df['product'].nunique()} products", None),
        ("", None),
        ("Sheets", Font(bold=True)),
        ("KPI_Dashboard - headline KPIs + platform / format / hook summaries (live formulas on the Videos table)", None),
        ("Clean_Data - cleaned dataset (Excel table 'Videos'); use Insert > PivotTable on it", None),
        ("SQL_* - output of each query in sql/analysis.sql", None),
        ("AB_Tests - hook / format / platform comparisons (Mann-Whitney U on views)", None),
        ("Cleaning_Log - what was removed or fixed", None),
        ("", None),
        ("KPI definitions", Font(bold=True)),
        ("Engagement rate = (likes + comments + shares + saves) / views, only on videos with engagement data (Instagram dashboard)", None),
        ("Cost index = cost per view relative to the cheapest campaign (1.0x). Actual rates are confidential", None),
        ("Lift = median views of A / median views of B - 1. Significant = p < 0.05", None),
    ]
    for i, (text, font) in enumerate(lines, start=1):
        c = ws.cell(row=i, column=1, value=text)
        if font:
            c.font = font
    ws.column_dimensions["A"].width = 110

    dash = wb.create_sheet("KPI_Dashboard")
    data = wb.create_sheet("Clean_Data")
    _write_df(data, df, table_name="Videos")
    data.freeze_panes = "B2"

    dash["A1"] = "KPI Dashboard"
    dash["A1"].font = TITLE_FONT
    kpis = [
        ("Videos", "=ROWS(Videos[views])", "#,##0"),
        ("Total Views", "=SUM(Videos[views])", "#,##0"),
        ("Avg Views / Video", "=AVERAGE(Videos[views])", "#,##0"),
        ("Median Views / Video", "=MEDIAN(Videos[views])", "#,##0"),
        ("Engagement Rate", '=SUM(Videos[engagements])/SUMIFS(Videos[views],Videos[engagements],"<>")', "0.00%"),
    ]
    for j, (label, formula, fmt) in enumerate(kpis, start=1):
        h = dash.cell(row=3, column=j, value=label)
        h.fill, h.font = HEADER_FILL, HEADER_FONT
        h.alignment = Alignment(wrap_text=True, horizontal="center")
        v = dash.cell(row=4, column=j, value=formula)
        v.number_format, v.font = fmt, Font(bold=True, size=14)
        v.alignment = Alignment(horizontal="center")
    for col in "ABCDE":
        dash.column_dimensions[col].width = 20

    row = 7
    chart_row = 7
    for title, dim in (("By Platform", "platform"), ("By Format", "format"), ("By Hook Type", "hook_type")):
        values = df.groupby(dim)["views"].mean().sort_values(ascending=False).index.tolist()
        first = row + 2
        row = _summary_block(dash, title, dim, values, row)
        _bar_chart(dash, f"Avg Views {title.lower()}", 1, 3, first, first + len(values) - 1,
                   f"I{chart_row}", "Avg views")
        chart_row = max(row, chart_row + 15)
        row = max(row, chart_row)

    trend = sql_results["monthly_trend"]
    t_row = row + 1
    dash.cell(row=t_row, column=1, value="Monthly Trend").font = Font(bold=True, size=12)
    _write_df(dash, trend, start_row=t_row + 1)
    lc = LineChart()
    lc.title, lc.y_axis.title = "Avg views per video by month", "Avg views"
    lc.add_data(Reference(dash, min_col=4, min_row=t_row + 1, max_row=t_row + 1 + len(trend)), titles_from_data=True)
    lc.set_categories(Reference(dash, min_col=1, min_row=t_row + 2, max_row=t_row + 1 + len(trend)))
    lc.height, lc.width, lc.legend = 7, 14, None
    dash.add_chart(lc, f"I{t_row}")

    for name, res in sql_results.items():
        ws = wb.create_sheet(f"SQL_{name}"[:31])
        _write_df(ws, res)

    ws = wb.create_sheet("AB_Tests")
    ws["A1"] = "Group comparisons (Mann-Whitney U, two-sided; lift on median views). Not adjusted for product or platform mix."
    ws["A1"].font = Font(bold=True, size=12)
    _write_df(ws, ab, start_row=3)

    ws = wb.create_sheet("Cleaning_Log")
    _write_df(ws, pd.DataFrame(list(log.items()), columns=["step", "rows"]))

    wb.move_sheet("KPI_Dashboard", offset=-0)
    wb.save(path)


# ---------- Charts ----------
BLUE, INK, MUTED = "#2a78d6", "#1a1a19", "#6b6a65"


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=13, color=INK, pad=12)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c9c8c2")
    ax.tick_params(length=0, colors=MUTED)


def build_charts(df, out: Path):
    out.mkdir(exist_ok=True)

    g = df.groupby("platform")["views"].agg(["median", "size"]).sort_values("median")
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.barh([f"{p}  (n={n})" for p, n in zip(g.index, g["size"])], g["median"], color=BLUE, height=0.55)
    for i, v in enumerate(g["median"]):
        ax.text(v + 15, i, f"{v:,.0f}", va="center", color=INK)
    ax.set_xticks([])
    _style(ax, "Median views per video, by platform")
    fig.savefig(out / "views_by_platform.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    m = df.groupby("post_month")["views"].sum() / 1000
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(m.index, m.values, color=BLUE, linewidth=2, marker="o", markersize=7)
    for i, v in enumerate(m.values):
        ax.text(i, v + 22, f"{v:,.0f}K", ha="center", color=INK)
    ax.set_ylim(0, m.max() * 1.18)
    ax.set_yticks([])
    _style(ax, "Total views by month")
    fig.savefig(out / "views_by_month.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    args = ap.parse_args()

    raw = load_raw(Path(args.raw))
    df, log = clean(raw)
    (ROOT / "output").mkdir(exist_ok=True)
    (ROOT / "tableau").mkdir(exist_ok=True)
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "videos_clean.csv", index=False)

    sql_results = run_sql(df, ROOT / "output" / "ad_performance.db")
    ab = ab_tests(df)
    build_excel(df, sql_results, ab, log, ROOT / "output" / "Ad_Performance_Analysis.xlsx")
    df.to_csv(ROOT / "tableau" / "videos_tableau.csv", index=False)
    ab.to_csv(ROOT / "tableau" / "ab_tests.csv", index=False)

    build_charts(df, ROOT / "images")

    print("Cleaning:", log)
    print(sql_results["kpi_overall"].to_string(index=False))
    print("\nTop A/B results:")
    if len(ab):
        print(ab[ab["variant_b"] != "All others"].to_string(index=False))


if __name__ == "__main__":
    main()

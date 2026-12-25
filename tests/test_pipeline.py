import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build import clean, load_raw, parse_count  # noqa: E402
from compare import fair_comparisons  # noqa: E402


@pytest.mark.parametrize("text, value", [("12.3K", 12300), ("1,204", 1204), ("2.1M", 2100000), ("0", 0)])
def test_parse_count(text, value):
    assert parse_count(text) == pytest.approx(value)


def test_project_data_is_valid():
    df, log = clean(load_raw(ROOT / "data" / "raw"))
    assert log["raw_rows"] - log["clean_rows"] == (
        log["dropped_missing_views_or_date"] + log["replaced_by_newer_export"] + log["dropped_duplicates"])
    assert df["video_id"].is_unique
    assert (df["views"] > 0).all()
    assert set(df["platform"]) <= {"Instagram", "YouTube Shorts", "Facebook", "TikTok"}


def test_newer_export_replaces_older_row(tmp_path):
    row = {"video_id": "X1", "post_date": "2026-12-01", "product": "App", "platform": "Instagram",
           "format": "Skit", "hook_type": "Question"}
    pd.DataFrame([row | {"views": "100"}]).to_csv(tmp_path / "posts_1.csv", index=False)
    pd.DataFrame([row | {"views": "2.5K"}]).to_csv(tmp_path / "posts_2.csv", index=False)
    df, _ = clean(load_raw(tmp_path))
    assert df["views"].tolist() == [2500]


def test_comparison_is_not_fooled_by_a_popular_product():
    rng = np.random.default_rng(0)
    rows = []
    # Skits are mostly made for the popular product, but do no better within either product
    for product, base, skits, demos in (("Popular", 2000, 60, 20), ("Quiet", 200, 20, 60)):
        for fmt, n in (("Skit", skits), ("Demo", demos)):
            rows += [{"product": product, "platform": "Instagram", "format": fmt, "hook_type": "Untagged", "views": v}
                     for v in base * rng.lognormal(0, 0.3, n)]
    skit = fair_comparisons(pd.DataFrame(rows), reps=300).set_index("group").loc["Skit"]
    assert skit["unadjusted_lift"] > 3
    assert skit["lift"] == pytest.approx(1, abs=0.25)
    assert skit["result"] == "No clear difference"

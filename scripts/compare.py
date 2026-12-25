"""Like-for-like comparison of platforms, formats and hooks.

A plain comparison is misleading here: a format used mostly for one popular product
looks great because of the product. So videos are only compared with others for the
same product on the same platform (platforms: same product), and those matched
groups are averaged on a log scale. Medians are used because views are very skewed.
"""
import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control

SAME = {"platform": ["product"], "format": ["product", "platform"], "hook_type": ["product", "platform"]}
COLUMNS = ["dimension", "group", "videos", "videos_compared", "matched_groups", "unadjusted_lift",
           "lift", "low", "high", "p_value"]


def matched_cells(df, dim, group, min_n):
    """(views in group, views of similar videos) for each product/platform with enough of both."""
    cells = []
    for _, cell in df.groupby(SAME[dim]):
        a = cell.loc[cell[dim] == group, "views"].to_numpy(float)
        b = cell.loc[cell[dim] != group, "views"].to_numpy(float)
        if min(len(a), len(b)) >= min_n:
            cells.append((a, b))
    return cells


def compare(cells, reps, rng):
    weights = [len(a) * len(b) / (len(a) + len(b)) for a, b in cells]

    def log_lift(pairs):
        return np.average([np.log(np.median(a) / np.median(b)) for a, b in pairs], weights=weights)

    observed = log_lift(cells)
    # Range: resample each side with replacement
    boot = [log_lift([(rng.choice(a, len(a)), rng.choice(b, len(b))) for a, b in cells]) for _ in range(reps)]
    low, high = np.percentile(boot, [2.5, 97.5])
    # p-value: how often does shuffling the labels give a gap this big?
    extreme = 0
    for _ in range(reps):
        pools = [(rng.permutation(np.concatenate([a, b])), len(a)) for a, b in cells]
        extreme += abs(log_lift([(p[:n], p[n:]) for p, n in pools])) >= abs(observed) - 1e-12
    return {"lift": float(np.exp(observed)), "low": float(np.exp(low)), "high": float(np.exp(high)),
            "p_value": (extreme + 1) / (reps + 1)}


def fair_comparisons(df, min_n=5, reps=2000, seed=7) -> pd.DataFrame:
    """One row per group. lift 1.0 = same as similar videos, 2.0 = double the median views."""
    rng = np.random.default_rng(seed)
    rows = []
    for dim in SAME:
        for group in sorted(set(df[dim]) - {"Untagged"}):
            mask = df[dim] == group
            cells = matched_cells(df, dim, group, min_n)
            row = {"dimension": dim, "group": group, "videos": int(mask.sum()),
                   "videos_compared": sum(len(a) for a, _ in cells), "matched_groups": len(cells),
                   "unadjusted_lift": df.loc[mask, "views"].median() / df.loc[~mask, "views"].median()}
            rows.append(row | (compare(cells, reps, rng) if cells else {}))
    out = pd.DataFrame(rows, columns=COLUMNS)
    tested = out["p_value"].notna()
    # Many groups are tested at once, so adjust for lucky wins (Benjamini-Hochberg)
    out["p_adjusted"] = np.nan
    if tested.any():
        out.loc[tested, "p_adjusted"] = false_discovery_control(out.loc[tested, "p_value"].astype(float))
    better = (out["p_adjusted"] < 0.05) & (out["low"] > 1)
    worse = (out["p_adjusted"] < 0.05) & (out["high"] < 1)
    out["result"] = np.select([~tested, better, worse], ["Not enough data", "Better", "Worse"], "No clear difference")
    out = out.round({"unadjusted_lift": 2, "lift": 2, "low": 2, "high": 2, "p_value": 4, "p_adjusted": 4})
    return out.sort_values(["dimension", "lift"], ascending=[True, False]).reset_index(drop=True)

"""Loading, cleaning and aggregation helpers for the campaign dashboard.

Everything here works on whatever file the user uploads. Column roles
(outcome, categorical, numeric, count, time) are inferred from the data,
with the UCI Bank Marketing column names used only as preferred defaults.
"""
from __future__ import annotations

import base64
import io
import math

import numpy as np
import pandas as pd

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]
POSITIVE_WORDS = {"yes", "y", "true", "1", "subscribed", "success", "positive"}
MAX_CATEGORIES = 30          # a text column with more levels is treated as an ID
MIN_CELL = 30                # hide heatmap cells with fewer clients than this


# --------------------------------------------------------------------------
# Loading and cleaning
# --------------------------------------------------------------------------
def parse_upload(contents: str, filename: str) -> pd.DataFrame:
    """Decode a dcc.Upload payload into a DataFrame (CSV with ; or , or XLSX)."""
    _, b64 = contents.split(",", 1)
    raw = base64.b64decode(b64)
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(raw))
    text = raw.decode("utf-8-sig", errors="replace")
    first = text.splitlines()[0] if text else ""
    sep = ";" if first.count(";") > first.count(",") else ","
    return pd.read_csv(io.StringIO(text), sep=sep)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Clean a raw campaign table and add derived columns.

    Returns the cleaned frame and a list of human-readable cleaning notes
    that the app shows under the upload box.
    """
    notes = []
    df = df.copy()
    df.columns = [str(c).strip().strip('"').strip() for c in df.columns]

    # Strip whitespace/quotes in text columns.
    for c in df.select_dtypes(include=["object", "string"]).columns:
        df[c] = df[c].astype(str).str.strip().str.strip('"')
        df.loc[df[c].isin(["nan", "None", ""]), c] = np.nan

    # Numbers stored as text -> numeric.
    for c in df.select_dtypes(include=["object", "string"]).columns:
        conv = pd.to_numeric(df[c], errors="coerce")
        if conv.notna().mean() > 0.95 and df[c].notna().sum() > 0:
            df[c] = conv
            notes.append(f"Converted '{c}' from text to numbers.")

    n0 = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    if len(df) < n0:
        notes.append(f"Removed {n0 - len(df):,} exact duplicate rows.")

    # 'unknown' is kept as its own category (it is informative, e.g. for
    # credit default); real missing values in text columns become 'missing'.
    for c in df.select_dtypes(include=["object", "string"]).columns:
        miss = df[c].isna().sum()
        if miss:
            df[c] = df[c].fillna("missing")
            notes.append(f"Filled {miss:,} missing values in '{c}' with 'missing'.")
    num_cols = df.select_dtypes(include="number").columns
    for c in num_cols:
        miss = df[c].isna().sum()
        if miss:
            df[c] = df[c].fillna(df[c].median())
            notes.append(f"Filled {miss:,} missing values in '{c}' with the median.")

    # Bank-marketing specific derived columns (only when the columns exist).
    if "pdays" in df.columns and pd.api.types.is_numeric_dtype(df["pdays"]):
        df["previously_contacted"] = np.where(df["pdays"] == 999, "no", "yes")
        notes.append("Derived 'previously_contacted' from pdays (999 = never contacted).")
    if "age" in df.columns and pd.api.types.is_numeric_dtype(df["age"]):
        bins = [0, 25, 35, 45, 55, 65, 200]
        labels = ["<25", "25-34", "35-44", "45-54", "55-64", "65+"]
        df["age_group"] = pd.cut(df["age"], bins=bins, labels=labels, right=False).astype(str)
        notes.append("Derived 'age_group' from age.")

    period_note = add_period(df)
    if period_note:
        notes.append(period_note)
    return df, notes


def add_period(df: pd.DataFrame) -> str | None:
    """Add a sortable '_period' column (time axis) if the data allow it.

    * A real date column -> calendar month (YYYY-MM).
    * A 'month' name column in chronological row order (as in the UCI file,
      May 2008 - Nov 2010) -> year inferred from month roll-overs.
    * A 'month' column in random order -> calendar month only (Jan..Dec).
    """
    for c in df.columns:
        if "date" in c.lower():
            d = pd.to_datetime(df[c], errors="coerce")
            if d.notna().mean() > 0.9:
                df["_period"] = d.dt.to_period("M").astype(str)
                return f"Built monthly periods from date column '{c}'."
    if "month" in df.columns:
        m = df["month"].astype(str).str.lower().str[:3]
        idx = m.map({k: i for i, k in enumerate(MONTHS)})
        if idx.notna().mean() < 0.9:
            return None
        rollovers = int((idx.diff() < 0).sum())
        changes = int((idx.diff() != 0).sum())
        if rollovers <= 5 and changes < 60:          # rows are in date order
            year = 2008 + (idx.diff() < 0).cumsum()
            df["_period"] = year.astype(str) + "-" + (idx + 1).astype(int).map("{:02d}".format)
            return ("Rows are in date order: inferred the year from month roll-overs "
                    "and built a YYYY-MM period (start year 2008, per the UCI notes).")
        df["_period"] = (idx + 1).astype(int).map("{:02d}".format) + " " + m.str.capitalize()
        return "Rows are not in date order: grouped by calendar month only."
    return None


# --------------------------------------------------------------------------
# Column-role inference
# --------------------------------------------------------------------------
def infer_roles(df: pd.DataFrame) -> dict:
    cols = [c for c in df.columns if not c.startswith("_")]
    binary = [c for c in cols if df[c].nunique() == 2]
    outcome = "y" if "y" in binary else (binary[-1] if binary else None)

    categorical, numeric, counts = [], [], []
    for c in cols:
        if c == outcome:
            continue
        nun = df[c].nunique()
        if pd.api.types.is_numeric_dtype(df[c]):
            if nun > 12:
                numeric.append(c)
            elif nun >= 2:
                categorical.append(c)
            is_int = np.allclose(df[c] % 1, 0)
            if is_int and df[c].min() >= 0 and 3 <= nun <= 80:
                counts.append(c)
        elif 2 <= nun <= MAX_CATEGORIES:
            categorical.append(c)

    def pick(options, preferred):
        for p in preferred:
            if p in options:
                return p
        return options[0] if options else None

    return {
        "outcome": outcome,
        "binary": binary,
        "categorical": categorical,
        "numeric": numeric,
        "counts": counts,
        "has_period": "_period" in df.columns,
        "default_segment": pick(categorical, ["job", "age_group", "education"]),
        "default_count": pick(counts, ["campaign", "previous"]),
        "default_x": pick(numeric, ["age"]),
        "default_y": pick([c for c in numeric if c != pick(numeric, ["age"])],
                          ["euribor3m", "nr.employed", "duration", "balance"]),
    }


def positive_mask(series: pd.Series) -> pd.Series:
    """Boolean mask of the positive outcome class of a binary column."""
    vals = list(series.dropna().unique())
    for v in vals:
        if str(v).strip().lower() in POSITIVE_WORDS:
            return series == v
    # Otherwise treat the minority class as the positive outcome.
    minority = series.value_counts().idxmin()
    return series == minority


# --------------------------------------------------------------------------
# Aggregations used by the four charts
# --------------------------------------------------------------------------
def wilson(k, n, z=1.96):
    """95% Wilson score interval for a proportion (vectorised)."""
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    p = np.where(n > 0, k / np.maximum(n, 1), 0)
    denom = 1 + z ** 2 / np.maximum(n, 1)
    centre = (p + z ** 2 / (2 * np.maximum(n, 1))) / denom
    half = z * np.sqrt(p * (1 - p) / np.maximum(n, 1) + z ** 2 / (4 * np.maximum(n, 1) ** 2)) / denom
    return centre - half, centre + half


def segment_table(df, seg, pos):
    g = pd.DataFrame({"category": df[seg].astype(str), "pos": pos}).groupby("category")
    t = g["pos"].agg(n="size", positives="sum").reset_index()
    t["positives"] = t["positives"].astype(int)
    t["n"] = t["n"].astype(int)
    return t


def period_table(df, pos):
    t = (pd.DataFrame({"period": df["_period"], "pos": pos})
         .groupby("period")["pos"].agg(n="size", positives="sum").reset_index()
         .sort_values("period"))
    t["rate"] = t["positives"] / t["n"]
    return t


def count_table(df, count_col, pos, top=15):
    c = df[count_col].clip(upper=top).astype(int)
    t = (pd.DataFrame({"k": c, "pos": pos}).groupby("k")["pos"]
         .agg(n="size", positives="sum").reset_index())
    t["rate"] = t["positives"] / t["n"]
    t["lo"], t["hi"] = wilson(t["positives"], t["n"])
    t["label"] = t["k"].astype(str)
    t.loc[t["k"] == top, "label"] = f"{top}+" if (df[count_col] > top).any() else str(top)
    return t


def cap_impact(df, count_col, pos, cap):
    """Share of calls saved and of conversions lost if contacts were capped."""
    calls = df[count_col].clip(lower=0)
    saved = (calls - cap).clip(lower=0).sum() / max(calls.sum(), 1)
    lost = (pos & (df[count_col] > cap)).sum() / max(pos.sum(), 1)
    return float(saved), float(lost)


def _bins(s: pd.Series, n_bins: int):
    vals = np.sort(s.unique())
    if len(vals) <= n_bins:
        # Few distinct values: one bin per value, labelled by the value.
        return s.astype(float), [float(v) for v in vals]
    edges = np.linspace(s.min(), s.max(), n_bins + 1)
    idx = np.clip(np.digitize(s, edges[1:-1]), 0, n_bins - 1)
    centres = (edges[:-1] + edges[1:]) / 2
    return pd.Series(centres[idx], index=s.index), [float(c) for c in centres]


def heat_table(df, xcol, ycol, pos, nx=16, ny=12):
    bx, xs = _bins(df[xcol], nx)
    by, ys = _bins(df[ycol], ny)
    t = (pd.DataFrame({"x": bx, "y": by, "pos": pos})
         .groupby(["x", "y"])["pos"].agg(n="size", positives="sum").reset_index())
    t["rate"] = t["positives"] / t["n"]
    t.loc[t["n"] < MIN_CELL, "rate"] = np.nan
    z = t.pivot(index="y", columns="x", values="rate").reindex(index=ys, columns=xs)
    nmat = t.pivot(index="y", columns="x", values="n").reindex(index=ys, columns=xs)
    return z, nmat


def spearman(a: pd.Series, b: pd.Series) -> float:
    if len(a) < 3:
        return float("nan")
    r = a.rank().corr(b.rank())
    return float(r) if not math.isnan(r) else float("nan")

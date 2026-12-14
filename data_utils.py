"""Loading, cleaning and summary tables for the campaign dashboard.

The app works with the UCI Bank Marketing file (bank-additional-full.csv)
or any export with the same column names.
"""
import base64
import io

import numpy as np
import pandas as pd

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
REQUIRED = ["y", "job", "age", "month", "campaign", "poutcome", "contact", "euribor3m"]
MIN_CLIENTS = 30   # rates from fewer clients than this are not shown or not used in titles

# Readable names for the columns the app shows.
NAMES = {
    "job": "job", "age_group": "age group", "poutcome": "previous campaign outcome",
    "contact": "contact type", "education": "education", "marital": "marital status",
    "age": "age", "euribor3m": "Euribor rate", "nr.employed": "bank-sector employment",
    "cons.conf.idx": "consumer confidence", "cons.price.idx": "consumer prices",
}

# Plural, readable labels for segment values, used in chart titles.
WHO = {
    "admin.": "admin staff", "blue-collar": "blue-collar workers", "entrepreneur": "entrepreneurs",
    "housemaid": "housemaids", "management": "managers", "retired": "retirees",
    "self-employed": "self-employed clients", "services": "service workers", "student": "students",
    "technician": "technicians", "unemployed": "unemployed clients", "unknown": "clients of unknown job",
    "success": "clients with a past success", "failure": "clients with a past failure",
    "nonexistent": "new clients", "cellular": "clients called on a mobile",
    "telephone": "clients called on a landline", "<25": "clients under 25", "25-34": "clients aged 25-34",
    "35-44": "clients aged 35-44", "45-54": "clients aged 45-54", "55-64": "clients aged 55-64",
    "65+": "clients aged 65+",
}


def read_csv(source) -> pd.DataFrame:
    """Read a CSV that uses ';' (UCI) or ',' as separator."""
    return pd.read_csv(source, sep=None, engine="python")


def read_upload(contents: str) -> pd.DataFrame:
    """Decode the base64 payload from dcc.Upload."""
    raw = base64.b64decode(contents.split(",", 1)[1])
    return read_csv(io.StringIO(raw.decode("utf-8-sig", errors="replace")))


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Clean the raw table and add the derived columns. Returns (data, notes)."""
    df = df.copy()
    df.columns = [str(c).strip().strip('"') for c in df.columns]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("missing column(s): " + ", ".join(missing))

    notes = []
    n0 = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    notes.append(f"Removed {n0 - len(df):,} duplicate rows.")

    # 'unknown' stays as its own category. Empty cells become 'missing' (text) or the median (numbers).
    for c in df.columns:
        if df[c].isna().any():
            df[c] = df[c].fillna(df[c].median() if pd.api.types.is_numeric_dtype(df[c]) else "missing")
            notes.append(f"Filled empty cells in '{c}'.")

    df["subscribed"] = df["y"].astype(str).str.strip().str.lower().eq("yes")
    df["age_group"] = pd.cut(df["age"], [0, 25, 35, 45, 55, 65, 200], right=False,
                             labels=["<25", "25-34", "35-44", "45-54", "55-64", "65+"]).astype(str)

    # The file has a month name but no year. In the UCI file the rows are in date order
    # (May 2008 to Nov 2010), so a new year starts each time the month number goes down.
    m = df["month"].astype(str).str.lower().str[:3].map(MONTHS.index) + 1
    year_starts = m.diff() < 0
    if year_starts.sum() <= 5:
        df["period"] = pd.PeriodIndex.from_fields(year=2008 + year_starts.cumsum(), month=m, freq="M")
        notes.append("Rows are in date order, so the year was worked out from the month order.")
    else:
        df["period"] = pd.PeriodIndex.from_fields(year=2000, month=m, freq="M")
        notes.append("Rows are not in date order, so months are grouped across years.")
    return df, notes


def by_group(d: pd.DataFrame, col: str) -> pd.DataFrame:
    """Calls, subscriptions and rate per value of a column."""
    t = d.groupby(col, observed=True)["subscribed"].agg(n="size", positives="sum").reset_index()
    t["rate"] = t["positives"] / t["n"]
    return t


def calls_table(d: pd.DataFrame, top: int = 10) -> pd.DataFrame:
    """Subscription rate by number of calls to the client, with a 'top+' bin."""
    t = by_group(d.assign(calls=d["campaign"].clip(upper=top)), "calls")
    t["label"] = t["calls"].astype(str).where(t["calls"] < top, f"{top}+")
    return t


def cap_impact(d: pd.DataFrame, cap: int) -> tuple[float, float]:
    """Share of calls saved and of subscriptions lost if no client got more than `cap` calls."""
    saved = (d["campaign"] - cap).clip(lower=0).sum() / d["campaign"].sum()
    lost = (d["subscribed"] & (d["campaign"] > cap)).sum() / max(d["subscribed"].sum(), 1)
    return saved, lost


def equal_bins(s: pd.Series, k: int = 6) -> pd.Series:
    """Cut a number column into k equal-width bins with readable labels."""
    edges = np.linspace(s.min(), s.max(), k + 1)
    for decimals in range(4):  # use as few decimals as keep the labels distinct
        ends = [f"{e:.{decimals}f}" for e in edges]
        if len(set(ends)) == k + 1:
            break
    labels = [f"{a} to {b}" for a, b in zip(ends[:-1], ends[1:])]
    return pd.cut(s, edges, labels=labels, include_lowest=True)


def low_high_rates(d: pd.DataFrame, col: str) -> tuple[float, float]:
    """Subscription rate in the lowest and the highest third of a column."""
    q = d[col].rank(pct=True)
    return d.loc[q <= 1 / 3, "subscribed"].mean(), d.loc[q > 2 / 3, "subscribed"].mean()


def who(value) -> str:
    return WHO.get(str(value), str(value))

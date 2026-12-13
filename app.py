"""Campaign Targeting Explorer: a Dash app for retail-bank telemarketing managers.

Upload a campaign call log (e.g. the UCI Bank Marketing file) and the app
answers four planning questions:
  1. Which client segments convert best, and how big are they?   (custom D3 chart)
  2. How did volume and conversion move over the campaign months?
  3. After how many calls does another call stop paying off?
  4. How do two numeric client/economic attributes jointly relate to conversion?

Run locally:  python app.py   ->  http://127.0.0.1:8050
"""
from __future__ import annotations

import os
import pickle
import tempfile
import uuid

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from plotly.subplots import make_subplots

import data_utils as du
from segment_mosaic import SegmentMosaic

ACCENT = "#0f766e"
ACCENT_LIGHT = "#99d5cc"
GREY = "#9ca3af"
INK = "#111827"
SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "data", "bank-additional-full.csv")
CACHE_DIR = os.path.join(tempfile.gettempdir(), "campaign_dash_cache")
os.makedirs(CACHE_DIR, exist_ok=True)
_MEMORY: dict[str, pd.DataFrame] = {}

# --------------------------------------------------------------------------
# Server-side storage of uploaded data (keeps 40k rows out of the browser)
# --------------------------------------------------------------------------
def save_df(df: pd.DataFrame) -> str:
    key = uuid.uuid4().hex
    _MEMORY[key] = df
    with open(os.path.join(CACHE_DIR, key + ".pkl"), "wb") as f:
        pickle.dump(df, f)
    if len(_MEMORY) > 20:                       # keep memory bounded
        _MEMORY.pop(next(iter(_MEMORY)))
    return key


def load_df(key: str | None) -> pd.DataFrame | None:
    if not key:
        return None
    if key in _MEMORY:
        return _MEMORY[key]
    path = os.path.join(CACHE_DIR, key + ".pkl")
    if os.path.exists(path):
        with open(path, "rb") as f:
            df = pickle.load(f)
        _MEMORY[key] = df
        return df
    return None


def filtered(df, roles, outcome, seg_attr, seg_value, period, skip=()):
    """Apply the linked-view filters (segment click, month click)."""
    m = pd.Series(True, index=df.index)
    if "segment" not in skip and seg_attr and seg_value is not None and seg_attr in df:
        m &= df[seg_attr].astype(str) == str(seg_value)
    if "period" not in skip and period and "_period" in df:
        m &= df["_period"] == period
    d = df[m]
    return d, du.positive_mask(df[outcome])[m]


def nice(col: str | None) -> str:
    return (col or "").replace("_", " ").replace(".", " ")


def empty_fig(msg: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, x=0.5, y=0.5, xref="paper", yref="paper",
                       showarrow=False, font=dict(size=14, color="#6b7280"))
    fig.update_layout(xaxis_visible=False, yaxis_visible=False,
                      plot_bgcolor="white", paper_bgcolor="white",
                      margin=dict(l=10, r=10, t=10, b=10), height=360)
    return fig


def base_layout(fig: go.Figure, height=360):
    fig.update_layout(
        template="simple_white", height=height,
        margin=dict(l=60, r=20, t=10, b=50),
        font=dict(family="Inter, system-ui, sans-serif", size=12, color=INK),
        hoverlabel=dict(bgcolor=INK, font_color="white", font_size=12),
        showlegend=False,
    )
    return fig


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------
def card(title_id, sub, body, controls=None, question=""):
    return html.Div(className="card", children=[
        html.H3(id=title_id, className="card-title"),
        html.P(sub, className="card-sub"),
        html.Div(controls, className="card-controls") if controls else None,
        body,
        html.P(question, className="card-question") if question else None,
    ])


app = Dash(__name__, title="Campaign Targeting Explorer")
server = app.server

app.layout = html.Div(className="page", children=[
    dcc.Store(id="data-key"),
    dcc.Store(id="period-sel"),
    html.Header(className="hero", children=[
        html.Div([
            html.H1("Campaign Targeting Explorer"),
            html.P("For retail-bank telemarketing managers planning the next term-deposit campaign: "
                   "who to call, when, and when to stop calling.", className="lede"),
        ]),
    ]),

    html.Section(className="upload-row", children=[
        dcc.Upload(
            id="upload", multiple=False, className="upload",
            children=html.Div(["Drag & drop or ", html.B("select a campaign file"),
                               " (CSV with ; or , separators, or XLSX)"]),
        ),
        html.Button("Use the UCI Bank Marketing file", id="use-sample", className="btn"),
        html.Div(id="upload-status", className="status"),
    ]),

    html.Div(id="main", style={"display": "none"}, children=[
        html.Section(className="controls", children=[
            html.Div([html.Label("Outcome (yes/no) column"),
                      dcc.Dropdown(id="outcome", clearable=False)], className="ctl"),
            html.Div([html.Label("Segment clients by"),
                      dcc.Dropdown(id="seg-attr", clearable=False)], className="ctl"),
            html.Div(className="ctl chips", children=[
                html.Label("Active filters"),
                html.Div(id="chips"),
                html.Button("Reset filters", id="reset", className="btn small"),
            ]),
        ]),
        html.Section(id="kpis", className="kpis"),
        html.Section(className="grid", children=[
            card("t1", "Column width = share of clients called; height = subscription rate; "
                       "area = subscriptions won. Click a column to filter the other charts.",
                 SegmentMosaic(id="mosaic", height=380),
                 question="Question: which segments deserve more calls, given both their rate and their size?"),
            card("t2", "Calls made per month (top) and the share that subscribed (bottom). "
                       "Click a month to filter the other charts; click it again to clear.",
                 dcc.Graph(id="g-time", config={"displayModeBar": False}),
                 question="Question: did pushing more calls in a month bring proportionally more subscriptions?"),
            card("t3", "Subscription rate by number of calls to the same client in this campaign "
                       "(bars show 95% intervals). Move the slider to test a cap on calls per client.",
                 dcc.Graph(id="g-cap", config={"displayModeBar": False}),
                 controls=[html.Label(id="cap-label"),
                           dcc.Dropdown(id="count-col", clearable=False, className="mini-dd"),
                           dcc.Slider(id="cap", min=1, max=15, step=1, value=4,
                                      marks={i: str(i) for i in range(1, 16)})],
                 question="Question: what is the most calls per client worth allowing?"),
            card("t4", "Each cell is the subscription rate of clients in that bin of both attributes "
                       f"(cells with fewer than {du.MIN_CELL} clients are blank). Pick any two numeric attributes.",
                 dcc.Graph(id="g-heat", config={"displayModeBar": False}),
                 controls=[html.Div([html.Label("x"), dcc.Dropdown(id="hx", clearable=False)], className="mini"),
                           html.Div([html.Label("y"), dcc.Dropdown(id="hy", clearable=False)], className="mini")],
                 question="Question: under which client and economic conditions do calls convert?"),
        ]),
        html.Footer(["Data: S. Moro, P. Cortez, P. Rita (2014), UCI Bank Marketing dataset, CC BY 4.0. ",
                     "Custom chart: SegmentMosaic (React + D3) Dash component."]),
    ]),
])


# --------------------------------------------------------------------------
# Callbacks
# --------------------------------------------------------------------------
@app.callback(
    Output("data-key", "data"), Output("upload-status", "children"),
    Output("main", "style"),
    Output("outcome", "options"), Output("outcome", "value"),
    Output("seg-attr", "options"), Output("seg-attr", "value"),
    Output("count-col", "options"), Output("count-col", "value"),
    Output("hx", "options"), Output("hx", "value"),
    Output("hy", "options"), Output("hy", "value"),
    Input("upload", "contents"), Input("use-sample", "n_clicks"),
    State("upload", "filename"),
    prevent_initial_call=True,
)
def ingest(contents, _n, filename):
    """Control 1 (upload): lets the manager analyse their own campaign export."""
    try:
        if ctx.triggered_id == "use-sample":
            raw = pd.read_csv(SAMPLE_PATH, sep=";")
            filename = "bank-additional-full.csv (UCI)"
        else:
            raw = du.parse_upload(contents, filename)
        df, notes = du.clean(raw)
        roles = du.infer_roles(df)
        if roles["outcome"] is None:
            raise ValueError("no yes/no outcome column was found")
        if not roles["categorical"] or len(roles["numeric"]) < 2:
            raise ValueError("the file needs at least one categorical and two numeric columns")
    except Exception as e:  # noqa: BLE001 - show any parsing problem to the user
        msg = html.Span(f"Could not use {filename}: {e}.", className="err")
        return (no_update, msg, {"display": "none"}) + (no_update,) * 10

    key = save_df(df)
    status = html.Div([
        html.B(f"Loaded {filename}: {len(df):,} rows × {raw.shape[1]} columns. "),
        html.Details([html.Summary("Cleaning steps"),
                      html.Ul([html.Li(n) for n in notes] or [html.Li("No changes needed.")])]),
    ])
    opt = lambda cols: [{"label": nice(c), "value": c} for c in cols]  # noqa: E731
    counts = roles["counts"] or roles["numeric"]
    return (key, status, {"display": "block"},
            opt(roles["binary"]), roles["outcome"],
            opt(roles["categorical"]), roles["default_segment"],
            opt(counts), roles["default_count"] or counts[0],
            opt(roles["numeric"]), roles["default_x"],
            opt(roles["numeric"]), roles["default_y"])


@app.callback(Output("mosaic", "selected"),
              Input("seg-attr", "value"), Input("reset", "n_clicks"), Input("data-key", "data"),
              prevent_initial_call=True)
def clear_segment(*_):
    return None


@app.callback(Output("period-sel", "data"),
              Input("g-time", "clickData"), Input("reset", "n_clicks"), Input("data-key", "data"),
              State("period-sel", "data"), prevent_initial_call=True)
def pick_period(click, _r, _k, current):
    """Linked view: clicking a month in chart 2 filters charts 1, 3 and 4."""
    if ctx.triggered_id != "g-time" or not click:
        return None
    p = click["points"][0]["x"]
    return None if p == current else p


@app.callback(Output("chips", "children"),
              Input("mosaic", "selected"), Input("period-sel", "data"), State("seg-attr", "value"))
def chips(seg, period, seg_attr):
    out = []
    if seg is not None:
        out.append(html.Span(f"{nice(seg_attr)} = {seg}", className="chip"))
    if period:
        out.append(html.Span(f"month = {period}", className="chip"))
    return out or html.Span("none (whole campaign)", className="muted")


@app.callback(Output("kpis", "children"),
              Input("data-key", "data"), Input("outcome", "value"), Input("seg-attr", "value"),
              Input("mosaic", "selected"), Input("period-sel", "data"), Input("count-col", "value"))
def kpis(key, outcome, seg_attr, seg, period, count_col):
    df = load_df(key)
    if df is None or outcome not in df:
        return []
    d, pos = filtered(df, None, outcome, seg_attr, seg, period)
    _, pos_all = filtered(df, None, outcome, None, None, None)
    n, k = len(d), int(pos.sum())
    rate = k / n if n else 0
    base = pos_all.mean()
    items = [
        ("Clients called", f"{n:,}", f"{n / len(df):.0%} of file"),
        ("Subscriptions", f"{k:,}", f"{k / max(pos_all.sum(), 1):.0%} of all"),
        ("Subscription rate", f"{rate:.1%}", f"{rate / base:.2f}× overall" if base else ""),
    ]
    if count_col in d:
        items.append((f"Avg {nice(count_col)} per client", f"{d[count_col].mean():.2f}",
                      f"overall {df[count_col].mean():.2f}"))
    return [html.Div(className="kpi", children=[html.Div(lbl, className="kpi-l"),
                                                 html.Div(val, className="kpi-v"),
                                                 html.Div(sub, className="kpi-s")])
            for lbl, val, sub in items]


# ---- Chart 1: custom D3 SegmentMosaic ------------------------------------
@app.callback(Output("mosaic", "data"), Output("mosaic", "attributeLabel"), Output("t1", "children"),
              Input("data-key", "data"), Input("outcome", "value"), Input("seg-attr", "value"),
              Input("period-sel", "data"))
def chart_segments(key, outcome, seg_attr, period):
    """Control 2 (segment dropdown): which way of grouping clients separates converters best?"""
    df = load_df(key)
    if df is None or seg_attr not in df or outcome not in df:
        return [], "", ""
    d, pos = filtered(df, None, outcome, seg_attr, None, period)
    t = du.segment_table(d, seg_attr, pos)
    if t.empty:
        return [], nice(seg_attr), "No clients match the current filters"
    t["rate"] = t["positives"] / t["n"]
    overall = t["positives"].sum() / t["n"].sum()
    big = t[t["n"] >= max(30, 0.01 * t["n"].sum())]
    best = big.sort_values("rate", ascending=False).iloc[0] if not big.empty else t.iloc[0]
    worst = big.sort_values("rate").iloc[0] if not big.empty else t.iloc[-1]
    share_best = best["n"] / t["n"].sum()
    title = (f"'{best['category']}' clients convert at {best['rate'] / overall:.1f}× the average "
             f"but are only {share_best:.0%} of calls; '{worst['category']}' converts at "
             f"{worst['rate'] / overall:.1f}×")
    data = t[["category", "n", "positives"]].to_dict("records")
    return data, nice(seg_attr), title


# ---- Chart 2: volume and conversion over time -----------------------------
@app.callback(Output("g-time", "figure"), Output("t2", "children"),
              Input("data-key", "data"), Input("outcome", "value"), Input("seg-attr", "value"),
              Input("mosaic", "selected"), Input("period-sel", "data"))
def chart_time(key, outcome, seg_attr, seg, period):
    df = load_df(key)
    if df is None or outcome not in df:
        return empty_fig(""), ""
    if "_period" not in df:
        return empty_fig("No month or date column found in this file."), "No time information in this file"
    d, pos = filtered(df, None, outcome, seg_attr, seg, None)
    t = du.period_table(d, pos)
    if t.empty:
        return empty_fig("No clients match the current filters."), "No clients match the current filters"
    r = du.spearman(t["n"], t["rate"])
    colors = [ACCENT if p == period else GREY for p in t["period"]]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.35, 0.65])
    fig.add_bar(x=t["period"], y=t["n"], marker_color=colors, row=1, col=1,
                customdata=np.c_[t["positives"], t["rate"]],
                hovertemplate="%{x}<br>Calls: %{y:,}<br>Subscribed: %{customdata[0]:,}"
                              "<br>Rate: %{customdata[1]:.1%}<extra></extra>")
    fig.add_scatter(x=t["period"], y=t["rate"], mode="lines+markers", row=2, col=1,
                    line=dict(color=ACCENT, width=2),
                    marker=dict(size=[11 if p == period else 6 for p in t["period"]], color=ACCENT),
                    customdata=np.c_[t["n"], t["positives"]],
                    hovertemplate="%{x}<br>Rate: %{y:.1%}<br>Calls: %{customdata[0]:,}"
                                  "<br>Subscribed: %{customdata[1]:,}<extra></extra>")
    overall = pos.mean()
    fig.add_hline(y=overall, line_dash="dash", line_color=INK, line_width=1, row=2, col=1,
                  annotation_text=f"overall {overall:.1%}", annotation_position="top left",
                  annotation_font_size=11)
    base_layout(fig, 380)
    fig.update_layout(dragmode=False)
    fig.update_yaxes(title_text="Calls", row=1, col=1, tickformat="~s")
    fig.update_yaxes(title_text="Subscription rate", tickformat=".0%", row=2, col=1, rangemode="tozero")
    fig.update_xaxes(type="category", tickangle=-45, row=2, col=1)
    fig.update_xaxes(type="category", row=1, col=1)
    peak = t.loc[t["n"].idxmax()]
    if r < -0.3:
        title = (f"Busy months convert worst: the peak month ({peak['period']}, {int(peak['n']):,} calls) "
                 f"converted at {peak['rate']:.1%} (rank correlation of volume vs rate = {r:.2f})")
    elif r > 0.3:
        title = (f"Busier months also converted better (rank correlation {r:.2f}); "
                 f"the peak month was {peak['period']} at {peak['rate']:.1%}")
    else:
        title = (f"Monthly volume says little about conversion here (rank correlation {r:.2f}); "
                 f"rates ranged {t['rate'].min():.0%}–{t['rate'].max():.0%}")
    return fig, title


# ---- Chart 3: diminishing returns and the contact cap --------------------
@app.callback(Output("g-cap", "figure"), Output("t3", "children"), Output("cap-label", "children"),
              Input("data-key", "data"), Input("outcome", "value"), Input("seg-attr", "value"),
              Input("mosaic", "selected"), Input("period-sel", "data"),
              Input("count-col", "value"), Input("cap", "value"))
def chart_cap(key, outcome, seg_attr, seg, period, count_col, cap):
    """Control 3 (cap slider): what share of calls and subscriptions does a cap of N calls cost?"""
    df = load_df(key)
    if df is None or count_col not in df or outcome not in df:
        return empty_fig(""), "", ""
    d, pos = filtered(df, None, outcome, seg_attr, seg, period)
    if d.empty:
        return empty_fig("No clients match the current filters."), "No clients match the current filters", ""
    t = du.count_table(d, count_col, pos)
    saved, lost = du.cap_impact(d, count_col, pos, cap)
    colors = [ACCENT if k <= cap else "#d1d5db" for k in t["k"]]
    fig = go.Figure(go.Bar(
        x=t["label"], y=t["rate"], marker_color=colors,
        error_y=dict(type="data", symmetric=False, array=t["hi"] - t["rate"],
                     arrayminus=t["rate"] - t["lo"], color="#6b7280", thickness=1, width=3),
        customdata=np.c_[t["n"], t["positives"], t["lo"], t["hi"]],
        hovertemplate=(f"{nice(count_col)} = %{{x}}<br>Rate: %{{y:.1%}} "
                       "(95% CI %{customdata[2]:.1%}–%{customdata[3]:.1%})"
                       "<br>Clients: %{customdata[0]:,}<br>Subscribed: %{customdata[1]:,}<extra></extra>"),
    ))
    base_layout(fig, 340)
    fig.add_vline(x=cap - 0.5 - t["k"].min() + 1, line_color=INK, line_dash="dot", line_width=1.2)
    fig.add_annotation(x=cap - 0.5 - t["k"].min() + 1, y=1, yref="paper", xanchor="left",
                       text=f" cap = {cap}", showarrow=False, font=dict(size=11))
    fig.update_xaxes(title_text=f"{nice(count_col)} (calls to this client in the campaign)", type="category")
    fig.update_yaxes(title_text="Subscription rate", tickformat=".0%", rangemode="tozero")
    first = t.iloc[0]
    title = (f"A cap of {cap} calls per client would save {saved:.0%} of calls and lose "
             f"{lost:.0%} of subscriptions; rate falls from {first['rate']:.1%} on the first call")
    label = f"Cap on calls per client: {cap}   ·   count column:"
    return fig, title, label


# ---- Chart 4: relationship between two quantitative attributes ----------
@app.callback(Output("g-heat", "figure"), Output("t4", "children"),
              Input("data-key", "data"), Input("outcome", "value"), Input("seg-attr", "value"),
              Input("mosaic", "selected"), Input("period-sel", "data"),
              Input("hx", "value"), Input("hy", "value"))
def chart_heat(key, outcome, seg_attr, seg, period, xcol, ycol):
    """Controls 4-5 (x/y dropdowns): which pair of numeric conditions marks high conversion?"""
    df = load_df(key)
    if df is None or xcol not in df or ycol not in df or outcome not in df:
        return empty_fig(""), ""
    if xcol == ycol:
        return empty_fig("Pick two different attributes."), "Pick two different attributes"
    d, pos = filtered(df, None, outcome, seg_attr, seg, period)
    if len(d) < du.MIN_CELL:
        return empty_fig("Too few clients for the current filters."), "Too few clients for the current filters"
    z, nmat = du.heat_table(d, xcol, ycol, pos)
    zmax = float(np.nanpercentile(z.values, 95)) if np.isfinite(z.values).any() else 1
    fig = go.Figure(go.Heatmap(
        x=z.columns, y=z.index, z=z.values, customdata=nmat.values,
        colorscale=[[0, "#f0fdfa"], [0.5, "#2dd4bf"], [1, "#134e4a"]], zmin=0, zmax=max(zmax, 0.01),
        colorbar=dict(title=dict(text="Rate", side="right"), tickformat=".0%", thickness=12),
        hovertemplate=(f"{nice(xcol)} ≈ %{{x:.3g}}<br>{nice(ycol)} ≈ %{{y:.3g}}"
                       "<br>Subscription rate: %{z:.1%}<br>Clients: %{customdata:,}<extra></extra>"),
        hoverongaps=False, xgap=1, ygap=1,
    ))
    base_layout(fig, 380)
    fig.update_layout(plot_bgcolor="#f9fafb")
    fig.update_xaxes(title_text=nice(xcol), showgrid=False)
    fig.update_yaxes(title_text=nice(ycol), showgrid=False)
    # Takeaway: compare rate in the low vs high third of each attribute.
    def thirds(col):
        q = d[col].rank(pct=True, method="average")
        return pos[q <= 1 / 3].mean(), pos[q > 2 / 3].mean()
    xl, xh = thirds(xcol)
    yl, yh = thirds(ycol)
    cand = [(abs(xh - xl), xcol, xl, xh), (abs(yh - yl), ycol, yl, yh)]
    _, col, lo, hi = max(cand)
    direction = "low" if lo > hi else "high"
    big, small = max(lo, hi), min(lo, hi)
    ratio = f"{big / small:.1f}×" if small > 0 else "far more often"
    title = (f"Clients with {direction} {nice(col)} convert {ratio} as often "
             f"({big:.1%} vs {small:.1%} in the opposite third)")
    return fig, title


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))

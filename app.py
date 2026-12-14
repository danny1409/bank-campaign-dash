"""Campaign Targeting Explorer: a Dash app for bank telemarketing managers.

Four linked charts answer: whom to call, when to call, and when to stop calling.
Run locally:  python app.py   ->  http://127.0.0.1:8050
"""
import os
import uuid

import numpy as np
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from plotly.subplots import make_subplots

import data_utils as du
from segment_mosaic import SegmentMosaic

TEAL, GREY, LIGHT, INK = "#0f766e", "#9ca3af", "#d1d5db", "#111827"
SEGMENT_OPTIONS = ["job", "age_group", "poutcome", "contact"]
HEAT_OPTIONS = ["age", "euribor3m", "nr.employed", "cons.conf.idx"]

# Datasets kept in memory, keyed by an id stored in the browser. The UCI file is loaded at start.
UCI = os.path.join(os.path.dirname(__file__), "data", "bank-additional-full.csv")
DATA = {"uci": du.clean(du.read_csv(UCI))}


def get_data(key, seg_attr=None, seg=None, period=None):
    """The current dataset with the click filters applied."""
    d = DATA.get(key, DATA["uci"])[0]
    if seg is not None and seg_attr:
        d = d[d[seg_attr].astype(str) == str(seg)]
    if period:
        d = d[d["period"].astype(str) == period]
    return d


def pct(x):
    return f"{x:.1%}" if x < 0.2 else f"{x:.0%}"


def style(fig, height):
    fig.update_layout(template="simple_white", height=height, showlegend=False, dragmode=False,
                      margin=dict(l=60, r=20, t=10, b=50), font=dict(family="Inter, sans-serif", size=12),
                      hoverlabel=dict(bgcolor=INK, font_color="white"))
    return fig


def message(text):
    fig = go.Figure()
    fig.add_annotation(text=text, showarrow=False, font=dict(size=14, color="#6b7280"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, 340)


def card(n, body, hint, controls=None):
    return html.Div(className="card", children=[
        html.H3(id=f"title{n}", className="card-title"),
        html.P(id=f"sub{n}", className="card-sub"),
        html.Div(controls, className="card-controls") if controls else None,
        body,
        html.P(hint, className="card-hint"),
    ])


def dropdown(id, options, value):
    return dcc.Dropdown(id=id, options=[{"label": du.NAMES[c], "value": c} for c in options],
                        value=value, clearable=False)


# ---------------------------------------------------------------- layout
app = Dash(__name__, title="Campaign Targeting Explorer")
server = app.server

app.layout = html.Div(className="page", children=[
    dcc.Store(id="data-key", data="uci"),
    dcc.Store(id="period"),
    html.H1("Campaign Targeting Explorer"),
    html.P("Plan the next term-deposit campaign: whom to call, when to call, and when to stop.",
           className="lede"),

    html.Div(className="bar", children=[
        dcc.Upload(id="upload", className="upload",
                   children=html.Div(["Drop or ", html.B("select"), " a campaign CSV with the UCI column names"])),
        html.Div(id="status", className="status"),
    ]),
    html.Div(className="bar", children=[
        html.Div([html.Label("Group clients by"), dropdown("seg-attr", SEGMENT_OPTIONS, "job")], className="ctl"),
        html.Div([html.Label("Filters (click a chart to add)"), html.Div(id="chips")], className="ctl wide"),
        html.Button("Clear filters", id="reset", className="btn"),
    ]),
    html.Div(id="kpis", className="kpis"),

    html.Div(className="grid", children=[
        card(1, SegmentMosaic(id="mosaic", height=380),
             "Width = share of calls. Height = subscription rate. Click a column to filter the other charts."),
        card(2, dcc.Graph(id="g-time", config={"displayModeBar": False}),
             "Top: calls per month. Bottom: share who subscribed. Click a month to filter the other charts."),
        card(3, dcc.Graph(id="g-calls", config={"displayModeBar": False}),
             f"Teal bars are kept by the cap, grey bars are cut. Counts with under {du.MIN_CLIENTS} clients are hidden.",
             controls=[html.Label("Most calls per client"),
                       dcc.Slider(id="cap", min=1, max=10, step=1, value=4,
                                  marks={i: str(i) for i in range(1, 11)})]),
        card(4, dcc.Graph(id="g-heat", config={"displayModeBar": False}),
             f"Darker = higher subscription rate. Blank cells have fewer than {du.MIN_CLIENTS} clients.",
             controls=[html.Label("Across"), dropdown("hx", HEAT_OPTIONS, "age"),
                       html.Label("Down"), dropdown("hy", HEAT_OPTIONS, "euribor3m")]),
    ]),
    html.Footer("Data: Moro, Cortez and Rita (2014), UCI Bank Marketing dataset, CC BY 4.0."),
])


# ---------------------------------------------------------------- data and filters
@app.callback(Output("data-key", "data"), Output("status", "children"),
              Input("upload", "contents"), State("upload", "filename"))
def load(contents, filename):
    """Control 1: upload another campaign file with the same columns."""
    if contents is None:
        df, notes = DATA["uci"]
        return "uci", f"Showing the UCI file: {len(df):,} calls. " + " ".join(notes)
    try:
        df, notes = du.clean(du.read_upload(contents))
    except Exception as e:  # show any problem with the file to the user
        return no_update, html.Span(f"Could not read {filename}: {e}", className="err")
    key = uuid.uuid4().hex
    DATA[key] = (df, notes)
    return key, f"Showing {filename}: {len(df):,} calls. " + " ".join(notes)


@app.callback(Output("mosaic", "selected"),
              Input("seg-attr", "value"), Input("reset", "n_clicks"), Input("data-key", "data"))
def clear_segment(*_):
    return None


@app.callback(Output("period", "data"),
              Input("g-time", "clickData"), Input("reset", "n_clicks"), Input("data-key", "data"),
              State("period", "data"), prevent_initial_call=True)
def pick_month(click, _reset, _key, current):
    """Control 4: clicking a month filters charts 1, 3 and 4. Clicking it again clears it."""
    if ctx.triggered_id != "g-time" or not click:
        return None
    month = click["points"][0]["customdata"][0]
    return None if month == current else month


@app.callback(Output("chips", "children"), Output("kpis", "children"),
              Input("data-key", "data"), Input("seg-attr", "value"), Input("mosaic", "selected"),
              Input("period", "data"))
def summary(key, seg_attr, seg, period):
    chips = []
    if seg is not None:
        chips.append(html.Span(f"{du.NAMES[seg_attr]}: {seg}", className="chip"))
    if period:
        chips.append(html.Span(f"month: {period}", className="chip"))
    d, everyone = get_data(key, seg_attr, seg, period), get_data(key)
    rate, base = d["subscribed"].mean() if len(d) else 0, everyone["subscribed"].mean()
    kpis = [("Calls", f"{len(d):,}", f"{len(d) / len(everyone):.0%} of all calls"),
            ("Subscriptions", f"{d['subscribed'].sum():,}", f"{d['subscribed'].sum() / everyone['subscribed'].sum():.0%} of all"),
            ("Subscription rate", pct(rate), f"average {pct(base)}")]
    return (chips or html.Span("none: whole campaign", className="muted"),
            [html.Div([html.Div(a, className="kpi-l"), html.Div(b, className="kpi-v"), html.Div(c, className="kpi-s")],
                      className="kpi") for a, b, c in kpis])


# ---------------------------------------------------------------- chart 1: who subscribes (custom D3)
@app.callback(Output("mosaic", "data"), Output("mosaic", "attributeLabel"),
              Output("title1", "children"), Output("sub1", "children"),
              Input("data-key", "data"), Input("seg-attr", "value"), Input("period", "data"))
def chart_segments(key, seg_attr, period):
    """Control 2: the dropdown picks which attribute groups the clients."""
    t = du.by_group(get_data(key, period=period), seg_attr)
    if t.empty:
        return [], "", "No calls match the filters", ""
    avg = t["positives"].sum() / t["n"].sum()
    t["share"] = t["n"] / t["n"].sum()
    ranked = t[t["n"] >= du.MIN_CLIENTS] if (t["n"] >= du.MIN_CLIENTS).any() else t
    ranked = ranked.sort_values("rate", ascending=False)
    best, worst = ranked.iloc[0], ranked.iloc[-1]
    W = lambda r: du.who(r[seg_attr])  # noqa: E731
    if len(ranked) >= 4:
        title = f"{W(best).capitalize()} and {W(ranked.iloc[1])} subscribe most; {W(worst)} least"
    elif len(ranked) == 3:
        title = f"{W(best).capitalize()} subscribe most; {W(worst)} least"
    else:
        title = f"{W(best).capitalize()} subscribe more often than {W(worst)}"
    sub = (f"{W(best).capitalize()}: {pct(best['rate'])} subscribe, {pct(best['share'])} of calls. "
           f"{W(worst).capitalize()}: {pct(worst['rate'])}, {pct(worst['share'])} of calls. Average: {pct(avg)}.")
    data = t.rename(columns={seg_attr: "category"})[["category", "n", "positives"]].to_dict("records")
    return data, du.NAMES[seg_attr], title, sub


# ---------------------------------------------------------------- chart 2: when (volume vs conversion)
@app.callback(Output("g-time", "figure"), Output("title2", "children"), Output("sub2", "children"),
              Input("data-key", "data"), Input("seg-attr", "value"), Input("mosaic", "selected"),
              Input("period", "data"))
def chart_time(key, seg_attr, seg, period):
    t = du.by_group(get_data(key, seg_attr, seg), "period").sort_values("period")
    if t.empty:
        return message("No calls match the filters."), "No calls match the filters", ""
    t["key"] = t["period"].astype(str)
    t["label"] = t["period"].dt.strftime("%b %Y" if t["period"].dt.year.nunique() > 1 else "%b")
    picked = t["key"] == period
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.4, 0.6])
    fig.add_bar(x=t["label"], y=t["n"], marker_color=np.where(picked, TEAL, GREY), customdata=t[["key"]],
                hovertemplate="%{x}: %{y:,} calls<extra></extra>", row=1, col=1)
    fig.add_scatter(x=t["label"], y=t["rate"], mode="lines+markers", line_color=TEAL,
                    marker_size=np.where(picked, 12, 6), customdata=t[["key", "n"]],
                    hovertemplate="%{x}: %{y:.1%} of %{customdata[1]:,} calls subscribed<extra></extra>",
                    row=2, col=1)
    avg = t["positives"].sum() / t["n"].sum()
    fig.add_hline(y=avg, line_dash="dash", line_width=1, row=2, col=1,
                  annotation_text=f"average {pct(avg)}", annotation_position="top left")
    style(fig, 380)
    fig.update_yaxes(title_text="Calls", tickformat="~s", row=1, col=1)
    fig.update_yaxes(title_text="Subscribed", tickformat=".0%", rangemode="tozero", row=2, col=1)
    fig.update_xaxes(tickangle=-45, row=2, col=1)

    r = t["n"].corr(t["rate"], method="spearman")
    peak = t.loc[t["n"].idxmax()]
    if r < -0.3:
        title = "The busiest months had the lowest subscription rates"
    elif r > 0.3:
        title = "Busier months also had higher subscription rates"
    else:
        title = "Call volume and subscription rate moved independently"
    sub = f"Busiest month: {peak['label']}, {peak['n']:,} calls, {pct(peak['rate'])} subscribed."
    return fig, title, sub


# ---------------------------------------------------------------- chart 3: when to stop calling
@app.callback(Output("g-calls", "figure"), Output("title3", "children"), Output("sub3", "children"),
              Input("data-key", "data"), Input("seg-attr", "value"), Input("mosaic", "selected"),
              Input("period", "data"), Input("cap", "value"))
def chart_calls(key, seg_attr, seg, period, cap):
    """Control 5: the slider sets a cap on calls per client."""
    d = get_data(key, seg_attr, seg, period)
    if d.empty:
        return message("No calls match the filters."), "No calls match the filters", ""
    t = du.calls_table(d)
    t = t[t["n"] >= du.MIN_CLIENTS]  # rates from very few clients are noise
    saved, lost = du.cap_impact(d, cap)
    fig = go.Figure(go.Bar(x=t["label"], y=t["rate"], marker_color=np.where(t["calls"] <= cap, TEAL, LIGHT),
                           customdata=t["n"], texttemplate="%{y:.0%}", textposition="outside",
                           hovertemplate="Call %{x}: %{y:.1%} of %{customdata:,} clients subscribed<extra></extra>"))
    style(fig, 340)
    fig.update_xaxes(title_text="Calls to the same client in this campaign", type="category")
    fig.update_yaxes(title_text="Subscribed", tickformat=".0%", range=[0, t["rate"].max() * 1.2])
    title = f"Stopping at {cap} calls saves {saved:.0%} of calls and loses {lost:.0%} of subscriptions"
    first, at_cap = t.iloc[0], t[t["calls"] == min(cap, t["calls"].max())].iloc[0]
    sub = (f"{pct(first['rate'])} of clients called once subscribed, against {pct(at_cap['rate'])} "
           f"of clients called {at_cap['label']} times.")
    return fig, title, sub


# ---------------------------------------------------------------- chart 4: under which conditions
@app.callback(Output("g-heat", "figure"), Output("title4", "children"), Output("sub4", "children"),
              Input("data-key", "data"), Input("seg-attr", "value"), Input("mosaic", "selected"),
              Input("period", "data"), Input("hx", "value"), Input("hy", "value"))
def chart_heat(key, seg_attr, seg, period, xcol, ycol):
    """Control 6: the two dropdowns pick the attributes on each axis."""
    d = get_data(key, seg_attr, seg, period)
    if xcol == ycol:
        return message("Pick two different attributes."), "Pick two different attributes", ""
    if len(d) < du.MIN_CLIENTS or d[xcol].nunique() < 2 or d[ycol].nunique() < 2:
        return message("Too few calls for the current filters."), "Too few calls for the current filters", ""
    g = (d.assign(x=du.equal_bins(d[xcol]), y=du.equal_bins(d[ycol]))
         .groupby(["y", "x"], observed=False)["subscribed"].agg(["mean", "size"]))
    rate = g["mean"].where(g["size"] >= du.MIN_CLIENTS).unstack()
    size = g["size"].unstack()
    fig = go.Figure(go.Heatmap(
        x=rate.columns.astype(str), y=rate.index.astype(str), z=rate.values, customdata=size.values,
        text=[[pct(v) if v == v else "" for v in row] for row in rate.values], texttemplate="%{text}",
        colorscale=[[0, "#f0fdfa"], [1, "#134e4a"]], zmin=0, showscale=False, xgap=2, ygap=2,
        hovertemplate="%{x}, %{y}: %{z:.1%} of %{customdata:,} clients subscribed<extra></extra>"))
    style(fig, 380)
    fig.update_xaxes(title_text=du.NAMES[xcol], type="category")
    fig.update_yaxes(title_text=du.NAMES[ycol], type="category")

    # Title: which attribute splits the rate more, comparing its lowest and highest thirds.
    effects = []
    for col in (xcol, ycol):
        lo, hi = du.low_high_rates(d, col)
        effects.append((max(lo, hi) / max(min(lo, hi), 1e-9), col, lo, hi))
    effects.sort(reverse=True)
    (ratio, col, lo, hi), (ratio2, other, *_) = effects
    title = f"Subscription rate is {ratio:.1f}× higher when {du.NAMES[col]} is {'low' if lo > hi else 'high'}"
    sub = (f"Lowest third of {du.NAMES[col]}: {pct(lo)} subscribe. Highest third: {pct(hi)}. "
           f"For {du.NAMES[other]} the gap is {ratio2:.1f}×.")
    return fig, title, sub


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))

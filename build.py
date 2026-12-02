"""Build the data-story website (site/index.html) from the team's aggregated outputs.

    python site/build.py

Reads only aggregated results: outputs/<member>/key_numbers.json, the small result tables in
outputs/<member>/*.csv, the "Dashboard tiles" and slide titles in slides/<member>.md and the
Tableau link in tableau/README.md. It never reads the Yelp data and never copies restaurant-level
files into site/ (the site is public, the data is not ours to redistribute).

Chapters whose owner has not delivered yet show a "being written" note; run the script again
after their work lands on main and the chapter fills in by itself.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs_version
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = ROOT / "outputs"

# Same colours as src/yelp/style.py
OPEN, CLOSED, GREEN, NEUTRAL = "#2a78d6", "#eb6834", "#1baf7a", "#898781"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
REPO_URL = "https://github.com/nikola051099/yelp-restaurant-survival"


# ------------------------------------------------------------------ inputs
def key_numbers(member: str) -> dict | None:
    p = OUT / member / "key_numbers.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def table(member: str, name: str) -> pd.DataFrame | None:
    p = OUT / member / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else None


def slide_info(member: str) -> tuple[list[tuple[str, str]], list[str]]:
    """(dashboard tiles as (value, label), slide titles) from slides/<member>.md."""
    p = ROOT / "slides" / f"{member}.md"
    if not p.exists():
        return [], []
    text = p.read_text(encoding="utf-8")
    tiles = []
    m = re.search(r"## Dashboard tiles\n(.*?)(?=\n## |\n---|\Z)", text, re.S)
    if m:
        tiles = [(a.strip(), b.strip()) for a, b in re.findall(r"^- `([^|`]+)\|([^`]+)`", m.group(1), re.M)]
    titles = [t.strip() for t in re.findall(r"^## Slide \d+: (.+)$", text, re.M)]     # main slides only (not 5b, extras)
    return tiles, titles


def tableau_link() -> str | None:
    p = ROOT / "tableau" / "README.md"
    if not p.exists():
        return None
    m = re.search(r"\*\*Published link:\*\*\s*(https://public\.tableau\.com/\S+)", p.read_text(encoding="utf-8"))
    return m.group(1) if m else None


# ------------------------------------------------------------------ charts
def base(fig: go.Figure, height: int = 420, **kw) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=13, color=INK), hoverlabel=dict(font_family=FONT),
        legend=dict(orientation="h", y=1.08, x=0, bgcolor="rgba(0,0,0,0)"), **kw)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor="#c3c2b7", automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    return fig


def div(fig: go.Figure) -> str:
    return fig.to_html(full_html=False, include_plotlyjs=False, config={"displayModeBar": False, "responsive": True})


def err(d: pd.DataFrame, rate="closure_rate_pct", lo="ci_low_pct", hi="ci_high_pct") -> dict:
    return dict(type="data", symmetric=False, array=d[hi] - d[rate], arrayminus=d[rate] - d[lo], color=INK_2, thickness=1.2, width=0)


def chart_cuisine() -> str | None:
    d = table("chen", "04_closure_by_cuisine")
    if d is None:
        return None
    d = d.sort_values("closure_rate_pct")
    fig = go.Figure(go.Scatter(
        x=d["closure_rate_pct"], y=d["primary_cuisine"], mode="markers", marker=dict(color=CLOSED, size=10), error_x=err(d),
        customdata=d[["n"]], hovertemplate="%{y}: <b>%{x:.0f}% closed</b> (%{customdata[0]:,} restaurants)<extra></extra>"))
    fig.update_xaxes(ticksuffix="%", title="Closed restaurants (line = 95% confidence interval)")
    return div(base(fig, 640))


def chart_chain() -> str | None:
    d = table("chen", "05_chain_vs_independent")
    if d is None:
        return None
    d = d.sort_values("closure_rate_pct", ascending=False)
    fig = go.Figure(go.Bar(
        x=d["type"], y=d["closure_rate_pct"], marker_color=[CLOSED if t == "Independent" else NEUTRAL for t in d["type"]],
        error_y=err(d), text=[f"{v:.0f}%" for v in d["closure_rate_pct"]], textposition="outside", cliponaxis=False,
        customdata=d[["n"]], hovertemplate="%{x}: <b>%{y:.1f}% closed</b> (%{customdata[0]:,} restaurants)<extra></extra>", width=0.5))
    fig.update_yaxes(ticksuffix="%", range=[0, 45])
    return div(base(fig, 340))


def chart_months() -> str | None:
    d = table("chen", "02_closures_per_month")
    if d is None:
        return None
    fig = go.Figure(go.Scatter(x=d["closure_month"], y=d["n_closures"], mode="lines", line=dict(color=CLOSED, width=2),
                               hovertemplate="%{x|%B %Y}: <b>%{y} closures</b><extra></extra>"))
    peak = d[d["closure_month"].astype(str).str.startswith("2020-03")]
    if len(peak):
        fig.add_annotation(x=peak["closure_month"].iloc[0], y=int(peak["n_closures"].iloc[0]), text="March 2020: COVID-19",
                           showarrow=True, arrowhead=0, ax=-100, ay=18, font=dict(color=INK))
    fig.update_yaxes(title="Closures per month (estimated date)", rangemode="tozero")
    return div(base(fig, 360))


def chart_distance() -> str | None:
    d = table("chen", "09_closure_by_distance_from_centre")
    if d is None:
        return None
    rings = ["under 2 km", "2-5 km", "5-15 km", "over 15 km"]
    colours = {"Philadelphia": CLOSED, "St. Louis": OPEN, "Nashville": GREEN, "Tampa": "#eda100"}
    fig = go.Figure()
    for m, g in d.groupby("metro"):
        g = g.set_index("ring").reindex(rings).reset_index()
        fig.add_trace(go.Scatter(x=g["ring"], y=g["closure_rate_pct"], name=m, mode="lines+markers",
                                 line=dict(color=colours.get(m, NEUTRAL), width=2.5), marker=dict(size=9), customdata=g[["n"]],
                                 hovertemplate=m + ", %{x}: <b>%{y:.0f}% closed</b> (%{customdata[0]:,} restaurants)<extra></extra>"))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero", title="Closed restaurants")
    fig.update_xaxes(title="Distance from the city centre")
    return div(base(fig, 400))


def chart_income_density() -> str | None:
    a, b = table("chen", "08_closure_by_income_quintile"), table("chen", "08_closure_by_restaurants_per_1000")
    if a is None or b is None:
        return None
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=("By income of the zip code", "By restaurants per 1,000 residents"))
    names = ["Poorest fifth", "2nd", "Middle", "4th", "Richest fifth"]
    fig.add_trace(go.Bar(x=[f"{n}<br>{r}" for n, r in zip(names, a["income_range"])], y=a["closure_rate_pct"], marker_color=NEUTRAL,
                         error_y=err(a), hovertemplate="<b>%{y:.1f}% closed</b><extra></extra>", showlegend=False), 1, 1)
    names = ["Fewest", "2nd", "Middle", "4th", "Most"]
    fig.add_trace(go.Bar(x=[f"{n}<br>{r}" for n, r in zip(names, b["range"])], y=b["closure_rate_pct"], marker_color=CLOSED,
                         error_y=err(b), hovertemplate="<b>%{y:.1f}% closed</b><extra></extra>", showlegend=False), 1, 2)
    fig.update_yaxes(ticksuffix="%", range=[0, 46])
    fig.update_annotations(font=dict(size=13, color=INK_2))
    return div(base(fig, 400))


def chart_stars() -> str | None:
    d = table("nikola", "02_closure_rate_by_star_chain_vs_indep")
    if d is None:
        return None
    fig = go.Figure()
    for t, c in [(x, CLOSED if "ndep" in x else NEUTRAL) for x in sorted(d["type"].unique(), reverse=True)]:
        g = d[d["type"] == t].sort_values("stars")
        fig.add_trace(go.Scatter(
            x=g["stars"], y=100 * g["closure_rate"], name=t, mode="lines+markers", line=dict(color=c, width=2.5), marker=dict(size=8),
            error_y=dict(type="data", symmetric=False, array=100 * (g["hi"] - g["closure_rate"]), arrayminus=100 * (g["closure_rate"] - g["lo"]),
                         color=c, thickness=1, width=0),
            customdata=g[["n"]], hovertemplate=t + ", %{x}★: <b>%{y:.0f}% closed</b> (%{customdata[0]:,} restaurants)<extra></extra>"))
    fig.update_xaxes(title="Yelp rating (stars)", dtick=0.5)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero", title="Closed restaurants")
    return div(base(fig, 400))


def chart_event() -> str | None:
    d = table("nikola", "08_event_study_road_to_closure")
    if d is None:
        return None
    fig = go.Figure()
    for g_name, g in d.groupby("group"):
        closed = g_name.lower().startswith("closed")
        g = g.sort_values("k")
        fig.add_trace(go.Scatter(x=g["k"], y=g["checkins_idx"], name="Restaurants that closed" if closed else "Similar restaurants that stayed open",
                                 mode="lines", line=dict(color=CLOSED if closed else OPEN, width=2.5),
                                 hovertemplate="%{x} months: <b>%{y:.0f}</b> (start = 100)<extra></extra>"))
    fig.update_xaxes(title="Months before closing")
    fig.update_yaxes(title="Check-ins (first month = 100)", rangemode="tozero")
    return div(base(fig, 380))


# ------------------------------------------------------------------ page pieces
def pct(x: float, d: int = 0) -> str:
    return f"{100 * x:.{d}f}%"


def figure(chart: str | None, title: str, note: str = "") -> str:
    if chart is None:
        return ""
    return f'<figure><figcaption><b>{title}</b></figcaption>{chart}<p class="note">{note}</p></figure>'


def tiles_html(tiles: list[tuple[str, str]]) -> str:
    return '<div class="tiles">' + "".join(
        f'<div class="tile"><div class="v">{html.escape(v)}</div><div class="l">{html.escape(l)}</div></div>' for v, l in tiles) + "</div>"


def member_chapter(member: str, who: str, pending: str) -> str:
    """Generic chapter body from a member's slide drafts (tiles + findings); a note if they are not on main yet."""
    tiles, titles = slide_info(member)
    if not tiles and not titles:
        return f'<p class="pending">{pending} This chapter is being written by {who} and will appear here when it is merged.</p>'
    findings = "".join(f"<li>{html.escape(t)}</li>" for t in titles)
    return (tiles_html(tiles) if tiles else "") + (f'<ul class="findings">{findings}</ul>' if findings else "")


def build() -> None:
    k = key_numbers("chen")
    if k is None:
        raise SystemExit("outputs/chen/key_numbers.json not found: run notebooks/01_chen_landscape.ipynb first")
    nk = key_numbers("nikola")
    k["closure_rate_overall"] = k["n_sample_closed"] / k["n_analysis_sample"]      # exact share (the stored figure is rounded to 4 digits)

    # copy the two interactive maps (aggregated cells only) next to the page
    maps = SITE / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    have_map = {}
    for name in ["10_graveyard_3d_map", "09_closures_animated_map"]:
        src = ROOT / "figures" / "chen" / f"{name}.html"
        have_map[name] = src.exists()
        if src.exists():
            shutil.copyfile(src, maps / f"{name}.html")

    months = table("chen", "02_closures_per_month")
    covid_ratio = float(months.loc[months["closure_month"].astype(str).str.startswith("2020-03"), "ratio_to_prev_12m"].iloc[0])

    # ---- chapter 1 (Chen)
    ch1 = f"""
<p class="lead">We followed <b>{k['n_analysis_sample']:,}</b> restaurants in 11 North American metro areas through Yelp, from their first review to January 2022.
<b>{k['n_sample_closed']:,}</b> of them are now permanently closed. That is <b>{pct(k['closure_rate_overall'], 1)}</b>: three in every ten.</p>
{tiles_html([(pct(k['closure_rate_overall'], 1), "of restaurants have closed"),
             (f"{pct(k['closure_rate_chain'])} vs {pct(k['closure_rate_independent'])}", "closed: chains vs independents"),
             (pct(k['philadelphia_closure_rate_within_2km']), "closed within 2 km of Philadelphia's centre"),
             (f"{pct(k['closure_rate_least_restaurants_per_capita'])} → {pct(k['closure_rate_most_restaurants_per_capita'])}", "closed, from the least to the most crowded neighbourhoods")])}

<h3>The independent restaurant carries the risk</h3>
<p>The clearest divide is not the cuisine or the city. It is whether the restaurant belongs to a chain. {pct(k['closure_rate_chain'])} of chain outlets have closed,
against {pct(k['closure_rate_independent'])} of independent restaurants, and the gap holds inside every one of the twelve largest cuisines.</p>
{figure(chart_chain(), "Independents close more than twice as often as chains", "Chain = the same name at five or more locations in the data.")}
<p>Cuisine matters too, and it tells the same story from another angle. Formats that are quick, cheap and standardised (wings, burgers, pizza) sit at the bottom.
Sit-down formats with higher costs (new American, Indian, Mediterranean) sit at the top. Price points the same way: {pct(k['closure_rate_price_1'])} of one-dollar-sign
restaurants have closed, {pct(k['closure_rate_price_3'])} of three-dollar-sign ones.</p>
{figure(chart_cuisine(), f"From {pct(k['cuisine_lowest_rate'])} to {pct(k['cuisine_highest_rate'])}: closure rate of the 25 most common cuisines")}

<h3>Downtown is the danger zone</h3>
<p>Which city a restaurant is in changes little: nine of the eleven metros are within a few points of each other. Where it stands <i>inside</i> the city changes a lot.
Within two kilometres of Philadelphia's City Hall, {pct(k['philadelphia_closure_rate_within_2km'])} of restaurants are gone. Beyond fifteen kilometres, {pct(k['philadelphia_closure_rate_beyond_15km'])}.
Part of this is who opens there: the centre is full of independent sit-down restaurants, the suburbs of chains.</p>
{figure(chart_distance(), "The closer to the centre, the more closures")}
"""
    if have_map["10_graveyard_3d_map"]:
        ch1 += f"""
<figure class="wide"><figcaption><b>The restaurant graveyard.</b> Each column is a hexagon about one kilometre wide: its height is the number of restaurants that closed there, its colour the share that closed.
Drag to move, right-drag to rotate, and use the buttons to fly to another city.</figcaption>
<iframe src="maps/10_graveyard_3d_map.html" title="3D map of restaurant closures" loading="lazy"></iframe>
<p class="note"><a href="maps/10_graveyard_3d_map.html">Open the 3D map full screen</a>{' · <a href="maps/09_closures_animated_map.html">Animated map: closures in Philadelphia month by month, 2015 to 2021</a>' if have_map['09_closures_animated_map'] else ''}</p></figure>
"""
    ch1 += f"""
<h3>A rich neighbourhood does not help. A crowded one hurts</h3>
<p>We added US Census data to ask whether restaurants survive better where people earn more. They do not: the closure rate is {pct(k['closure_rate_poorest_income_quintile'])} in the poorest fifth
of zip codes and {pct(k['closure_rate_richest_income_quintile'])} in the richest. What does matter is how many restaurants share the same residents:
{pct(k['closure_rate_least_restaurants_per_capita'])} closed where restaurants are scarce, {pct(k['closure_rate_most_restaurants_per_capita'])} where they are densest.</p>
{figure(chart_income_density(), "Income is flat, saturation is not", "Income and population: US Census Bureau, American Community Survey 2019, by zip code. Edmonton (Canada) is not included.")}

<h3>When they closed</h3>
<p>Yelp says that a restaurant is closed, never when. We date each closure by the restaurant's last sign of life: its last review, tip or check-in.
The dates are approximate, but they follow real events. March 2020 has {k['closures_march_2020']} closures, more than any other month and about {covid_ratio:.1f} times the average of the twelve months before.</p>
{figure(chart_months(), "Closures per month, 2012 to 2021", "The date is the last activity on Yelp, which comes a little before the real closing.")}
"""

    # ---- chapter 2 (Nikola)
    if nk:
        hr = nk.get("cox_hr_per_star")
        ch2 = f"""
<p class="lead">Plot closures against stars and something odd appears: the worst-rated restaurants close <i>less</i> than the average ones. The explanation is the divide from the first chapter.
Most of the worst-rated restaurants are chain outlets, and chains rarely close.</p>
{tiles_html(slide_info('nikola')[0] + [(f"{pct(nk['closure_rate_indep_2_5_or_less'])} vs {pct(nk['closure_rate_indep_4_5_plus'])}", "closed among independents: 2.5 stars or less vs 4.5 or more")])}
{figure(chart_stars(), "Among independents, every extra star means fewer closures", "Line = 95% confidence interval.")}
<p>Holding cuisine, price, city, competition and chain status fixed, one extra star goes with a <b>{pct(1 - hr)} lower risk of closing</b> in any given month.
The effect is about quality, not about the number shown on the page: restaurants that are rounded up to the next half star do no better than those rounded down.</p>
<h3>Customers leave before the stars fall</h3>
<p>Six months before a restaurant closes, its check-ins are down to {nk['event_checkins_idx_closed_t-6']:.0f}% of their earlier level and its reviews to {nk['event_reviews_idx_closed_t-6']:.0f}%.
Similar restaurants that stayed open still receive {nk['event_reviews_idx_open_t-6']:.0f}% of their earlier reviews.
The rating barely moves in that time. The early warning is the traffic, not the stars.</p>
{figure(chart_event(), "Check-ins in the two years before closing")}
"""
    else:
        ch2 = member_chapter("nikola", "Nikola", "How much is one Yelp star worth in survival?")

    ch3 = member_chapter("davoud", "Davoud", "What do customers write before a restaurant closes?")
    ch4 = member_chapter("ayham", "Ayham", "Can a closure be predicted in advance, and what should owners and lenders do?")

    tl = tableau_link()
    # the profile address (…/app/profile/<user>/viz/<workbook>/<sheet>) cannot be put in a frame; the /views/ address can
    m = re.search(r"/viz/([^/?#]+)/([^/?#]+)", tl or "")
    embed = f"https://public.tableau.com/views/{m.group(1)}/{m.group(2)}" if m else tl
    tableau = (f'<iframe class="tableau" src="{embed}?:embed=y&:showVizHome=no&:toolbar=no" title="Restaurant Failure Atlas (Tableau Public)" loading="lazy"></iframe>'
               f'<p class="note"><a href="{tl}">Open the dashboard on Tableau Public</a></p>'
               if tl else '<p class="pending">The interactive dashboard "Restaurant Failure Atlas" (Tableau Public) will be embedded here once it is published.</p>')

    page = TEMPLATE
    for a, b in {
        "__PLOTLY__": f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js",
        "__N__": f"{k['n_analysis_sample']:,}", "__RATE__": pct(k["closure_rate_overall"], 1),
        "__CH1__": ch1, "__CH2__": ch2, "__CH3__": ch3, "__CH4__": ch4, "__TABLEAU__": tableau,
        "__MAP3D__": '<li><a href="maps/10_graveyard_3d_map.html">3D map of closures</a>: all 11 metros</li>' if have_map["10_graveyard_3d_map"] else "",
        "__MAPANIM__": '<li><a href="maps/09_closures_animated_map.html">Animated map</a>: Philadelphia month by month, 2015 to 2021</li>' if have_map["09_closures_animated_map"] else "",
        "__REPO__": REPO_URL, "__DATA_END__": str(k.get("_data_end", "January 2022"))[:10],
        "__FALSE_SILENCE__": pct(k["false_silence_12m"], 1), "__CLOSED_SILENT__": pct(k["closed_silent_12m"]),
        "__ALL_RATE__": pct(k["closure_rate_all_restaurants"], 1),
    }.items():
        page = page.replace(a, b)
    left = re.findall(r"__[A-Z0-9_]+__", page)
    assert not left, f"unfilled placeholders: {left}"
    (SITE / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote site/index.html ({(SITE / 'index.html').stat().st_size / 1e3:.0f} kB); chapters filled: "
          f"1 yes, 2 {'yes' if nk else 'no'}, 3 {'yes' if any(slide_info('davoud')) else 'no'}, 4 {'yes' if any(slide_info('ayham')) else 'no'}; "
          f"Tableau link {'yes' if tl else 'no'}")


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What is a star worth? Why restaurants fail</title>
<meta name="description" content="A data story on __N__ restaurants from the Yelp Open Dataset: who closes, what a star is worth, and what the warning signs are.">
<link rel="stylesheet" href="style.css">
<script src="__PLOTLY__" charset="utf-8"></script>
</head>
<body>
<nav><div class="inner"><a class="brand" href="#top">Why restaurants fail</a>
<span><a href="#who">Who fails</a><a href="#star">A star's worth</a><a href="#voice">Customers</a><a href="#predict">Prediction</a><a href="#explore">Explore</a><a href="#method">Method</a></span></div></nav>

<header id="top"><div class="inner">
<p class="kicker">A Big Data project on the Yelp Open Dataset, built with Apache Spark</p>
<h1>What is a star worth?<br>Why restaurants fail</h1>
<p class="big"><span class="num">__RATE__</span> of the __N__ restaurants we followed on Yelp have closed for good.</p>
<p class="sub">We asked four questions. Who fails? How much does a star protect a restaurant? What do customers write before the end? And can a closure be seen coming?</p>
</div></header>

<main>
<section id="who"><div class="inner"><p class="chapter">Chapter 1</p><h2>Who fails, and where</h2>__CH1__</div></section>
<section id="star" class="alt"><div class="inner"><p class="chapter">Chapter 2</p><h2>What a star is worth</h2>__CH2__</div></section>
<section id="voice"><div class="inner"><p class="chapter">Chapter 3</p><h2>What customers say</h2>__CH3__</div></section>
<section id="predict" class="alt"><div class="inner"><p class="chapter">Chapter 4</p><h2>Seeing it coming: prediction and advice</h2>__CH4__</div></section>

<section id="explore"><div class="inner"><p class="chapter">Explore</p><h2>Ask your own questions</h2>
<p>Filter the restaurants by city, cuisine, price, rating and chain status.</p>
__TABLEAU__
<ul class="links">
__MAP3D__
__MAPANIM__
<li><a href="__REPO__">Code and notebooks on GitHub</a> (private course repository)</li>
</ul></div></section>

<section id="method" class="alt"><div class="inner"><p class="chapter">Method</p><h2>How to read these numbers</h2>
<ul class="method">
<li><b>The data.</b> The Yelp Open Dataset: about 9 GB of raw files covering 11 metro areas, processed with Apache Spark. We keep restaurants with at least 10 reviews (__N__). Data end: __DATA_END__.</li>
<li><b>"Closed" is Yelp's flag.</b> It says a restaurant is permanently closed, not why. Owners also retire, sell or move. Counting restaurants with fewer than 10 reviews as well, __ALL_RATE__ have closed.</li>
<li><b>Closing dates are estimates.</b> We use the last review, tip or check-in. Only __FALSE_SILENCE__ of open restaurants have been silent for over a year, against __CLOSED_SILENT__ of closed ones, so silence is a good sign of closure. The date is right to the year, not to the month.</li>
<li><b>Patterns, not causes.</b> Chains, prices, cuisines and locations overlap. Chapter 1 describes; chapters 2 and 4 hold several factors fixed at once.</li>
<li><b>Not the whole country.</b> Eleven metro areas, and only restaurants that appeared on Yelp.</li>
<li><b>No raw data here.</b> This page shows aggregated results only. The Yelp data itself cannot be redistributed.</li>
</ul></div></section>
</main>

<footer><div class="inner">University Big Data project by Chen, Nikola, Davoud and Ayham. Data: Yelp Open Dataset; US Census Bureau, American Community Survey 2019. Not affiliated with Yelp.</div></footer>
</body>
</html>
"""

if __name__ == "__main__":
    build()

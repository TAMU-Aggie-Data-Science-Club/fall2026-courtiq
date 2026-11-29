"""Presentation UI consuming only compact app-ready files and trusted models."""
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo
import json
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from src.pipeline import APP
from src.features import scouting,impact
from src.features.breakout import season_features

SOURCE_NBA="https://www.kaggle.com/datasets/eoinamoore/historical-nba-data-and-player-box-scores"
SOURCE_ODDS="https://www.kaggle.com/datasets/cviaxmiwnptr/nba-betting-data-october-2007-to-june-2024"


@st.cache_resource(show_spinner=False)
def table(name,version):
    path=APP/f"{name}.csv.gz"
    columns = ["game_id","player_id","team_id","opponent_id","date","season","season_start","player_name","minutes","played","home","points","rebounds","assists","pra"] if name == "player_games" else None
    frame=pd.read_csv(path,low_memory=False,usecols=columns)
    if "date" in frame: frame["date"]=pd.to_datetime(frame.date)
    return frame


COLORS = dict(zip("ATL BOS BKN CHA CHI CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHX POR SAC SAN TOR UTA WAS".split(),
    "#cc3448 #168458 #667788 #008994 #d23753 #a33954 #1675af #bd902d #d33753 #317aca #d43a50 #bf942c #c34455 #8055ad #6382b4 #b93955 #23855d #3675a2 #aa8049 #e37935 #168cb6 #247eb1 #3978bd #8959ac #c94745 #8153a5 #808890 #c33b51 #795daa #c94355".split()))


# Each team's second brand color, tuned to stay readable on light and dark pages. Used when two
# teams' primary colors are too close to tell apart (Kings vs Lakers, Bulls vs Heat, ...).
SECONDARY_COLORS = dict(zip("ATL BOS BKN CHA CHI CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHX POR SAC SAN TOR UTA WAS".split(),
    "#e8b02a #b9a06a #a7b0b8 #4b3f8f #3a4148 #b8902f #a3aeb8 #24508f #1f5bab #c99a2e #a3aeb8 #1f3f7a #1f5bab #c99a2e #3b4f73 #e08b2e #c9b48a #5f8a3a #1f3f6b #1f5bab #e06a3b #a3aeb8 #c33b51 #e06a2e #3a4148 #9ea8b0 #3a4148 #c2a868 #2f3338 #1f4f8f".split()))


def team_code(teams, tid):
    code = teams.loc[teams.team_id.eq(tid), "team_code"]
    return code.iloc[0] if len(code) else None


def team_color(teams, tid):
    return COLORS.get(team_code(teams, tid), "#db7335")


def dark():
    """True when the viewer turned on the sidebar dark-mode switch (per session)."""
    return bool(st.session_state.get("dark_mode", False))


SHARED_STYLE = """
<style>
[data-baseweb="calendar"][role="application"] [role="gridcell"][aria-label^="Choose"]:hover > div {
    background:#f2d9c8 !important;color:#202c36 !important;border-radius:50%;}
.ciq-table-wrap {overflow-x:auto; border:1px solid #8794a455; border-radius:.65rem; margin:.35rem 0 1rem;}
.ciq-table {width:100%; border-collapse:collapse; font-size:.9rem;}
.ciq-table th {text-align:left; font-weight:650; padding:.55rem .75rem; white-space:nowrap;
    background:color-mix(in srgb,currentColor 7%,transparent); border-bottom:1px solid #8794a455;}
.ciq-table td {padding:.5rem .75rem; border-bottom:1px solid #8794a430;}
.ciq-table tr:last-child td {border-bottom:0;}
.ciq-table .num {text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap;}
.ciq-table th.num {text-align:right;}
.ciq-table tr.is-selected td {background:color-mix(in srgb,#b54b1c 15%,transparent); font-weight:650;}
.ciq-table tr.is-gap td {text-align:center; padding:.15rem; opacity:.6;}
.ciq-table th.group {text-align:center; border-bottom:0;}
.ciq-intro {font-size:1.02rem; margin:-.25rem 0 .9rem;}
.ciq-steps {display:flex; flex-wrap:wrap; gap:.4rem .9rem; margin:0 0 .9rem; font-size:.9rem;}
.ciq-steps span {display:inline-flex; align-items:center; gap:.4rem;}
.ciq-steps b {display:inline-flex; align-items:center; justify-content:center; width:1.4rem; height:1.4rem;
    border-radius:50%; background:#b54b1c; color:#fff; font-size:.8rem;}
.ciq-cards {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.7rem;}
.ciq-card {min-width:0; padding:.8rem 1rem; border:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
    border-top:4px solid var(--accent); border-radius:.7rem; background:color-mix(in srgb,var(--accent) 9%,transparent);}
.ciq-card h4 {margin:.15rem 0 .5rem; padding:0; font-size:clamp(1rem,3vw,1.35rem);}
.ciq-card small {font-size:.82rem;}
.ciq-stat-row {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.5rem;}
.ciq-stat {padding:.45rem .55rem; border-radius:.5rem; background:color-mix(in srgb,var(--accent) 10%,transparent);}
.ciq-stat b {display:block; font-size:.78rem; letter-spacing:.02em;}
.ciq-stat strong {display:block; font-size:1.45rem; line-height:1.2;}
.ciq-stat span {display:block; font-size:.78rem;}
@media(max-width:640px) {
    .ciq-cards {grid-template-columns:1fr;}
    .ciq-table {font-size:.82rem;}
    .ciq-table th, .ciq-table td {padding:.45rem .5rem;}
    .ciq-steps {font-size:.85rem;}
}
</style>
"""

LIGHT_STYLE = """
<style>
/* Light mode: Streamlit draws captions at 60% opacity (about 4:1 contrast on the cream page).
   Use near-black text at full opacity so notes stay readable while staying a step below body text. */
.stApp [data-testid="stMain"] [data-testid="stCaptionContainer"] {opacity:1; color:#2b3640;}
.stApp [data-testid="stMain"] [data-testid="stCaptionContainer"] :is(p, strong, span, a) {color:#2b3640;}
.stApp .st-key-team_spread [data-testid="stWidgetLabel"] p {color:#202c36b8;}
</style>
"""

DARK_STYLE = """
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"],
[data-testid="stBottomBlockContainer"] {background:#121b22 !important; color:#ece6da;}
.stApp [data-testid="stMain"] :is(h1,h2,h3,h4,h5,h6,p,li,label,strong,b,td,th,summary) {color:#ece6da;}
.stApp [data-testid="stMain"] [data-testid="stMarkdownContainer"] {color:#ece6da;}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
.stApp [data-testid="stWidgetLabel"] p {color:#b9c2c8 !important;}
[data-testid="stHeader"] button, [data-testid="stToolbar"] * {color:#ece6da;}
.stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"], .stApp [data-baseweb="input"] > div,
.stApp [data-baseweb="base-input"], .stApp input, .stApp textarea {
    background:#1b2731 !important; color:#ece6da !important; border-color:#3a4a56 !important;}
.stApp :is([data-baseweb="input"], [data-baseweb="select"] > div):focus-within,
.stApp :is(input, textarea):focus {
    outline:2px solid #f2a46f; outline-offset:1px;}
.stApp :is([data-baseweb="input"], [data-baseweb="select"]):focus-within input:focus {
    outline:none;}
.stApp [data-baseweb="select"] svg, .stApp [data-testid="stNumberInput"] button svg {fill:#ece6da; color:#ece6da;}
.stApp [data-testid="stNumberInput"] button {background:#22313c; color:#ece6da; border-color:#3a4a56;}
.stApp .st-key-team_spread :is([data-baseweb="input"], [data-baseweb="base-input"]):has(input:disabled),
.stApp .st-key-team_spread input:disabled,
.stApp .st-key-team_spread button:disabled {
    background:#29333b !important; color:#b9c2c8 !important; border-color:#4a555e !important;
    opacity:1;
}
.stApp .st-key-team_spread input:disabled {-webkit-text-fill-color:#b9c2c8 !important;}
.stApp .st-key-team_spread button:disabled svg {fill:#8e9aa3; color:#8e9aa3;}
[data-baseweb="popover"] > div, [data-baseweb="menu"], [data-baseweb="popover"] ul, [role="listbox"],
[data-baseweb="calendar"], [data-baseweb="calendar"] > div, [data-testid="stPopoverBody"] {
    background:#1b2731 !important; color:#ece6da !important;}
[role="option"], [role="option"] * {color:#ece6da !important;}
[role="option"]:hover, [role="option"][aria-selected="true"] {background:#2a3b47 !important;}
[data-testid="stMainMenuPopover"] li {background:transparent !important; color:#ece6da !important;}
[data-testid="stMainMenuPopover"] [role="option"]:hover {background:#2a3b47 !important;}
[data-testid="stMainMenuPopover"] [data-testid="stMainMenuDivider"] {border-color:#34444f !important; background:#34444f !important;}
[role="dialog"] {background:#1b2731 !important; color:#ece6da !important; color-scheme:dark;}
[role="dialog"] :is(h1,h2,h3,h4,h5,h6,p,label,span,div) {color:#ece6da;}
[role="dialog"] :is(small,[data-testid="stCaptionContainer"]) {color:#b9c2c8 !important;}
[role="dialog"] [data-baseweb="select"] > div {background:#22313c !important; border-color:#3a4a56 !important;}
[role="dialog"] :is(button[kind="secondary"],[data-testid="stBaseButton-secondary"]) {
    background:#22313c !important; color:#ece6da !important; border-color:#3a4a56 !important;}
[role="dialog"] button[aria-label="Close"] svg {fill:#ece6da; color:#ece6da;}
[role="dialog"] [data-baseweb="select"] svg {fill:#ece6da; color:#ece6da;}
[role="dialog"] input[type="checkbox"]:not(:checked) {border-color:#8e9aa3 !important;}
[data-baseweb="calendar"][role="application"] {
    color-scheme:dark;background:#1b2731 !important;color:#ece6da !important;}
[data-baseweb="popover"]:has([data-baseweb="calendar"]) {
    background:#1b2731 !important;}
[data-baseweb="calendar"][role="application"] :where(div,span) {
    background:transparent !important;color:inherit;}
[data-baseweb="calendar"][role="application"] :where([role="columnheader"],[aria-hidden="true"]) {
    color:#b9c2c8;}
[data-baseweb="calendar"][role="application"] svg {color:currentColor;fill:currentColor;}
[data-baseweb="calendar"][role="application"] :is(button,[role="gridcell"],[role="button"]) {
    color:#ece6da !important;background:transparent !important;}
[data-baseweb="calendar"][role="application"] :is(button,[role="button"]):hover {
    background:#2a3b47 !important;}
/* Paint day states directly so the light-theme pseudo-elements cannot cover them. */
[data-baseweb="calendar"][role="application"] [role="gridcell"]::before,
[data-baseweb="calendar"][role="application"] [role="gridcell"]::after {
    display:none !important;}
[data-baseweb="calendar"][role="application"] [role="row"],
[data-baseweb="calendar"][role="application"] [role="gridcell"]:empty {
    background:#1b2731 !important;box-shadow:none !important;}
[data-baseweb="calendar"][role="application"] [role="gridcell"][aria-label^="Choose"]:hover > div {
    background:#385366 !important;color:#fff7ed !important;}
[data-baseweb="calendar"][role="application"] [role="gridcell"][aria-label^="Selected"] > div {
    background:#a8441a !important;color:#fff7ed !important;border-radius:50%;}
[data-baseweb="calendar"][role="application"] :is([aria-label^="Not available"],[aria-disabled="true"],:disabled) {
    color:#81909b !important;}
[data-baseweb="calendar"][role="application"] :focus-visible {outline:2px solid #f2a46f;outline-offset:1px;}
.stApp [data-testid="stExpander"] details {background:#16222b; border-color:#34444f;}
.stApp [data-testid="stExpander"] summary {background:#16222b !important; color:#ece6da !important;}
.stApp [data-testid="stExpander"] summary:hover {background:#1d2b35 !important;}
.stApp [data-testid="stExpander"] summary * {color:#ece6da !important;}
.stApp [data-testid="stTooltipIcon"] svg, .stApp [data-testid="stTooltipHoverTarget"] svg {color:#b9c2c8; stroke:#b9c2c8;}
.stApp [data-testid="stExpander"] summary svg {fill:#ece6da; color:#ece6da;}
.stApp [data-baseweb="tab-list"] button p {color:#ece6da;}
.stApp [data-baseweb="tab-border"] {background:#34444f;}
.stApp [data-testid="stMain"] button[kind="secondary"], .stApp [data-testid="stMain"] [data-testid="stBaseButton-secondary"],
.stApp [data-testid="stMain"] [data-testid="stBaseButton-segmented_control"],
.stApp [data-testid="stMain"] [data-testid="stBaseButton-pills"], .stApp [data-testid="stPopover"] button,
.stApp [data-testid="stDownloadButton"] button {
    background:#1b2731 !important; color:#ece6da !important; border-color:#3a4a56 !important;}
[data-testid="stPopoverBody"] [data-testid="stDownloadButton"] button {
    background:#22313c !important; color:#ece6da !important; border-color:#52636f !important;}
[data-testid="stPopoverBody"] [data-testid="stDownloadButton"] button :is(p, span, svg) {
    color:inherit !important;}
[data-testid="stPopoverBody"] [data-testid="stDownloadButton"] button:is(:hover,:focus-visible) {
    background:#2a3b47 !important; border-color:#e08b4f !important;}
.stApp [data-testid="stMain"] [data-testid="stBaseButton-segmented_controlActive"],
.stApp [data-testid="stMain"] [data-testid="stBaseButton-pillsActive"] {
    background:color-mix(in srgb,#e08b4f 22%,#1b2731) !important; color:#ffd8bd !important; border-color:#e08b4f !important;}
.stApp [data-testid="stMain"] [data-testid="stBaseButton-segmented_controlActive"] p {color:#ffd8bd !important;}
.stApp :is([data-testid="stMain"],[data-testid="stSidebar"],[data-testid="stHeader"])
button:is([kind^="secondary"],[kind^="primary"],[data-testid^="stBaseButton"],[data-testid="stPopoverButton"]):not(:disabled):hover,
[data-testid="stPopoverBody"] button:not(:disabled):hover,
.stApp [data-testid="stNumberInput"] button:not(:disabled):hover {
    box-shadow:inset 0 0 0 1px #8794a4;}
.stApp :is(.st-key-team_swap_sides,.st-key-player_swap_sides) button,
.stApp :is(.st-key-team_swap_sides,.st-key-player_swap_sides) button:is(:hover,:active,:focus) {
    background:#1b2731 !important;color:#ece6da !important;border-color:#3a4a56 !important;}
.stApp [data-testid="stAlert"] [data-testid="stAlertContainer"] {
    background:var(--alert-bg,#1d2b35) !important;border-inline-start:3px solid var(--alert-accent,#8794a4);}
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
    --alert-bg:#193449;--alert-accent:#74b9f3;}
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
    --alert-bg:#3c2d1a;--alert-accent:#ffc477;}
.stApp [data-testid="stAlert"] * {color:#ece6da;}
.stApp [data-testid="stMain"] label[data-baseweb="radio"]:not(:has(input:checked)) > div:first-child {
    background-color:#1b2731 !important; border:2px solid #7d8a93 !important;}
.stApp [data-testid="stMain"] label[data-baseweb="radio"]:not(:has(input:checked)) > div:first-child > div {
    background-color:#1b2731 !important;}
.stApp [data-testid="stMain"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {
    background-color:#121b22 !important;}
.stApp [data-testid="stSlider"] [data-testid="stSliderTickBar"] > span {color:#b9c2c8 !important;}
.stApp [data-testid="stMain"] [data-testid="stCheckbox"] label span:first-child {border-color:#a7b1b8;}
.stApp .st-key-team_use_spread label:has(> input[type="checkbox"]:not(:checked):not(:disabled)) > div:first-child {
    background-color:#62798a !important;}
.stApp .st-key-team_use_spread label:has(> input[type="checkbox"]:not(:checked):not(:disabled)):hover > div:first-child {
    background-color:#728a9b !important;}
.stApp [data-testid="stMain"] [data-testid="stProgress"] p {color:#ece6da;}
.stApp hr {border-color:#34444f;}
.stApp a {color:#f2a46f;}
.forecast-win-bar {background:#26343e !important;}
.forecast-win-bar span+span, .ciq-table tr.is-selected td {border-color:#121b22;}
.scout-crown {background:#4a3a10 !important; color:#ffe7a3 !important;}
.stApp .impact-stint-key b {color:#202c36 !important;}
</style>
"""

DARK_CHART = dict(paper="#121b22", plot="#16222b", text="#ece6da", muted="#b9c2c8", grid="#2c3b46")


def show_chart(fig, **kwargs):
    """Render a Plotly figure; in dark mode recolor its canvas, text and grid for the dark page."""
    kwargs.setdefault("use_container_width", True)
    if dark():
        c = DARK_CHART
        fig.update_layout(paper_bgcolor=c["paper"], plot_bgcolor=c["plot"], font_color=c["text"],
                          legend_font_color=c["text"])
        fig.update_xaxes(automargin=True, gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                         tickfont_color=c["muted"], title_font_color=c["text"])
        fig.update_yaxes(automargin=True, gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                         tickfont_color=c["muted"], title_font_color=c["text"])
        if "polar" in fig.layout and fig.layout.polar is not None:
            fig.update_polars(bgcolor=c["plot"], angularaxis=dict(gridcolor=c["grid"], linecolor=c["grid"],
                              tickfont_color=c["text"]),
                              radialaxis=dict(gridcolor=c["grid"], linecolor=c["grid"], tickfont_color=c["muted"]))
        kwargs["theme"] = None
    st.plotly_chart(fig, **kwargs)


def html_table(frame, *, numeric=(), highlight=None, groups=None, gap_before=None, headers=None, higher=None,
               stacked=()):
    """Readable, theme-aware table. `highlight` marks rows (e.g. the selected player);
    `groups` is an optional list of (label, span) header groups; `gap_before` inserts a
    '…' row before that row position to show the list skips ahead."""
    numeric = set(numeric)
    head = ""
    if groups:
        head += "<tr>" + "".join(
            f'<th class="group" colspan="{span}">{escape(str(label))}</th>' for label, span in groups) + "</tr>"
    labels = headers or list(frame.columns)
    head += "<tr>" + "".join(
        f'<th class="{"num" if col in numeric else ""}">{escape(str(label))}</th>'
        for col, label in zip(frame.columns, labels)) + "</tr>"
    rows = []
    for position, (_, record) in enumerate(frame.iterrows()):
        if gap_before is not None and position == gap_before:
            rows.append(f'<tr class="is-gap"><td colspan="{len(frame.columns)}">⋯</td></tr>')
        selected = highlight is not None and bool(highlight[position])
        cells = []
        for col, value in record.items():
            if col in stacked and isinstance(value, tuple):
                primary, detail = value
                label = f'<strong>{escape(primary)}</strong><small class="ciq-cell-detail">{escape(detail)}</small>'
            else:
                label = escape("—" if pd.isna(value) else str(value))
            if higher is not None and col in higher and higher[col][position]:
                label = f'<strong class="player-stat-edge">{label}</strong>'
            cells.append(f'<td class="{"num" if col in numeric else ""}">{label}</td>')
        row_class = ' class="is-selected"' if selected else ""
        rows.append(f'<tr{row_class}>{"".join(cells)}</tr>')
    st.html(f'<div class="ciq-table-wrap"><table class="ciq-table"><thead>{head}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def page_intro(text, steps=()):
    """Plain-language one-liner plus numbered 'how to use' steps, shared by every tool."""
    step_html = "".join(f"<span><b>{i}</b>{escape(step)}</span>" for i, step in enumerate(steps, 1))
    st.html(f'<p class="ciq-intro">{escape(text)}</p>' + (f'<div class="ciq-steps">{step_html}</div>' if steps else ""))


def _oklab(hex_color, cvd=None):
    rgb = np.array([int(hex_color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    lin = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    if cvd == "protan":
        lin = np.array([[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]]) @ lin
    elif cvd == "deutan":
        lin = np.array([[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]]) @ lin
    elif cvd == "tritan":
        lin = np.array([[1.255528, -.076749, -.178779], [-.078411, .930809, .147602], [.004733, .691367, .3039]]) @ lin
    lin = np.clip(lin, 0, 1)
    lms = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
                    [.0883024619, .2817188376, .6299787005]]) @ lin
    lms = np.cbrt(lms)
    return np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099],
                     [.0259040371, .7827717662, -.8086757660]]) @ lms


def color_distance(first, second):
    """Smallest OKLab distance (x100) across normal, protan, deutan and tritan vision."""
    return min(100 * np.linalg.norm(_oklab(first, cvd) - _oklab(second, cvd))
               for cvd in (None, "protan", "deutan", "tritan"))


PAIR_FALLBACKS = ("#1f5bab", "#a8441a", "#4b5b66")


def chart_neutral(color):
    """Gray for the comparison series drawn beside a team color (bench line, 50th percentile). Team
    colors are mid-brightness, so the gray differs in lightness to stay distinct with color blindness."""
    if dark():
        return "#b8c1c7"
    return "#2f3a42" if color_distance(color, "#2f3a42") >= 12 else "#b8c1c7"


def pair_colors(teams, home_id, away_id):
    """Team colors for a two-team view, swapping the away color for a contrasting one when the
    two would be hard to tell apart (similar team colors or red-green color vision)."""
    home, away = team_color(teams, home_id), team_color(teams, away_id)
    if color_distance(home, away) >= 12:
        return home, away
    # Stay on real team colors: swap one team to its secondary (whichever separates them more),
    # then both, before falling back to generic contrast colors.
    home_alt = SECONDARY_COLORS.get(team_code(teams, home_id), home)
    away_alt = SECONDARY_COLORS.get(team_code(teams, away_id), away)
    for options in (((home, away_alt), (home_alt, away)), ((home_alt, away_alt),)):
        pair = max(options, key=lambda colors: color_distance(*colors))
        if color_distance(*pair) >= 12:
            return pair
    away = max(PAIR_FALLBACKS, key=lambda candidate: color_distance(home, candidate))
    return home, away


@st.cache_resource(show_spinner=False)
def model(name, version, modified):
    from src.models.common import load
    return load(name)


def bundle(name, version):
    path = APP.parent / "artifacts" / f"{name}.pkl"
    return model(name, version, path.stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def ranks(version, season, lens, min_games, ratings_modified, _league, view=None):
    """view=(player_id, team_id) when one player's full season is swapped for a team stint."""
    return scouting.rankings(_league, season, lens, min_games=min_games)


def custom_matchup(lookup, key, latest, *, compact=False, earliest=None, latest_supported=None):
    if compact:
        c1, swap_picker, c2, date_picker = st.columns([1.25, .24, 1.25, 1], gap="small")
    else:
        c1, c2 = st.columns(2)
        date_picker = st
    home = c1.selectbox("Home team", list(lookup), format_func=lookup.get, key=key+"_home")
    away = c2.selectbox("Away team", [tid for tid in lookup if tid != home], format_func=lookup.get, key=key+"_away")
    if compact:
        def swap_sides():
            home_key, away_key = key+"_home", key+"_away"
            st.session_state[home_key], st.session_state[away_key] = (
                st.session_state[away_key], st.session_state[home_key],
            )

        swap_picker.button(
            "Swap home and away", icon=":material/swap_horiz:", help="Swap home and away",
            on_click=swap_sides, key=key+"_swap_sides",
        )
    default = (latest + timedelta(days=1)).date()
    if earliest is not None:
        default = max(default, earliest)
    if latest_supported is not None:
        default = min(default, latest_supported)
    when = date_picker.date_input(
        "Game date", default, min_value=earliest, max_value=latest_supported, key=key+"_date",
    )
    if earliest is not None and latest_supported is None:
        date_picker.caption(f"Earliest forecast date: {earliest:%b} {earliest.day}, {earliest.year}.")
    return home, away, when


def schedule_fixtures(team_ids, version):
    games=table("games",version)
    fixtures=games[["game_id","date","home_team_id","away_team_id"]]
    if (APP/"schedule.csv.gz").exists():
        fixtures=pd.concat([fixtures,table("schedule",version)]).drop_duplicates("game_id")
    return fixtures[fixtures.date.gt(pd.Timestamp("2025-04-13")) &
                    fixtures.home_team_id.isin(team_ids) & fixtures.away_team_id.isin(team_ids)]


def choose(frame,key,label="Player"):
    order = next((c for c in ("probability","pra_pg","minutes_on","recent_minutes","minutes") if c in frame), None)
    if order:
        frame = frame.sort_values([order,"player_name"],ascending=[False,True])
    names=frame.drop_duplicates("player_id").set_index("player_id").player_name.to_dict()
    if not names: return None
    return st.selectbox(label,list(names),index=kept_index(key,list(names)),format_func=names.get,key=key)


def sources_and_limitations(page):
    notes = {
        "scouting-lab": (
            "**Coverage** — The date near the filters gives the latest recorded player game for the selected season. Some games are missing, including in 2024–25.",
            "**Rankings** — Percentiles depend on who qualifies. Box scores capture only part of a defender’s contribution, and defensive and net ratings also reflect teammates and opponents.",
        ),
        "on-off-impact": (
            "**Coverage** — Games with missing duration or player minutes can reduce the on/off sample.",
            "**Interpreting impact** — Teammates, opponents, and rotations influence scoring margins. The splits describe how the team performed during the recorded minutes.",
        ),
        "team-forecasts": (
            "**Forecasts** — Estimates use earlier games from the available snapshot. Injuries and lineup changes can affect the actual outcome.",
            f"**Market lines** — Current lines are shown when a cached snapshot is available. The timing of historical lines is unknown. [The Odds API](https://the-odds-api.com/) · [Historical betting data]({SOURCE_ODDS})",
        ),
        "player-matchups": (
            "**Availability** — Recorded player appearances cannot confirm future lineups or injuries.",
            "**Past meetings** — Box scores show how both players performed in the same game. Minutes, roles, and shooting variance can matter a lot in a small sample, and the data doesn’t identify who guarded whom.",
        ),
        "breakout-watch": (
            "**Preseason estimates** — Forecasts use the prior completed season. The tracker uses available season box scores, and early results can shift as more games are recorded.",
            "**Historical evaluation** — The backtest shows performance for one held-out season. Individual breakout chances describe model estimates.",
        ),
    }
    source = f"**Box scores** — This tool uses the NBA records in CourtIQ’s data snapshot. [Historical NBA box scores]({SOURCE_NBA})"
    with st.expander("Sources & limitations"):
        st.markdown("\n".join(f"- {item}" for item in (source, *notes[page])))


@st.cache_data
def scouting_game_dates(version):
    path = APP / "player_games.csv.gz"
    if not path.exists():
        return {}
    games = pd.read_csv(path, usecols=["season", "date", "played"], parse_dates=["date"])
    return games.loc[games.played].groupby("season").date.max().to_dict()


@st.cache_data
def scouting_team_game_counts(version):
    path = APP / "team_games.csv.gz"
    if not path.exists():
        return {}
    games = pd.read_csv(path, usecols=["season", "team_id", "game_id"])
    counts = games.groupby(["season", "team_id"]).game_id.nunique()
    return {season: rows.droplevel("season").to_dict() for season, rows in counts.groupby(level="season")}


def scouting_freshness(season, manifest):
    latest = scouting_game_dates(manifest["version"]).get(season)
    if pd.isna(latest):
        history = historical_game_log("player_games")
        if history is not None:
            latest = history.loc[history.season.eq(season) & history.played, "date"].max()
    built = pd.to_datetime(manifest.get("built_at"), utc=True, errors="coerce")
    labels = []
    if pd.notna(latest):
        labels.append(f"Games included through {latest:%b} {latest.day}, {latest.year}")
    if pd.notna(built):
        built = built.tz_convert("America/Chicago")
        labels.append(f"Box-score snapshot prepared {built:%b} {built.day}, {built.year}")
    if labels:
        st.caption(" · ".join(labels))


SCOUT_BADGES = {
    "Elite Scorer": "🔥",
    "Sharpshooter": "🎯",
    "Playmaker": "🤝",
    "Rebounding Specialist": "🏀",
    "All-Around Contributor": "⭐",
}

SCOUT_STYLE = """
<style>
.stMainBlockContainer {padding-top:3.75rem;}
.scout-header {margin:.9rem 0; text-align:center;}
.scout-badges {display:flex; align-items:center; justify-content:center; flex-wrap:wrap; gap:.45rem;}
.scout-identity h3 {margin:0; padding:0; font-size:clamp(1.55rem,4vw,2.25rem); font-weight:750;}
.scout-identity p {margin:.25rem 0 0;}
.scout-team-position {font-size:.95rem;}
.scout-team-name {white-space:nowrap;}
.scout-team-dot {display:inline-block; width:.6em; height:.6em; border-radius:50%;
    margin-inline-end:.38em; background:var(--team-accent);
    border:1px solid color-mix(in srgb,var(--team-accent),currentColor 25%);
    vertical-align:.04em;}
.scout-badges:not(:empty) {margin-top:.5rem;}
.scout-chip {border:1px solid var(--accent); border-radius:999px; padding:.22rem .6rem;
    background:color-mix(in srgb,var(--accent) 12%,transparent); font-size:.82rem;}
.scout-grid {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.65rem;}
.scout-cards {grid-template-columns:repeat(4,minmax(0,1fr)); margin-bottom:1rem;}
.scout-tile {border:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
    border-inline-start:4px solid var(--accent); border-radius:.65rem; padding:.65rem .8rem;
    background:color-mix(in srgb,var(--accent) 8%,transparent);}
.scout-tile strong {display:block; font-size:1.35rem;}
.scout-metric-heading {display:flex; flex-wrap:wrap; justify-content:space-between; gap:.3rem;}
.scout-detail {font-size:.82rem; margin:.25rem 0 0;}
.scout-crown {display:inline-block; background:#fff1c7; color:#664900;
    border-radius:999px; padding:0 .25rem;}
.st-key-scout_lens [data-testid="stButtonGroup"] button {flex:1;}
.scout-track {height:.45rem; border-radius:999px; overflow:hidden;
    background:color-mix(in srgb,var(--accent) 18%,transparent); margin-top:.4rem;}
.scout-track span {display:block; height:100%; background:var(--accent); border-radius:inherit;}
.scout-legend {display:flex; flex-wrap:wrap; gap:.4rem; margin:.25rem 0 .75rem;}
@media(max-width:640px) {
    .scout-grid {grid-template-columns:1fr;}
    .scout-cards {grid-template-columns:repeat(2,minmax(0,1fr));}
    .st-key-scout_lens [data-testid="stButtonGroup"] > div {gap:.35rem;}
    .st-key-scout_lens [data-testid="stButtonGroup"] button {flex:1 1 calc(50% - .35rem); margin:0;
        border-radius:.5rem !important; min-height:2.6rem;}
    .st-key-scout_lens [data-testid="stButtonGroup"] button p {white-space:normal; overflow:visible;
        text-overflow:clip; line-height:1.2;}
}
</style>
"""


def scouting_metric_cards(breakdown, player_row, min_games=20, show_crowns=True):
    cards = []
    for _, metric in breakdown.iterrows():
        title, definition, _ = scouting.METRIC_DETAILS[metric.metric]
        raw_value = scouting.display_value(metric.metric, metric.value)
        percentile = metric.percentile
        color = scouting.percentile_color(percentile)
        crown = ""
        if metric.qualified:
            placement = f"{scouting.percentile_label(percentile)} percentile"
            rank = metric["rank"]
            detail = f"Rank {scouting.rank_label(rank, metric.get('tied', False))} of {metric.population:,}"
            if show_crowns and rank == 1:
                crown = ' <span class="scout-crown" title="Ranked first in the league" aria-label="Ranked first in the league">👑</span>'
            track = (
                f'<div class="scout-track" aria-hidden="true">'
                f'<span style="width:{percentile:g}%"></span></div>'
            )
        else:
            placement = "Unranked"
            detail = scouting.ranking_status(metric.metric, player_row, min_games)
            track = ""
        if metric.metric in ("drtg", "netrtg"):
            coverage = player_row.get("ratings_coverage", np.nan)
            if pd.notna(coverage):
                detail += f" · {coverage:.1%} of minutes covered"
        cards.append(f"""
            <div class="scout-tile" style="--accent:{color}">
                <div class="scout-metric-heading"><b>{title}{crown}</b><b>{placement}</b></div>
                <div class="scout-detail">{raw_value} · {detail}</div>
                {track}
                <div class="scout-detail">{definition}</div>
            </div>
        """)
    st.html('<div class="scout-grid">' + "".join(cards) + "</div>")


def scouting_advanced_stats(row):
    cards = []
    for metric, (label, precision, definition) in scouting.ADVANCED.items():
        value = row.get(metric, np.nan)
        if pd.notna(value) and np.isfinite(value):
            cards.append(f"""
                <div class="scout-tile" style="--accent:#b54b1c">
                    <b>{label}</b><strong>{value:{precision}}</strong>
                    <div class="scout-detail">{definition}</div>
                </div>
            """)
    if cards:
        st.subheader("Advanced season stats")
        st.html('<div class="scout-grid">' + "".join(cards) + "</div>")


def scouting_sources():
    with st.expander("How to read the rankings"):
        comparison, production, shooting, defense, playmaking, advanced, badges = st.tabs(
            ["Rankings", "Game stats", "Shooting", "Defense & rebounding", "Playmaking", "Advanced stats", "Badges"]
        )
        with comparison:
            st.markdown(
                f"""
- **Season, teams, and position** — The page combines regular-season appearances across the teams listed under the player's name. The position on that line shows where the player started most often that season. An additional position appears if it accounts for at least two starts and 25% of recorded starts. The team filter helps find players.
- **Who qualifies** — Players normally need 20 games and 15 minutes per game. The latest season, if still in progress, uses a 5-game minimum until the snapshot includes at least 20 games for every team. Early rankings can swing sharply and badges and crowns start once standard qualification resumes. Three-point percentage requires 50 three-point attempts, and free-throw percentage requires 50 free-throw attempts in every season.
- **Rank** — Rank 1 is the highest value for most stats. Defensive Rating and Foul Avoidance rank lower raw values first. “Rank 12 of 230” means 230 players qualified for that stat. Tied players share the higher position, shown as “T-12”. 👑 marks rank 1 when standard rankings apply.
- **Percentile** — Places a player's value on a 0–100 scale within that stat's eligible group. A 90th percentile is near the top tenth. The page rounds percentile labels to whole numbers.
- **Unranked** — The player missed a qualification cutoff or the stat was unavailable. Look under the stat for the reason.
                """
            )
        with production:
            st.markdown(
                """
- **GP · Games played** — Counts regular-season appearances with more than zero recorded minutes.
- **MPG · Minutes per game** — Total minutes divided by games played. Helps explain how much time a player had to produce.
- **PPG · Points per game** — Total points divided by games played. Measures scoring volume.
- **APG · Assists per game** — Credited assists divided by games played. An assist credits a pass that directly leads to a made basket.
- **Rebounds per game** — Offensive plus defensive rebounds divided by games played.
- **Steals per game** — Credited steals divided by games played. A steal credits a defender for taking possession from the opponent.
- **Blocks per game** — Credited blocked shots divided by games played. Steals and blocks capture specific defensive plays.
                """
            )
        with shooting:
            st.markdown(
                """
- **Field-goal %** — Made field goals divided by field-goal attempts. Includes twos and threes.
- **Two-point %** — Made twos divided by attempted twos.
- **Three-point %** — Made threes divided by attempted threes.
- **Free-throw %** — Made free throws divided by attempted free throws.
- **True shooting (TS%)** — Points divided by twice the sum of field-goal attempts and 44% of free-throw attempts. The free-throw adjustment estimates how many scoring attempts those trips used.
- **Effective FG% (eFG%)** — Adds half a make for every made three, then divides by field-goal attempts. The extra weight reflects that threes are worth more than twos.
- **3PA per game** — Three-point attempts divided by games played. A higher rank means more attempts per game.
- **Free-throw rate** — Free-throw attempts per 100 field-goal attempts. Shows how often a player gets to the line relative to their shot volume.
                """
            )
        with defense:
            st.markdown("**Per 36 minutes** divides each season count by minutes played and multiplies by 36.")
            st.markdown("\n".join(f"- **{label}** — {definition}"
                                  for label, definition, _ in scouting.DEFENSE.values()))
            st.markdown(
                "**Ratings coverage.** Defensive and Net Rating use on-court points and possessions "
                "reconstructed from the Kaggle game box scores. We sum the counts across games that "
                "have a unique result. A player needs at least 95% of their season minutes covered. "
                "The rating cards show the actual share covered."
            )
            st.markdown(
                "**Team DREB share.** Divide the player's total defensive rebounds by their teams' "
                "total defensive rebounds in games they played. We use the player's team in each game "
                "and require complete rebound records. A 15% share means the player grabbed 15 of every "
                "100 team defensive rebounds in those games. Playing time affects this share because "
                "the team total covers the whole game."
            )
            st.markdown(
                "**Limits.** Ratings reflect teammates and lineups. Steals and blocks capture specific "
                "plays, and the lens describes a statistical profile."
            )
        with playmaking:
            st.markdown(
                """
- **Assists per game** — Total assists divided by games played. Shows how many baskets a player sets up per appearance.
- **Assists per 36 minutes** — Total assists divided by minutes played, multiplied by 36. Compares assist production on the same playing-time scale.
- **Assists per turnover** — Total assists divided by total turnovers. The ratio is unavailable when the player has zero turnovers.
- **Points per game** — Total points divided by games played. Shows scoring volume alongside assist production.
                """
            )
        with advanced:
            st.markdown(
                """
- **True shooting and effective FG%** — The same season-total efficiency measures described in the **Shooting** tab.
- **Assist-to-turnover ratio** — Season assists divided by season turnovers. A ratio of 3.00 means three assists per turnover. It is unavailable when there are zero recorded turnovers.
- **Points per 36 minutes** — Season points divided by minutes played, multiplied by 36.
- **Rebounds per 36 minutes** — Season rebounds divided by minutes played, multiplied by 36.
- **Assists per 36 minutes** — Season assists divided by minutes played, multiplied by 36.
- **How to read per-36 stats** — They put players on the same playing-time scale. Rates from a small number of minutes can swing more, and a player's rate may change with a different role.
                """
            )
        with badges:
            badge_rules = {
                "Elite Scorer": "90th percentile or higher in points per game.",
                "Sharpshooter": "85th percentile or higher in three-point percentage. The player must qualify for the three-point ranking.",
                "Playmaker": "85th percentile or higher in assists per game.",
                "Rebounding Specialist": "90th percentile or higher in rebounds per game.",
                "All-Around Contributor": "75th percentile or higher in at least four All-Around stats.",
            }
            st.markdown("**All-Around badges**")
            st.write("The player header shows up to three All-Around badges.")
            for badge, rule in badge_rules.items():
                st.markdown(f"- {SCOUT_BADGES[badge]} **{badge}** — {rule}")
            st.markdown("**Defense & Rebounding badges**")
            for badge, (icon, requirements) in scouting.DEFENSIVE_BADGES.items():
                rule = " and ".join(
                    f"{cutoff}th percentile or higher in {scouting.DEFENSE[metric][0]}"
                    for metric, cutoff in requirements.items()
                )
                st.markdown(f"- {icon} **{badge}** — {rule}.")
            st.caption("Defensive Playmaker takes the place of Shot Blocker and Ball Hawk when earned.")


def scouting_defense_cohort(league, ratings_modified):
    if ratings_modified is None:
        return league
    ratings = table("scouting_ratings", ratings_modified)
    comparison = league.merge(
        ratings, on=["player_id", "season_start", "games", "minutes"], how="left",
        validate="one_to_one", suffixes=("", "_reconstructed"),
    )
    for metric in ("drtg", "netrtg"):
        if metric in league:
            comparison[metric] = comparison.pop(f"{metric}_reconstructed")
    return comparison


def keep_scouting_lens_selected():
    lens = st.session_state.get("scout_lens")
    if lens is None:
        st.session_state["scout_lens"] = st.session_state.get("last_scout_lens", "All-Around")
    else:
        st.session_state["last_scout_lens"] = lens
def kept_index(key, options, default=0):
    """Index of the widget's previous choice when it is still an option, so a filter change keeps it."""
    current = st.session_state.get(key)
    return options.index(current) if current in options else default


def scouting_player_order(pool):
    """Players ranked by PRA per game in their latest season; regular-rotation players first."""
    latest = pool.sort_values("season_start").drop_duplicates("player_id", keep="last")
    rotation = latest.games.ge(5) & latest.mpg.ge(15)
    latest = latest.assign(rotation=rotation).sort_values(
        ["rotation", "pra_pg", "minutes", "player_name"], ascending=[False, False, False, True])
    return latest.set_index("player_id").player_name.to_dict()


@st.cache_data(show_spinner=False)
def scouting_stint_starts(version):
    """First game date of every player-season-team stint, to list traded players' teams in order."""
    frames = []
    path = APP / "player_games.csv.gz"
    if path.exists():
        frames.append(pd.read_csv(path, usecols=["player_id", "team_id", "season", "date"], parse_dates=["date"]))
    history = historical_game_log("player_games")
    if history is not None:
        frames.append(history[["player_id", "team_id", "season", "date"]])
    if not frames:
        return {}
    return pd.concat(frames).groupby(["player_id", "season", "team_id"]).date.min().to_dict()


def scouting_view(pid, season, player_stints, team_names, version):
    """For a player with several teams in the season: full season (0) or one team stint (team_id)."""
    if len(player_stints) < 2:
        return 0
    starts = scouting_stint_starts(version)
    ordered = sorted(player_stints.itertuples(),
                     key=lambda stint: (starts.get((pid, season, stint.team_id), pd.Timestamp.max), -stint.minutes))
    labels = {0: "Full season"}
    for stint in ordered:
        labels[stint.team_id] = f"{team_names.get(stint.team_id, f'Team {stint.team_id}')} ({stint.games:.0f} GP)"
    return st.radio(
        "View", list(labels), format_func=labels.get, horizontal=True, key=f"scout_view_{pid}_{season}",
        help="This player played for more than one team this season. View the whole season or one team stint.",
    )


def scouting_page(seasons, teams, manifest):
    st.html(SCOUT_STYLE)
    st.header("Scouting Lab")
    page_intro("Explore a player’s strengths and weaknesses relative to eligible NBA players.",
               ["Search for a player, then pick a season", "Choose a scouting lens",
                "Read the radar chart to compare the player with eligible peers"])
    recent = seasons[seasons.season_start.ge(2015)]
    if recent.empty:
        st.info("No player seasons are available.")
        return
    all_seasons = sorted(recent.season.unique(), reverse=True)
    completed_start = manifest.get("latest_completed_start")
    team_lookup = teams.set_index("team_id")
    team_names = team_lookup.team_name.to_dict()
    all_stints = recent[recent.team_id.ne(0)]

    team_col, player_col, season_col = st.columns([1.25, 1.75, 1])
    all_team_ids = sorted(all_stints.team_id.unique(), key=lambda tid: team_names.get(tid, str(tid)))
    team_id = team_col.selectbox(
        "Find by team", [0, *all_team_ids],
        format_func=lambda tid: "All teams" if tid == 0 else team_names.get(tid, f"Team {tid}"),
        key="scout_team",
        help="Find players who appeared for this team in any season since 2015–16.",
    )
    pool = scouting.canonical(recent)
    if team_id:
        pool = pool[pool.player_id.isin(all_stints.loc[all_stints.team_id.eq(team_id), "player_id"])]
    players = scouting_player_order(pool)
    if not players:
        st.info("No players match this selection.")
        return
    with player_col:
        pid = st.selectbox("Search player", list(players), index=kept_index("scout_player", list(players)),
                           format_func=players.get, key="scout_player",
                           help="Sorted by points + rebounds + assists per game in each player's latest season.")
    available = sorted(pool.loc[pool.player_id.eq(pid), "season"].unique(), reverse=True)
    completed = [s for s in available if completed_start is None or int(s[:4]) <= completed_start]
    default_season = available.index(completed[0]) if completed else 0
    season = season_col.selectbox("Season", available, key="scout_season",
                                  index=kept_index("scout_season", available, default_season))
    season_rows = seasons[seasons.season.eq(season)]
    league = scouting.canonical(season_rows)
    provisional = False
    if season == all_seasons[0] and completed_start is not None and int(season[:4]) > completed_start:
        counts = scouting_team_game_counts(manifest["version"]).get(season, {})
        provisional = any(counts.get(tid, 0) < 20 for tid in teams.team_id)
    min_games = 5 if provisional else 20
    stints = season_rows[season_rows.team_id.ne(0)]
    team_ids = sorted(stints.team_id.unique(), key=lambda tid: team_names.get(tid, str(tid)))
    player_stints = stints[stints.player_id.eq(pid)]
    version = manifest["version"]
    view = scouting_view(pid, season, player_stints, team_names, version)
    scouting_freshness(season, manifest)
    st.caption("The team filter finds players who appeared for that team since 2015–16. Seasons list only the "
               "years the player appeared. Players traded during a season can be viewed for the full season or "
               "one team stint, and ranks compare across the league in the selected season.")

    full_league = league
    view_key = (int(pid), int(view)) if view else None
    if view:
        stint_row = player_stints[player_stints.team_id.eq(view)]
        league = pd.concat([league[league.player_id.ne(pid)], stint_row], ignore_index=True)
    row = league[league.player_id.eq(pid)].iloc[0]
    ratings_path = APP / "scouting_ratings.csv.gz"
    ratings_modified = ratings_path.stat().st_mtime_ns if ratings_path.exists() else None
    all_around = ranks(version, season, "All-Around", min_games, None, league, view_key).query("player_id == @pid")
    defense_league = scouting_defense_cohort(league, ratings_modified)
    defense_row = defense_league[defense_league.player_id.eq(pid)].iloc[0]
    defense = ranks(version, season, scouting.DEFENSE_LENS, min_games, ratings_modified, defense_league,
                    view_key).query("player_id == @pid")
    if provisional:
        badges, defensive_badges = [], []
        all_around_summary = scouting.scouting_summary(all_around, row.player_name)
    else:
        badges, all_around_summary = scouting.report(all_around, row.player_name)
        defensive_badges = scouting.defensive_badges(defense)
    player_team_ids = {view} if view else set(player_stints.team_id)
    season_teams = []
    for tid in team_ids:
        if tid not in player_team_ids:
            continue
        name = escape(str(team_names.get(tid, f"Team {tid}")))
        accent = team_color(teams, tid)
        season_teams.append(
            f'<span class="scout-team-name"><span class="scout-team-dot" aria-hidden="true" '
            f'style="--team-accent:{accent}"></span>{name}</span>'
        )
    chips = []
    # Position is a player trait, so it always comes from the full season (stints lack start counts).
    position_row = defense_row
    if view:
        full_defense = scouting_defense_cohort(full_league, ratings_modified)
        position_row = full_defense[full_defense.player_id.eq(pid)].iloc[0]
    position, position_detail = scouting.starting_position(position_row)
    identity = " · ".join(part for part in (" / ".join(season_teams), escape(position)) if part)
    identity_line = f'<p class="scout-team-position">{identity}</p>' if identity else ""
    for badge in badges:
        icon = SCOUT_BADGES[badge]
        chips.append(f'<span class="scout-chip" style="--accent:#526e7e">{icon} {badge}</span>')
    for badge in defensive_badges:
        icon, _ = scouting.DEFENSIVE_BADGES[badge]
        chips.append(f'<span class="scout-chip" style="--accent:#8b542f">{icon} {badge}</span>')
    st.html(
        f'<div class="scout-header"><div class="scout-identity">'
        f'<h3>{escape(row.player_name)}</h3>{identity_line}</div>'
        f'<div class="scout-badges">{"".join(chips)}</div></div>'
    )
    metrics = [
        ("GP", "Games played", row.games, ".0f"),
        ("MPG", "Minutes per game", row.mpg, ".1f"),
        ("PPG", "Points per game", row.points_pg, ".1f"),
        ("APG", "Assists per game", row.assists_pg, ".1f"),
    ]
    cards = []
    for label, definition, value, precision in metrics:
        number = format(value, precision) if pd.notna(value) else "—"
        cards.append(
            '<div class="scout-tile" style="--accent:#b54b1c">'
            f'<b>{label}</b><strong>{number}</strong><span>{definition}</span></div>'
        )
    st.html('<div class="scout-grid scout-cards">' + "".join(cards) + "</div>")
    st.subheader(f"{row.player_name} · League comparison")
    st.write(
        "Each percentile compares this player with eligible players in the same season. Most "
        "stats rank higher values first. Defensive Rating and Foul Avoidance rank lower raw values "
        "first, and volume stats show how often something happens."
    )
    if view:
        team = team_names.get(view, f"Team {view}")
        st.info(
            f"**{team} stint only.** These stats and percentiles use only {row.player_name}'s games with the "
            f"{team}. Everyone else is compared on full seasons. Defensive and net ratings are only available "
            "for the full season."
        )
        if row.games < min_games:
            st.warning(
                f"This stint has {row.games:.0f} games, fewer than the {min_games} needed to rank, so its "
                "percentiles are unranked. Switch to **Full season** to rank the whole year."
            )
    if provisional:
        st.warning(
            "**Early-season rankings.** The minimum to qualify drops from 20 games played to 5, "
            "with at least 15 minutes per game played. With so few games, percentiles can be "
            "misleading and change sharply after a single game."
        )
    if "scout_lens" not in st.session_state:
        st.session_state["scout_lens"] = st.session_state.get("last_scout_lens", "All-Around")
    lens = st.segmented_control(
        "Scouting lens", list(scouting.LENSES),
        selection_mode="single", key="scout_lens", width="stretch", on_change=keep_scouting_lens_selected,
    )
    breakdown = all_around
    report_title = "All-around scouting report"
    summary = all_around_summary
    if lens == scouting.DEFENSE_LENS:
        breakdown = defense
        row = defense_row
        report_title = "Defensive scouting report"
        summary = scouting.defense_report(breakdown, row.player_name)
    elif lens != "All-Around":
        breakdown = ranks(version, season, lens, min_games, None, league, view_key).query("player_id == @pid")
        report_title = f"{lens} scouting report"
        summary = scouting.scouting_summary(breakdown, row.player_name)
    primary_stint = player_stints[player_stints.team_id.eq(view)] if view else player_stints.nlargest(1, "minutes")
    color = team_color(teams, primary_stint.team_id.iloc[0]) if not primary_stint.empty else "#b54b1c"
    show_chart(
        scouting.radar(breakdown, color=color, show_crowns=not provisional, player_name=row.player_name,
                       neutral=chart_neutral(color)),
        use_container_width=True, theme=None,
    )
    st.markdown(f"**{report_title}**")
    st.write(summary)
    if lens == scouting.DEFENSE_LENS:
        st.caption("Steals and blocks capture specific plays. On-court ratings also reflect teammates and lineups.")
    st.markdown("**Stat by stat**")
    legend = [(85, "85 and above"), (50, "50 to below 85"), (30, "30 to below 50"),
              (0, "Below 30"), (np.nan, "Unranked")]
    legend_labels = [
        f'<span class="scout-chip" style="--accent:{scouting.percentile_color(value)}">{label}</span>'
        for value, label in legend
    ]
    st.html('<div class="scout-legend">' + "".join(legend_labels) + "</div>")
    scouting_metric_cards(breakdown, row, min_games=min_games, show_crowns=not provisional)
    scouting_advanced_stats(row)
    if position_detail:
        with st.expander("Position details"):
            st.write(position_detail)
    scouting_sources()


IMPACT_STYLE = """
<style>
.stMainBlockContainer {padding-top:3.75rem;}
.impact-identity {text-align:center; margin:1rem 0;}
.impact-identity h3 {margin:0; padding:0; font-size:clamp(1.55rem,4vw,2.25rem);}
.impact-identity p {margin:.25rem 0 0;}
.impact-team-dot {display:inline-block; width:.62em; height:.62em; border-radius:50%;
    background:var(--accent); margin-inline-end:.4em; vertical-align:.04em;}
.impact-grid {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.65rem;}
.impact-tile {border:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
    border-inline-start:4px solid var(--accent); border-radius:.65rem; padding:.75rem .9rem;
    background:color-mix(in srgb,var(--accent) 8%,transparent);}
.impact-tile strong {display:block; font-size:1.5rem;}
.impact-tile p {margin:.25rem 0 0; font-size:.86rem;}
.impact-stint-key {display:flex; flex-wrap:wrap; gap:.45rem 1rem; font-size:.9rem;}
.impact-stint-key span {display:inline-flex; align-items:center; gap:.35rem;}
.impact-stint-key b {display:inline-flex; align-items:center; justify-content:center;
    box-sizing:border-box; flex:0 0 1.35rem; width:1.35rem; height:1.35rem;
    padding:0; line-height:1; border:2px solid var(--accent); border-radius:50%;
    background:#fffdf8; color:#202c36;}
.impact-stint-key small {font-size:.85em;}
@media(max-width:640px) {
    .impact-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
    .impact-grid .impact-tile:last-child {grid-column:1/-1;}
}
</style>
"""


def impact_cards(cards):
    tiles = []
    for label, value, unit, context, color in cards:
        tiles.append(
            f'<div class="impact-tile" style="--accent:{color}">'
            f'<b>{label}</b><strong>{value}</strong><span>{unit}</span><p>{context}</p></div>'
        )
    st.html(f'<div class="impact-grid">{"".join(tiles)}</div>')


@st.cache_data(show_spinner=False)
def impact_player_games(version):
    columns = ["game_id", "player_id", "team_id", "season", "date", "played", "minutes", "plus_minus"]
    return pd.read_csv(APP / "player_games.csv.gz", usecols=columns, parse_dates=["date"])


@st.cache_data(show_spinner=False)
def impact_history(path, modified):
    return pd.read_csv(path, parse_dates=["date"])


def historical_game_log(name):
    path = APP / f"impact_history_{name}.csv.gz"
    if path.exists():
        return impact_history(path, path.stat().st_mtime_ns)
    return None


def impact_trend(season, pid, tid, team_games, version, color):
    st.subheader("On/Off over time")
    st.write(
        "See how the team's on-court and bench margins changed as the season progressed. "
        "Each point uses the last 10 appearances with usable box scores, starting after five."
    )
    if team_games.season.eq(season).any():
        player_games = impact_player_games(version)
    else:
        player_games = historical_game_log("player_games")
        team_games = historical_game_log("team_games")
        if (player_games is None or team_games is None
                or not player_games.season.eq(season).any() or not team_games.season.eq(season).any()):
            st.info("Game-by-game trend unavailable. This snapshot has season summaries only for this season.")
            return
    stint = player_games.loc[
        player_games.season.eq(season) & player_games.player_id.eq(pid) & player_games.team_id.eq(tid)
    ]
    trend = impact.rolling_margins(stint, team_games)
    if trend.empty:
        st.info("This team stint needs at least five appearances with usable box scores to show a trend.")
        return
    show_chart(impact.trend_chart(trend, color, chart_neutral(color)), use_container_width=True)
    st.caption("Each line uses the total point margin and minutes in that stretch. Games with more minutes carry more weight.")


def impact_league_comparison(season_rows, teams, pid, tid, min_games=20):
    from html import escape

    st.subheader("Compare with other players")
    minimum = st.slider("Minimum on-court minutes", 0, 2500, 500, 100, key="impact_peer_minutes")
    st.caption(
        f"To appear in the scatterplot and table, a player needs {min_games} games played for that team, "
        f"at least {minimum:,} on-court minutes, and scoring margins for both on-court and bench minutes."
    )
    if min_games == 5:
        st.warning(
            "**Early-season comparisons.** The game minimum drops from 20 to 5 until the snapshot "
            "includes 20 games for every team. A few games can swing on/off margins and ranks sharply."
        )
    peers = impact.scout_peers(season_rows, minimum, pid, tid, min_games=min_games)
    if peers.empty:
        enough_games = season_rows.games.ge(min_games)
        enough_minutes = season_rows.minutes_on.ge(minimum)
        if not enough_games.any():
            reason = f"No player has played {min_games} games for one team in this snapshot."
        elif not (enough_games & enough_minutes).any():
            reason = "No stint that meets the game minimum reaches this minutes cutoff. Try lowering the slider."
        else:
            reason = "The stints that meet the game and minutes minimums lack a usable on-court or bench margin."
        st.info(f"No scatterplot or table to show. {reason}")
        return
    team_lookup = teams.set_index("team_id")
    peers["team_name"] = peers.team_id.map(team_lookup.team_name).fillna("Team unavailable")
    peers["team_accent"] = peers.team_id.map(team_lookup.team_code).map(COLORS).fillna("#db7335")
    peers["stint_label"] = peers.player_name + " · " + peers.team_name
    player_stints = peers.loc[peers.player_id.eq(pid)].sort_values(["team_name", "team_id"])
    numbers = dict(zip(player_stints.team_id, range(1, len(player_stints) + 1)))
    peers["stint_number"] = peers.team_id.map(numbers).where(peers.player_id.eq(pid)).astype("Int64")
    selected = peers.loc[peers.selected]
    if selected.empty:
        st.caption("The selected team stint is outside this comparison group.")
    else:
        stint = selected.iloc[0]
        st.write(f"**Selected team stint: {'T-' if stint.tied else '#'}{stint['rank']} of {len(peers):,}**")
    st.write(
        "**Read the scatterplot:** Each dot is one player's team stint. Farther right means a higher "
        "bench margin. Farther up means a higher on-court margin. "
        "Above the dotted line, the on-court margin was higher. Below it, the bench margin was higher."
    )
    if numbers:
        entries = []
        for stint in player_stints.itertuples():
            context = "<small>· Shown above</small>" if stint.team_id == tid else ""
            entries.append(
                f'<span><b style="--accent:{stint.team_accent}">{numbers[stint.team_id]}</b>'
                f'{escape(stint.team_name)}{context}</span>'
            )
        st.html(f'<div class="impact-stint-key" aria-label="Numbered team stints">{"".join(entries)}</div>')
    show_chart(impact.scatter(peers, pid, tid), use_container_width=True)
    st.markdown("**Top 8 on/off differences, plus the selected player**")
    st.caption("Ranked by **On/off per 48**: the team's point margin with the player on the court minus "
               "its margin with the player on the bench. The highlighted row is the player you picked.")
    top = peers.head(8)
    leaders = pd.concat([top, selected]).drop_duplicates(["player_id", "team_id"]).reset_index(drop=True)
    display = pd.DataFrame({
        "Rank": [f"T-{rank}" if tied else f"#{rank}" for rank, tied in zip(leaders["rank"], leaders.tied)],
        "Player · team": leaders.stint_label.where(~leaders.selected, "★ " + leaders.stint_label),
        "On/off per 48 ▼": leaders.on_off_diff.map(impact.signed_margin),
        "On court per 48": leaders.on_per48.map(impact.signed_margin),
        "On bench per 48": leaders.off_per48.map(impact.signed_margin),
        "Minutes on / bench": [f"{on:,.0f} / {off:,.0f}" for on, off in zip(leaders.minutes_on, leaders.minutes_off)],
    })
    outside_top = not selected.empty and not top.selected.any()
    html_table(display, numeric={"On/off per 48 ▼", "On court per 48", "On bench per 48", "Minutes on / bench"},
               highlight=leaders.selected.tolist(), gap_before=len(top) if outside_top else None)


def impact_player_order(stints, version):
    """On/Off players in the Scouting Lab order (PRA per game in each player's latest season).
    Players without a box-score season fall to the end, ordered by on-court minutes."""
    seasons = table("player_season", version)
    pool = scouting.canonical(seasons[seasons.season_start.ge(2015) & seasons.player_id.isin(stints.player_id)])
    players = scouting_player_order(pool)
    rest = stints[~stints.player_id.isin(players)].sort_values(
        ["season_start", "minutes_on", "player_name"], ascending=[False, False, True])
    players.update(rest.drop_duplicates("player_id").set_index("player_id").player_name.to_dict())
    return players


def impact_page(impacts, teams, manifest):
    from html import escape

    st.html(IMPACT_STYLE)
    st.header("On/Off Impact")
    page_intro("See how a team scored relative to its opponents with a player on the court and on the bench.",
               ["Find a player, then pick a season and team stint", "Compare on-court and bench scoring margins",
                "Use the league scatterplot to compare qualifying stints"])
    recent = impacts.loc[impacts.season_start.ge(2015)]
    if recent.empty:
        st.info("No on/off seasons are available.")
        return

    version = manifest["version"]
    completed_start = manifest.get("latest_completed_start")
    lookup = teams.set_index("team_id").team_name.to_dict()

    def team_name(tid):
        return lookup.get(tid, f"Team {tid}")

    team_col, player_col, season_col = st.columns([1.25, 1.75, 1])
    team_ids = sorted(recent.team_id.unique(), key=team_name)
    team_filter = team_col.selectbox(
        "Find by team", [0, *team_ids], key="impact_team_filter",
        format_func=lambda tid: team_name(tid) if tid else "All teams",
        help="Find players who appeared for this team in any season since 2015–16.",
    )
    stints_for_search = recent.loc[recent.team_id.eq(team_filter)] if team_filter else recent
    players = impact_player_order(stints_for_search, version)
    options = list(players)
    pid = player_col.selectbox(
        "Search player", options, index=kept_index("impact_player", options),
        format_func=players.get, key="impact_player",
        help="Sorted by points + rebounds + assists per game in each player's latest season, "
             "the same order as the Scouting Lab.",
    )
    available = sorted(recent.loc[recent.player_id.eq(pid), "season"].unique(), reverse=True)
    completed = [s for s in available if completed_start is None or int(s[:4]) <= completed_start]
    default_season = available.index(completed[0]) if completed else 0
    season = season_col.selectbox(
        "Season", available, key="impact_season", index=kept_index("impact_season", available, default_season),
    )
    st.caption("The team filter finds players who appeared for that team since 2015–16. "
               "Choose a team stint to see that team's results for the selected season.")

    season_rows = recent.loc[recent.season.eq(season)]
    player_rows = season_rows.loc[season_rows.player_id.eq(pid)].sort_values("minutes_on", ascending=False)
    stints = player_rows.team_id.tolist()
    tid = stints[0]
    if len(stints) > 1:
        default = stints.index(team_filter) if team_filter in stints else 0
        tid = st.selectbox(
            "Team stint", stints, index=default, format_func=team_name,
            key=f"impact_stint_{season}_{pid}_{team_filter}",
            help="Switch teams to see results for that team only.",
        )
    row = player_rows.loc[player_rows.team_id.eq(tid)].iloc[0]
    color = team_color(teams, tid)
    team_games = table("team_games", version)
    min_games = 20
    if season == recent.season.max() and completed_start is not None and int(season[:4]) > completed_start:
        counts = team_games.loc[team_games.season.eq(season)].groupby("team_id").game_id.nunique()
        if counts.reindex(teams.team_id, fill_value=0).lt(20).any():
            min_games = 5
    latest = team_games.loc[team_games.season.eq(season) & team_games.team_id.eq(tid), "date"].max()
    if pd.isna(latest):
        history = historical_game_log("team_games")
        if history is not None:
            latest = history.loc[history.season.eq(season) & history.team_id.eq(tid), "date"].max()
    if pd.notna(latest):
        st.caption(f"{team_name(tid)} team games included through {latest:%b} {latest.day}, {latest.year}.")
    st.html(
        f'<div class="impact-identity"><h3>{escape(row.player_name)}</h3>'
        f'<p><span class="impact-team-dot" style="--accent:{color}" aria-hidden="true"></span>'
        f'{escape(team_name(tid))} · {escape(season)}</p></div>'
    )

    st.subheader("On court vs. on bench")
    st.write("Team point margin per 48 minutes, using games the player appeared in.")
    on_minutes = f"{row.minutes_on:,.0f} minutes on court" if pd.notna(row.minutes_on) else "Minutes unavailable"
    off_minutes = f"{row.minutes_off:,.0f} minutes on bench" if pd.notna(row.minutes_off) else "Minutes unavailable"
    games_used = f"{row.valid_on_games:,.0f} of {row.games:,.0f} played games used"
    impact_cards([
        ("On court", impact.signed_margin(row.on_per48), "Points per 48", on_minutes, color),
        ("On bench", impact.signed_margin(row.off_per48), "Points per 48", off_minutes, chart_neutral(color)),
        ("On/Off difference", impact.signed_margin(row.on_off_diff), "Points per 48", games_used, "#b54b1c"),
    ])
    if pd.notna(row.on_per48) or pd.notna(row.off_per48):
        show_chart(impact.margin_bars(row, color, chart_neutral(color)), use_container_width=True)
    st.write(impact.court_summary(row, team_name(tid)))
    if row.reliability == "Low":
        st.info("Sample size: Limited. A short stretch on either side can make this comparison swing.")
    elif pd.notna(row.reliability):
        sample = "Large" if row.reliability == "High" else "Moderate"
        st.caption(f"Sample size: {sample} · {games_used}")
    st.caption("Teammates, opponents, and game situations also affect these margins.")

    impact_trend(season, pid, tid, team_games, version, color)
    impact_league_comparison(season_rows, teams, pid, tid, min_games=min_games)
    with st.expander("How to read On/Off Impact"):
        st.markdown(
            f"""
- **Team point margin** — Points scored minus points allowed. A positive margin means the team outscored opponents.
- **Per 48 minutes** — Divide the total point margin by the minutes in each group and multiply by 48. Both groups use the same scale.
- **On/Off difference** — The on-court margin minus the bench margin. Both groups use games the player appeared in with usable minutes and scoring data.
- **Sample size** — Limited means under 500 minutes on court or under 250 on the bench, or minutes are unavailable. Large means at least 1,500 on court and 500 on the bench. Everything in between is Moderate.
- **Trend** — Each point uses up to 10 recent appearances for the selected team. It starts after five usable games. A missing line means there were no usable minutes for that side of the comparison.
- **What to take away** — These comparisons describe team results in the minutes and games covered. Rotations, teammates, and opponents all influence them. [Historical NBA box scores]({SOURCE_NBA})
            """
        )


TEAM_FORECAST_STYLE = """
<style>
.stMainBlockContainer {padding-top:3.75rem;}
.forecast-scoreboard,.forecast-form-cards {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.7rem;}
.forecast-side {min-width:0; padding:.8rem 1rem; border:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
    border-top:4px solid var(--accent); border-radius:.7rem;
    background:color-mix(in srgb,var(--accent) 9%,transparent);}
.forecast-side h4 {margin:.2rem 0; padding:0; font-size:clamp(1rem,3vw,1.45rem);}
.forecast-side small {font-size:.85rem;}
.forecast-score {display:block; font-size:clamp(1.7rem,5vw,2.7rem); line-height:1.15;}
.forecast-chance {display:block; margin-top:.4rem;}
.forecast-team-heading {display:flex;flex-wrap:wrap;align-items:center;gap:.2rem .45rem;}
.forecast-favorite {display:inline-block;padding:.12rem .45rem;border-radius:999px;
    border:1px solid color-mix(in srgb,var(--accent) 60%,transparent);
    background:color-mix(in srgb,var(--accent) 15%,transparent);font-size:.78rem;font-weight:600;}
.forecast-scoreboard .forecast-side {border-top-width:1px;border-inline-start:4px solid var(--accent);}
.forecast-result {background:color-mix(in srgb,currentColor 5%,transparent);
    border:1px solid #8794a455;border-radius:.65rem;padding:.65rem .85rem;}
.forecast-result-scores {display:flex;flex-wrap:wrap;align-items:center;gap:.25rem .65rem;font-size:.95rem;}
.forecast-winner {font-weight:700;}
.forecast-winner-label {margin-inline-start:.3rem;font-size:.78rem;color:var(--result-win);}
.forecast-final-heading {display:flex;flex-wrap:wrap;align-items:center;gap:.35rem .65rem;margin-bottom:.35rem;}
.forecast-final-heading h4 {margin:0;padding:0;}
.forecast-verdict {border:1px solid #8794a466;border-radius:999px;padding:.15rem .5rem;font-size:.8rem;font-weight:600;}
.forecast-verdict[data-result="correct"] {--badge-color:var(--result-win);}
.forecast-verdict[data-result="missed"] {--badge-color:var(--result-miss);}
.forecast-verdict[data-result] {color:var(--badge-color,currentColor);
    background:color-mix(in srgb,var(--badge-color,currentColor) 12%,transparent);
    border-color:color-mix(in srgb,var(--badge-color,currentColor) 55%,transparent);}
.forecast-total {display:block;margin-top:.4rem;}
.forecast-margin-key {display:flex;flex-wrap:wrap;gap:.45rem .65rem;margin:.2rem 0 .45rem;}
.forecast-margin-key > span {display:inline-flex;align-items:center;gap:.45rem;
    border:1px solid #8794a466;border-radius:.5rem;padding:.2rem .4rem;font-size:.82rem;}
.forecast-margin-symbol {color:var(--cue);font-weight:700;min-width:1em;text-align:center;}
.forecast-form-record {display:block; font-size:1.4rem;}
.forecast-form-coverage {display:block; margin-top:.35rem;}
.forecast-win-bar {display:flex; height:.65rem; margin:.7rem 0 0; border-radius:999px; overflow:hidden;
    background:#f3eee4;}
.forecast-win-bar span {display:block; flex:none; height:100%;}
.forecast-win-bar span+span {border-inline-start:2px solid #fffdf8; box-sizing:border-box;}
:is(.st-key-team_swap_sides,.st-key-player_swap_sides) {width:100%; display:flex; justify-content:center; margin-top:1.75rem;}
:is(.st-key-team_swap_sides,.st-key-player_swap_sides) [data-testid="stTooltipHoverTarget"] {justify-content:center !important;}
:is(.st-key-team_swap_sides,.st-key-player_swap_sides) button {position:relative; width:2.4rem; height:2.5rem; min-width:0; padding:.35rem;}
:is(.st-key-team_swap_sides,.st-key-player_swap_sides) button > span {
    position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); margin:0;
}
:is(.st-key-team_swap_sides,.st-key-player_swap_sides) button [data-testid="stMarkdownContainer"] {
    position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap;
}
@media(max-width:640px) {
    .forecast-side {padding:.65rem;}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-team_swap_sides,.st-key-player_swap_sides)) {
        flex-wrap:wrap; gap:.45rem;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-team_swap_sides,.st-key-player_swap_sides))
        > [data-testid="stColumn"] {width:auto; min-width:0; flex:1 1 0;}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-team_swap_sides,.st-key-player_swap_sides))
        > [data-testid="stColumn"]:nth-child(2) {flex:0 0 2.4rem;}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-team_swap_sides,.st-key-player_swap_sides))
        > [data-testid="stColumn"]:last-child {flex:1 0 100%;}
}
</style>
"""


def forecast_margin_label(margin, home, away, digits=1):
    points = round(abs(margin), digits)
    if not points:
        return "Tie"
    team = home if margin > 0 else away
    return f"{team} by {points:.{digits}f}"


def forecast_scoreboard(result, home, away, colors):
    from html import escape

    cards = []
    for side, name in (("away", away), ("home", home)):
        score = result[f"{side}_score"]
        probability = result[f"{side}_win"]
        other_side = "home" if side == "away" else "away"
        favorite = (
            '<span class="forecast-favorite"><span aria-hidden="true">🎯</span> Predicted winner</span>'
            if probability > result[f"{other_side}_win"] else ""
        )
        cards.append(
            f'<article class="forecast-side" style="--accent:{colors[name]}">'
            f'<small>{side.title()}</small><div class="forecast-team-heading"><h4>{escape(name)}</h4>{favorite}</div>'
            f'<strong class="forecast-score">{score:.1f}</strong><small>Projected points</small>'
            f'<b class="forecast-chance">{probability:.1%} win chance</b></article>'
        )
    st.html(
        '<div class="forecast-scoreboard">' + "".join(cards) + '</div>'
        '<div class="forecast-win-bar" aria-hidden="true">'
        f'<span style="width:{result["away_win"]:.6%};background:{colors[away]}"></span>'
        f'<span style="width:{result["home_win"]:.6%};background:{colors[home]}"></span></div>'
        f'<small class="forecast-total">Projected total · <b>{result["total"]:.1f} points</b></small>'
    )


def forecast_margin_chart(result, home, away, colors, actual_margin=None, spread=None):
    import plotly.graph_objects as go

    margin = result["margin"]
    low = result["distribution"]["low"]
    high = result["distribution"]["high"]
    market_margin = -spread if spread is not None else None
    positions = [low, high, margin, actual_margin, market_margin]
    extent = max(4, *(abs(value) for value in positions if value is not None)) * 1.15
    neutral = DARK_CHART["text"] if dark() else "#526570"
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[low, high], y=[0, 0], mode="lines+markers",
        line=dict(color=neutral, width=4), marker=dict(size=8),
        text=[forecast_margin_label(value, home, away, 0) for value in (low, high)],
        hovertemplate="%{text}<extra>80% range endpoint</extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[margin], y=[0], mode="markers",
        marker=dict(symbol="diamond", size=13, color=colors[home if margin >= 0 else away]),
        hovertemplate=f"{forecast_margin_label(margin, home, away)}<extra>Projected margin</extra>",
    ))
    rows = ["Forecast"]
    if actual_margin is not None:
        rows.append("Actual")
        fig.add_trace(go.Scatter(
            x=[actual_margin], y=[-1], mode="markers",
            marker=dict(symbol="circle", size=15, color=forecast_result_colors()[0]),
            name="Actual",
            hovertemplate=f"{forecast_margin_label(actual_margin, home, away, 0)}<extra>Actual margin</extra>",
        ))
    if market_margin is not None:
        near_marker = min(abs(market_margin - value) for value in (margin, low, high)) < extent * .07
        fig.add_trace(go.Scatter(
            x=[market_margin], y=[.25 if near_marker else 0], mode="markers",
            marker=dict(symbol="square-open", size=12, color=neutral),
            name="Spread", hovertemplate=f"{home} {spread:+g}<extra>Home spread</extra>",
        ))
    fig.update_yaxes(
        tickvals=list(range(0, -len(rows), -1)), ticktext=rows,
        range=[.45 - len(rows), .55], fixedrange=True, showgrid=False, zeroline=False,
    )
    fig.add_vline(x=0, line_color="#697681", line_dash="dot")
    fig.update_xaxes(range=[-extent, extent], title_text="Away advantage  ←  Point margin  →  Home advantage",
                     tickformat=".0f")
    fig.update_layout(height=155 + 36 * (len(rows) - 1), margin=dict(l=68, r=16, t=12, b=48), showlegend=False)
    return fig


def forecast_margin_key(result, home, away, projection_color, actual_margin, spread):
    margin = result["margin"]
    dist = result["distribution"]
    low, high = (forecast_margin_label(dist[edge], home, away, 0) for edge in ("low", "high"))
    neutral = DARK_CHART["text"] if dark() else "#526570"
    entries = [
        ("◆", "Projected", forecast_margin_label(margin, home, away), projection_color),
        ("━", "80% range", f"{low} to {high}", neutral),
    ]
    if actual_margin is not None:
        entries.append(("●", "Actual", forecast_margin_label(actual_margin, home, away, 0), forecast_result_colors()[0]))
    if spread is not None:
        entries.append(("□", "Spread", f"{home} {spread:+g}", neutral))
    entries.append(("⋮", "Even score", "0 points", "#8b969e"))
    items = "".join(
        f'<span><span class="forecast-margin-symbol" style="--cue:{color}" aria-hidden="true">{symbol}</span>'
        f'<span><b>{escape(label)}</b> · {escape(value)}</span></span>'
        for symbol, label, value, color in entries
    )
    st.html(f'<div class="forecast-margin-key" aria-label="Point margin chart key">{items}</div>')


def team_recent_form(team_games, home_id, away_id, when, names, colors):
    from html import escape

    st.subheader("Recent form")
    st.caption("Each team’s games against any opponent before the matchup date. Above zero means the team outscored its opponent.")
    window = st.radio(
        "Recent games per team", [5, 10, 20], format_func=lambda count: f"Last {count}",
        key="team_recent_window", horizontal=True,
    )
    history = team_games.loc[
        team_games.date.lt(pd.Timestamp(when)) & team_games.team_id.isin([away_id, home_id])
    ]
    recent = history.sort_values("date").groupby("team_id").tail(window).copy()
    if recent.empty:
        st.info("No earlier box scores are available for these teams in this snapshot.")
        return
    recent["team_name"] = recent.team_id.map(names)
    opponents = recent.opponent_id.map(names).fillna("Unknown opponent")
    recent["opponent"] = recent.home.map({1: "vs. ", 0: "at "}).fillna("") + opponents
    recent["game_result"] = [
        f"{'W' if game.points > game.opp_points else 'L'} {game.points:.0f}–{game.opp_points:.0f}"
        if pd.notna(game.points) and pd.notna(game.opp_points) else "Final score unavailable"
        for game in recent.itertuples()
    ]
    cards = []
    for team_id in (away_id, home_id):
        team = recent.loc[recent.team_id.eq(team_id)]
        name = names[team_id]
        count = len(team)
        wins = int(team.win.sum())
        record = f"{wins}–{count - wins}" if count else "Unavailable"
        margin = team.margin.mean()
        average = f"Average margin: {impact.signed_margin(margin)} pts" if pd.notna(margin) else "Average margin unavailable"
        coverage = f"{count} of {window} games available" if count < window else f"{count} games"
        cards.append(
            f'<article class="forecast-side" style="--accent:{colors[name]}">'
            f'<h4>{escape(name)}</h4><strong class="forecast-form-record">{record}</strong>'
            f'<span>{average}</span><small class="forecast-form-coverage">{coverage}</small></article>'
        )
    st.html('<div class="forecast-form-cards">' + "".join(cards) + "</div>")
    fig = px.line(
        recent, x="date", y="margin", color="team_name", markers=True, color_discrete_map=colors,
        line_dash="team_name", line_dash_map={names[away_id]: "dash", names[home_id]: "solid"},
        custom_data=["team_name", "opponent", "game_result"],
        labels={"date": "Game date", "team_name": "Team", "margin": "Scoring margin (points)"},
    )
    fig.update_traces(
        hovertemplate="<b>%{customdata[0]} %{customdata[1]}</b><br>"
                      "%{x|%b %d, %Y}<br>"
                      "%{customdata[2]} · Margin %{y:+.0f} pts<extra></extra>"
    )
    fig.add_hline(y=0, line_color="#697681", line_dash="dot")
    fig.update_layout(height=350, margin=dict(l=45, r=15, t=40, b=52),
                      legend=dict(orientation="h", y=1.14, x=0))
    fig.update_yaxes(tickformat=".0f")
    show_chart(fig, use_container_width=True)


def forecast_matchup(names, version, latest, key="team", model_name="team"):
    mode = st.radio(
        "Find a matchup", ["Upcoming Games", "Past Games", "Custom Matchup"],
        key=f"{key}_matchup_mode", horizontal=True,
    )
    if mode != "Upcoming Games":
        try:
            tasks = bundle(model_name, version)["tasks"]
            cutoff = max(pd.Timestamp(task["inference_available_after"]) for task in tasks.values())
        except (ValueError, FileNotFoundError) as exc:
            st.warning(str(exc))
            return None
        earliest = cutoff.date() + timedelta(days=1)
        if mode == "Custom Matchup":
            latest_supported = None
            if model_name == "player":
                season_start = latest.year if latest.month >= 7 else latest.year - 1
                latest_supported = datetime(season_start + 1, 6, 30).date()
            return custom_matchup(names, key, latest, compact=True, earliest=earliest,
                                  latest_supported=latest_supported)

    today = pd.Timestamp(datetime.now(ZoneInfo("America/Chicago")).date())
    is_upcoming = mode == "Upcoming Games"
    if is_upcoming:
        fixtures = schedule_fixtures(names, version).sort_values(["date", "home_team_id"])
        games = fixtures.loc[fixtures.date.ge(today)]
        if games.empty:
            st.info("The schedule snapshot has no upcoming games. Choose Past Games or Custom Matchup above.")
            return None
        team_picker, dates_picker, game_picker = st.columns([1.15, 1, 2])
    else:
        recorded = table("games", version)
        games = recorded.loc[
            recorded.date.lt(today) & recorded.date.ge(pd.Timestamp(earliest))
            & recorded.home_team_id.isin(names) & recorded.away_team_id.isin(names)
            & recorded.home_points.notna() & recorded.away_points.notna()
        ].sort_values(["date", "home_team_id"])
        if games.empty:
            st.info("No recorded games in this snapshot fall within the model’s supported dates. Try Custom Matchup.")
            return None
        team_picker, opponent_picker = st.columns(2)
        game_picker = st

    if f"{key}_fixture_filter" not in st.session_state:
        st.session_state[f"{key}_fixture_filter"] = st.session_state.get(f"{key}_fixture_selection", 0)
    team_id = team_picker.selectbox(
        "Find by team", [0, *names], key=f"{key}_fixture_filter",
        format_func=lambda tid: names[tid] if tid else "All teams",
    )
    st.session_state[f"{key}_fixture_selection"] = team_id
    if team_id:
        games = games.loc[games.home_team_id.eq(team_id) | games.away_team_id.eq(team_id)]
    if games.empty:
        kind = "upcoming" if is_upcoming else "recorded past"
        game_picker.info(f"No {kind} games for this team are in the snapshot. Try All teams or Custom Matchup.")
        return None

    if is_upcoming:
        limit = dates_picker.selectbox(
            "Dates to show", [3, 7, 14, 30, "all"], key=f"{key}_upcoming_limit",
            format_func=lambda count: "All scheduled dates" if count == "all" else f"Next {count} game days",
        )
        days = games.date.drop_duplicates()
        if limit != "all":
            days = days.head(limit)
        slate = games.loc[games.date.isin(days)].set_index("game_id")
        labels = {
            gid: f"{row.date:%b} {row.date.day} · {names[row.away_team_id]} at {names[row.home_team_id]}"
            for gid, row in slate.iterrows()
        }
        game_label, game_key = "Upcoming matchup", f"{key}_upcoming_game"
    else:
        opponent = 0
        if team_id:
            opponents = set(games.loc[games.home_team_id.eq(team_id), "away_team_id"])
            opponents.update(games.loc[games.away_team_id.eq(team_id), "home_team_id"])
            opponent = opponent_picker.selectbox(
                "Opponent", [0, *sorted(opponents, key=names.get)], key=f"{key}_past_opponent_{team_id}",
                format_func=lambda tid: names[tid] if tid else "Any opponent",
                help="Includes meetings at either team's home court.",
            )
            if opponent:
                games = games.loc[games.home_team_id.eq(opponent) | games.away_team_id.eq(opponent)]
        month_picker, day_picker = st.columns(2)
        game_picker = st.container()
        months = games.date.dt.strftime("%Y-%m")
        month_options = sorted(months.unique(), reverse=True)
        previous_month = st.session_state.get(f"{key}_past_month")
        previous_day = st.session_state.get(f"{key}_past_date")
        filters = (team_id, opponent)
        changed_filter = st.session_state.get(f"{key}_past_last_filter") != filters
        if previous_month not in month_options or (
            changed_filter and previous_day is not None and not games.date.eq(pd.Timestamp(previous_day)).any()
        ):
            previous_month = month_options[0]
        st.session_state[f"{key}_past_last_filter"] = filters
        st.session_state[f"{key}_past_month"] = previous_month
        month = month_picker.selectbox(
            "Month", month_options,
            format_func=lambda value: pd.Period(value, freq="M").strftime("%B %Y"), key=f"{key}_past_month",
        )
        month_games = games.loc[months.eq(month)]
        game_counts = month_games.groupby(month_games.date.dt.date).game_id.nunique().sort_index(ascending=False)
        days = {
            day: f"{day:%b} {day.day} · {count} {'game' if count == 1 else 'games'}"
            for day, count in game_counts.items()
        }
        st.session_state[f"{key}_past_date"] = previous_day if previous_day in days else next(iter(days))
        day = day_picker.selectbox("Game day", list(days), format_func=days.get, key=f"{key}_past_date")
        slate = month_games.loc[month_games.date.eq(pd.Timestamp(day))].set_index("game_id")
        labels = {gid: f"{names[row.away_team_id]} at {names[row.home_team_id]}" for gid, row in slate.iterrows()}
        game_label, game_key = "Matchup", f"{key}_past_game"
    previous_game = st.session_state.get(game_key)
    if previous_game not in labels:
        # A date or filter change can leave the widget pointing at a game outside this slate.
        st.session_state[game_key] = next(iter(labels))
    game_id = game_picker.selectbox(game_label, list(labels), format_func=labels.get, key=game_key)
    selected = slate.loc[game_id]
    return selected.home_team_id, selected.away_team_id, selected.date.date()


def team_forecast_matchup(names, version, latest):
    return forecast_matchup(names, version, latest, "team", "team")


def team_actual_result(version, home_id, away_id, when):
    today = datetime.now(ZoneInfo("America/Chicago")).date()
    if when >= today:
        return None
    games = table("games", version)
    matches = games.loc[
        games.date.eq(pd.Timestamp(when)) & games.home_team_id.eq(home_id) & games.away_team_id.eq(away_id)
        & games.home_points.notna() & games.away_points.notna() & games.home_points.ne(games.away_points)
    ]
    return matches.iloc[0] if len(matches) == 1 else None


def forecast_result_colors():
    return ("#7fdfbe", "#ffb68b") if dark() else ("#12694f", "#9a3c14")


def forecast_actual_score(actual, home, away, forecast):
    winner = home if actual.home_points > actual.away_points else away
    scores = []
    for name, points in ((away, actual.away_points), (home, actual.home_points)):
        score = f"{escape(name)} {points:.0f}"
        if name == winner:
            score = f'<strong class="forecast-winner">{score}<small class="forecast-winner-label">Winner</small></strong>'
        scores.append(f"<span>{score}</span>")
    score_line = '<span aria-hidden="true">·</span>'.join(scores)
    verdict = ""
    outcome = "even"
    if forecast is not None:
        home_chance, away_chance = forecast["home_win"], forecast["away_win"]
        if home_chance == away_chance:
            verdict = "Equal win chances"
        else:
            favorite = home if home_chance > away_chance else away
            correct = favorite == winner
            outcome = "correct" if correct else "missed"
            verdict = "✓ Model correctly picked the winner" if correct else "✕ Model picked the wrong winner"
    badge = f'<span class="forecast-verdict" data-result="{outcome}">{verdict}</span>' if verdict else ""
    win_color, miss_color = forecast_result_colors()
    st.html(
        f'<div class="forecast-result" style="--result-win:{win_color};--result-miss:{miss_color}">'
        f'<div class="forecast-final-heading"><h4>Final score</h4>{badge}</div>'
        f'<div class="forecast-result-scores">{score_line}</div></div>'
    )


@st.cache_data(show_spinner=False)
def team_market_record(version):
    """Held-out 2025-26 forecasts scored against historical betting lines for the same games."""
    def backtest(name, prefix):
        frame = table(f"backtest_team_{name}", version).query("period == 'test'")
        return frame[["game_id", "actual", "prediction"]].rename(
            columns={"actual": f"{prefix}_actual", "prediction": f"{prefix}_pred"})

    games = backtest("margin", "margin").merge(backtest("total", "total"), on="game_id").merge(
        backtest("home_win", "win"), on="game_id")
    odds = table("odds_history", version)[["game_id", "spread_home", "total_line"]]
    games = games.merge(odds, on="game_id", how="left", validate="one_to_one")
    record = {"n": len(games), "season": str(table("backtest_team_margin", version).query("period == 'test'").season.iloc[0]),
              "winner": float(((games.win_pred >= .5) == games.win_actual.eq(1)).mean())}
    lined = games.loc[games.spread_home.notna()]
    favorite = lined.spread_home.ne(0)
    record["market_winner"] = float((np.sign(-lined.spread_home[favorite]) == np.sign(lined.margin_actual[favorite])).mean())
    record["margin_mae"] = float((games.margin_actual - games.margin_pred).abs().mean())
    record["market_margin_mae"] = float((lined.margin_actual + lined.spread_home).abs().mean())
    record["total_mae"] = float((games.total_actual - games.total_pred).abs().mean())
    totals = games.loc[games.total_line.notna()]
    record["market_total_mae"] = float((totals.total_actual - totals.total_line).abs().mean())
    covered = lined.margin_actual + lined.spread_home
    pick = lined.margin_pred + lined.spread_home
    ats = covered.ne(0) & pick.ne(0)
    record["ats"] = float(((covered > 0) == (pick > 0))[ats].mean())
    record["ats_n"] = int(ats.sum())
    over = totals.total_actual - totals.total_line
    lean = totals.total_pred - totals.total_line
    ou = over.ne(0) & lean.ne(0)
    record["ou"] = float(((over > 0) == (lean > 0))[ou].mean())
    record["ou_n"] = int(ou.sum())
    return record


def _metric_rows(data, label=""):
    """Flatten nested JSON into (metric, value) rows; lists of records are labeled by their first field."""
    if isinstance(data, dict):
        for key, value in data.items():
            yield from _metric_rows(value, f"{label} {key}".strip())
    elif isinstance(data, list) and data and all(isinstance(item, dict) for item in data):
        for item in data:
            first_key, first_value = next(iter(item.items()))
            rest = {k: v for k, v in item.items() if k != first_key}
            yield from _metric_rows(rest, f"{label} {first_key} {first_value}".strip())
    else:
        yield {"metric": label.replace("_", " "), "value": round(data, 4) if isinstance(data, float) else data}


def evaluation_csv(data):
    """CSV text for a downloaded evaluation: a table for lists of records, metric/value rows otherwise."""
    if isinstance(data, list) and all(isinstance(item, dict) for item in data):
        frame = pd.DataFrame(data)
    else:
        return pd.DataFrame(list(_metric_rows(data)), columns=["metric", "value"]).to_csv(index=False)
    return frame.to_csv(index=False, float_format="%.4f")


def evaluation_results_csv(evaluation, prefix):
    """One row per model and period for each target that starts with the prefix."""
    rows = []
    for target, entry in evaluation.items():
        if not target.startswith(prefix):
            continue
        for result in entry.get("results", []):
            rows.append({"target": target.removeprefix(f"{prefix}_"), "model": result.get("model"),
                         "period": result.get("period"), "selected": result.get("model") == entry.get("selected"),
                         **result, "training_cutoff": entry.get("training_cutoff")})
    frame = pd.DataFrame(rows)
    if "training_cutoff" in frame:
        frame["training_cutoff"] = frame.pop("training_cutoff")
    return frame.to_csv(index=False, float_format="%.4f")


def evaluation_downloads(prefix):
    path = APP / "evaluation.json"
    with st.popover("Download the full evaluation"):
        baseline = APP / "baselines.json"
        if baseline.exists():
            st.download_button("Baseline comparison", evaluation_csv(json.loads(baseline.read_text()).get(prefix)),
                               file_name=f"{prefix}_baselines.csv", mime="text/csv")
        if path.exists():
            st.download_button("Model evaluation", evaluation_results_csv(json.loads(path.read_text()), prefix),
                               file_name=f"{prefix}_evaluation.csv", mime="text/csv")
        market = APP / "market_evaluation.json"
        if prefix == "team" and market.exists():
            st.download_button("Historical market comparison", evaluation_csv(json.loads(market.read_text())),
                               file_name="market_evaluation.csv", mime="text/csv")


def team_accuracy(version):
    needed = [APP / f"backtest_team_{name}.csv.gz" for name in ("margin", "total", "home_win")] + [APP / "odds_history.csv.gz"]
    if not all(path.exists() for path in needed):
        return
    with st.expander("How accurate are these forecasts?"):
        r = team_market_record(version)
        st.write(f"We tested the model on all {r['n']:,} games of the {r['season']} season. "
                 "It never saw these games while it was being built, so this is a fair test.")
        html_table(pd.DataFrame({
            "Check": ["Picked the winner", "Average miss on the final margin", "Average miss on total points",
                      "Against the spread (ATS) win rate", "Over/under win rate"],
            "CourtIQ model": [f"{r['winner']:.1%}", f"{r['margin_mae']:.1f} pts", f"{r['total_mae']:.1f} pts",
                              f"{r['ats']:.1%} of {r['ats_n']:,}", f"{r['ou']:.1%} of {r['ou_n']:,}"],
            "Betting lines": [f"{r['market_winner']:.1%} (favorite)", f"{r['market_margin_mae']:.1f} pts (spread)",
                              f"{r['market_total_mae']:.1f} pts (total)", "—", "—"],
        }), numeric={"CourtIQ model", "Betting lines"})
        st.caption("ATS and over/under compare the model's projected margin and total with each game's betting line; "
                   "pushes are left out. At typical −110 odds a bettor needs about 52.4% to break even, so these "
                   "forecasts are not a betting edge. The historical betting file doesn't say whether its lines are "
                   "opening or closing (kickoff) lines.")
        evaluation_downloads("team")


@st.cache_data(show_spinner=False, max_entries=256)
def cached_team_forecast(version, model_modified, home, away, when, spread):
    from src.models import team

    return team.predict(table("team_games", version), home, away, when, spread,
                        model("team", version, model_modified))


def team_page(t, teams, version):
    st.html(TEAM_FORECAST_STYLE)
    st.header("Team Forecasts")
    page_intro("Pick any game to see each team's chance of winning and the projected final score.",
               ["Find a game", "Read the win chances and score", "Optional: add the home spread"])
    names = teams.set_index("team_id").team_name.to_dict()
    matchup_choice = team_forecast_matchup(names, version, t.date.max())
    if matchup_choice is None:
        return
    h, a, when = matchup_choice
    if st.session_state.get("team_matchup_mode") == "Past Games":
        st.caption(f"This forecast uses only box scores from games played before {when:%b} {when.day}, {when.year}.")
    else:
        st.caption(f"Forecast uses box scores before game day, available through {t.date.max():%b %d, %Y}.")
    home, away = names[h], names[a]
    home_color, away_color = pair_colors(teams, h, a)
    colors = {away: away_color, home: home_color}
    actual = team_actual_result(version, h, a, when)

    forecast_summary = st.container()
    spread_toggle, spread_input = st.columns([1, 1.3], vertical_alignment="bottom")
    margin_heading = spread_toggle.empty()
    use_spread = spread_toggle.toggle("Include home spread", key="team_use_spread",
                                      help="Adds a spread marker and each side’s chance to cover.")
    spread_value = spread_input.number_input(
        "Home spread", min_value=-60.0, max_value=60.0, value=-4.5, step=.5,
        key="team_spread", disabled=not use_spread,
        help="Enter a spread from −60 to +60. At −4.5, the home team must win by 5 or more to cover.",
    )
    spread = spread_value if use_spread else None

    result = None
    progress = forecast_summary.progress(0, text="Loading the forecast model…")
    try:
        model_path = APP.parent / "artifacts" / "team.pkl"
        modified = model_path.stat().st_mtime_ns
        model("team", version, modified)
        progress.progress(45, text="Building each team's recent form and ratings…")
        result = cached_team_forecast(version, modified, h, a, when, spread)
        progress.progress(100, text="Forecast ready")
    except (ValueError, FileNotFoundError) as exc:
        forecast_summary.warning(str(exc))
    finally:
        progress.empty()

    if result is not None:
        with forecast_summary:
            st.subheader("Historical forecast" if actual is not None else "Matchup at a glance")
            forecast_scoreboard(result, home, away, colors)
            if actual is not None:
                forecast_actual_score(actual, home, away, result)
            if result["disagreement"]:
                st.info("The projected score and the win chances favor different teams. Each comes from a separate model.")
        margin_heading.subheader("Point margin")
        dist = result["distribution"]
        actual_margin = actual.home_points - actual.away_points if actual is not None else None
        codes = teams.set_index("team_id").team_code.to_dict()
        projection_color = colors[home if result["margin"] >= 0 else away]
        forecast_margin_key(result, codes[h], codes[a], projection_color, actual_margin, spread)
        show_chart(forecast_margin_chart(result, home, away, colors, actual_margin, spread))
        if spread is not None:
            st.write(f"**Spread outcomes** · Home covers {dist['home_cover']:.0%} · "
                     f"Away covers {dist['away_cover']:.0%} · Push {dist['push']:.0%}")
    elif actual is not None:
        with forecast_summary:
            forecast_actual_score(actual, home, away, None)

    odds = APP / "odds_today.csv"
    with st.expander("Today's market lines"):
        if odds.exists():
            html_table(pd.read_csv(odds))
            st.caption("Check the retrieval time. Choose a matchup above and type its spread in manually.")
        else:
            st.caption("Market lines are unavailable in this snapshot. You can still type a spread in manually.")

    team_recent_form(t, h, a, when, names, colors)
    team_accuracy(version)
    with st.expander("How to read Team Forecasts"):
        st.markdown(
            f"""
- **Win chance** — How often the model expects each team to win a game like this one.
- **Projected score** — Expected points for each team. The win chance comes from a separate model, so the two can occasionally disagree.
- **Home spread** — Home covers when its final margin plus the spread is above zero. A push means exactly zero.
- **Likely range** — Based on how far past forecasts missed. 8 in 10 games like this one finished inside it.
- **Recent form** — Each dot is one game. Point margin is points scored minus points allowed.
- **Coverage** — Forecasts only use games played before the selected date. [Historical NBA box scores]({SOURCE_NBA})
            """
        )
        if result is not None:
            st.caption(f"This model supports dates after {result['cutoff']}. Dataset version {result['version']}.")


@st.cache_data(show_spinner=False, max_entries=256)
def cached_player_forecast(version, model_modified, player_id, opponent_id, when, home):
    from src.models import player
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1, user_api="openmp"):
        frame, _ = player.predict(table("player_games", version), table("team_games", version), player_id,
                                  opponent_id, when, home, model("player", version, model_modified))
    return frame


def player_meetings(players, first, second, when):
    """Every earlier game where both players appeared on opposite teams, one row per game."""
    played = players.loc[players.played & players.date.lt(pd.Timestamp(when))]
    columns = ["game_id", "date", "season", "team_id", "points", "rebounds", "assists", "minutes"]
    joint = played.loc[played.player_id.eq(first), columns].merge(
        played.loc[played.player_id.eq(second), columns].drop(columns=["date", "season"]),
        on="game_id", suffixes=("_a", "_b"))
    return joint.loc[joint.team_id_a.ne(joint.team_id_b)].sort_values("date", ascending=False)


def stand_in_lines(games, stat):
    """Average of each player's previous (up to) 10 games in the same season, needing at least 5.
    Only earlier games count, so the line is known before tipoff. `games` must be sorted by
    player, season and date."""
    keys = [games.player_id, games.season_start]
    previous = games.groupby(keys)[stat].shift(1)
    return previous.groupby(keys).rolling(10, min_periods=5).mean().reset_index(level=[0, 1], drop=True)


@st.cache_data(show_spinner=False)
def player_prop_record(version):
    """Held-out over/under record against a stand-in line: the player's average over his previous
    (up to) 10 games that season, requiring at least 5. Not a sportsbook prop line."""
    games = table("player_games", version)
    results = {}
    for stat in ("points", "rebounds", "assists"):
        path = APP / f"backtest_player_{stat}.csv.gz"
        if not path.exists():
            continue
        test = table(f"backtest_player_{stat}", version).query("period == 'test'")
        season = games.loc[games.played & games.season_start.isin(test.season_start.unique())]
        season = season.sort_values(["player_id", "season_start", "date", "game_id"])
        scored = test.merge(season.assign(line=stand_in_lines(season, stat))[["game_id", "player_id", "line"]],
                            on=["game_id", "player_id"], how="inner", validate="one_to_one").dropna(subset=["line"])
        result = scored.actual - scored.line
        lean = scored.prediction - scored.line
        valid = result.ne(0) & lean.ne(0)
        results[stat] = {"rate": float(((result > 0) == (lean > 0))[valid].mean()), "n": int(valid.sum()),
                         "season": str(test.season.iloc[0]),
                         "mae": float((test.actual - test.prediction).abs().mean())}
    return results


def player_accuracy(version):
    record = player_prop_record(version)
    if not record:
        return
    baselines = {}
    path = APP / "baselines.json"
    if path.exists():
        baselines = {row["target"]: row["mae"] for row in json.loads(path.read_text()).get("player", [])}
    with st.expander("How accurate are these projections?"):
        season = next(iter(record.values()))["season"]
        st.write(f"We tested the model on every player game of the {season} season, which it never saw while "
                 "being built.")
        html_table(pd.DataFrame({
            "Stat": [stat.title() for stat in record],
            "Average miss": [f"{r['mae']:.1f}" for r in record.values()],
            "Miss using last-10 average only": [f"{baselines[s]:.1f}" if s in baselines else "—" for s in record],
            "Over/under win rate*": [f"{r['rate']:.1%} of {r['n']:,}" for r in record.values()],
        }), numeric={"Average miss", "Miss using last-10 average only", "Over/under win rate*"})
        st.caption("*Our data has no historical sportsbook prop lines, so the over/under check uses a stand-in line: "
                   "the player's average over his previous 10 games that season (at least 5 games needed). A pick "
                   "wins when the projection lands on the same side of that line as the real result; exact ties are "
                   "left out. A coin flip would score about 50%. Real prop lines are sharper, so expect a lower "
                   "rate against them.")
        evaluation_downloads("player")


STAT_ABBR = {"points": "PTS", "rebounds": "REB", "assists": "AST"}


def player_average_label(count):
    if count == 0:
        return "Training average"
    return "Last-10 average" if count >= 10 else f"{count}-game average"


def player_card(name, team, side, color, frame, recent_counts, actual=None):
    stats = []
    projections = {} if frame is None else {row.stat: row for row in frame.itertuples()}
    for stat, label in STAT_ABBR.items():
        row = projections.get(stat)
        actual_label = ""
        if actual is not None:
            value = actual[stat]
            actual_label = f'<span class="player-actual">Actual {value:.0f}</span>' if pd.notna(value) else '<span>Actual —</span>'
        projection = ""
        if row is not None:
            average = player_average_label(recent_counts[stat])
            projection = (f'<strong>{row.prediction:.1f}</strong><span>Range {row.low:.0f}–{row.high:.0f}</span>'
                          f'<span>{average} {row.baseline:.1f}</span>')
        stats.append(
            f'<div class="ciq-stat"><b>{label}</b>{projection}{actual_label}</div>')
    badge = ""
    if frame is None:
        badge = ('<span class="player-projection-warning"><span aria-hidden="true">⚠</span> '
                 'Projection unavailable</span>')
    tiles = f'<div class="ciq-stat-row">{"".join(stats)}</div>' if frame is not None or actual is not None else ""
    return (f'<article class="ciq-card" style="--accent:{color}">'
            f'<div class="player-card-team"><small>{side} · {escape(team)}</small>{badge}</div>'
            f'<h4>{escape(name)}</h4>'
            f'{tiles}</article>')


def player_projection_charts(sides, recent_counts, actual=None):
    import plotly.graph_objects as go

    ink = DARK_CHART["text"] if dark() else "#334651"
    grid = DARK_CHART["grid"] if dark() else "#e0e4e7"
    labels = [name for name, _, _ in sides]
    by_stat = [
        frame.set_index("stat") if frame is not None else
        pd.DataFrame(index=list(STAT_ABBR), columns=["prediction", "baseline", "low", "high"], dtype=float)
        for _, _, frame in sides
    ]
    captions = []
    if any(frame is not None for _, _, frame in sides):
        captions.append("Bars show the **projection**, circles mark the **comparison average**, "
                        "and capped lines show the **likely range (80%)**.")
    if actual is not None and actual.notna().any().any():
        captions.append("Green diamonds mark **actual results**.")
    if captions:
        st.caption(" ".join(captions))
    for column, stat in zip(st.columns(3), STAT_ABBR):
        values = [frame.loc[stat] for frame in by_stat]
        baseline_labels = recent_counts[stat].map(player_average_label)
        figure = go.Figure(go.Bar(
            x=[0, 1], y=[row.prediction for row in values], orientation="v", width=.55,
            marker_color=[color for _, color, _ in sides], opacity=.65,
            customdata=[[label, row.baseline, row.low, row.high, baseline_label]
                        for label, row, baseline_label in zip(labels, values, baseline_labels)],
            hovertemplate="<b>%{customdata[0]}</b><br>Projection: %{y:.1f}<br>"
                          "%{customdata[4]}: %{customdata[1]:.1f}<br>"
                          "80% range: %{customdata[2]:.1f}–%{customdata[3]:.1f}<extra></extra>",
        ))
        for x, row in enumerate(values):
            if pd.isna(row.prediction):
                continue
            figure.add_trace(go.Scatter(
                x=[x, x, None, x - .09, x + .09, None, x - .09, x + .09],
                y=[row.low, row.high, None, row.low, row.low, None, row.high, row.high],
                mode="lines", line=dict(color=ink, width=2), hoverinfo="skip",
            ))
        figure.add_trace(go.Scatter(
            x=[-.18, .82], y=[row.baseline for row in values], mode="markers",
            marker=dict(symbol="circle-open", size=12, color=ink, line=dict(width=2)),
            customdata=list(zip(labels, baseline_labels)),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}: %{y:.1f}<extra></extra>",
        ))
        maximum = max([1, *(max(row.prediction, row.baseline, row.high) for row in values if pd.notna(row.prediction))])
        if actual is not None:
            actual_points = [(value, x, label) for value, x, label in zip(actual[stat], (0, 1), labels) if pd.notna(value)]
            if actual_points:
                scores, levels, names = zip(*actual_points)
                maximum = max(maximum, *scores)
                comparisons = []
                for score, x in zip(scores, levels):
                    prediction = values[x].prediction
                    comparison = ""
                    if pd.notna(prediction):
                        difference = round(score - prediction, 1)
                        if difference == 0:
                            outcome = "Matched projection"
                        else:
                            direction = "above" if difference > 0 else "below"
                            outcome = f"{abs(difference):.1f} {direction} projection"
                        comparison = f"<br>Projected: {prediction:.1f}<br>{outcome}"
                    comparisons.append(comparison)
                figure.add_trace(go.Scatter(
                    x=[x + .18 for x in levels], y=scores, mode="markers", name="Actual",
                    marker=dict(symbol="diamond", size=11, color=forecast_result_colors()[0]), cliponaxis=False,
                    text=names, customdata=comparisons,
                    hovertemplate="<b>%{text}</b><br>Actual: %{y:.0f}%{customdata}<extra></extra>",
                ))
        figure.update_layout(
            title=dict(text=stat.title(), x=.5, font=dict(size=15)), height=320,
            margin=dict(l=31, r=12, t=35, b=8), showlegend=False,
        )
        figure.update_xaxes(range=[-.5, 1.5], showticklabels=False, showgrid=False, fixedrange=True)
        figure.update_yaxes(range=[0, maximum * 1.08], nticks=6, showgrid=True, gridcolor=grid,
                            ticks="outside", tickformat="~g", fixedrange=True)
        with column:
            show_chart(figure, theme=None, config={"displayModeBar": False})
            name_labels = "".join(f'<span>{escape(name)}</span>' for name in labels)
            st.html(f'<div class="player-chart-labels">{name_labels}</div>')


def player_page(p, t, teams, version):
    st.html(TEAM_FORECAST_STYLE)
    edge_color, warning_color = forecast_result_colors()
    st.html(f"""<style>
    .ciq-table strong.player-stat-edge {{
        display:inline-block; white-space:nowrap; padding:.06rem .32rem; border-radius:.3rem;
        color:{edge_color} !important;
        background:color-mix(in srgb,{edge_color} 14%,transparent);
        border:1px solid color-mix(in srgb,{edge_color} 42%,transparent);
    }}
    .ciq-stat .player-actual {{color:{edge_color};font-weight:700;margin-top:.3rem;}}
    .player-chart-labels {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));
        padding:0 12px 0 31px;margin-top:-.65rem;text-align:center;font-size:.82rem;line-height:1.25;}}
    .player-chart-labels span {{padding:0 .2rem;overflow-wrap:anywhere;}}
    .player-card-team {{display:flex;flex-wrap:wrap;align-items:center;gap:.25rem .5rem;}}
    .player-projection-warning {{display:inline-block;padding:.1rem .45rem;border-radius:999px;
        font-size:.78rem;font-weight:650;color:{warning_color};
        background:color-mix(in srgb,{warning_color} 14%,transparent);
        border:1px solid color-mix(in srgb,{warning_color} 48%,transparent);}}
    </style>""")
    st.header("Player Matchups")
    page_intro("Pick a game, then one player from each team, to compare their projected points, rebounds and assists.",
               ["Find a game", "Pick a player on each team", "Compare projections and past meetings"])
    names = teams.set_index("team_id").team_name.to_dict()
    codes = teams.set_index("team_id").team_code.to_dict()
    choice = forecast_matchup(names, version, p.loc[p.played, "date"].max(), key="player", model_name="player")
    if choice is None:
        return
    home, away, when = choice
    prior = p[p.date.lt(pd.Timestamp(when)) & p.played]
    ordered = prior.sort_values(["date", "game_id"])
    season_start = when.year if when.month >= 7 else when.year - 1
    game = team_actual_result(version, home, away, when)
    is_custom = st.session_state.get("player_matchup_mode") == "Custom Matchup"
    offseason = False
    fallback_teams = []
    date_hint = ""
    notes = []
    if game is not None:
        roster = p.loc[p.game_id.eq(game.game_id) & p.played & p.team_id.isin([home, away])].copy()
        source = "Player lists show recorded appearances for this game."
    else:
        roster = ordered.drop_duplicates("player_id", keep="last")
        roster = roster.loc[roster.team_id.isin([home, away])].copy()
        roster = roster.loc[roster.season_start.eq(roster.groupby("team_id").season_start.transform("max"))]
        fallback_teams = roster.loc[roster.season_start.lt(season_start), "team_id"].unique()
        source = "Player lists use each player’s last recorded team. Trades, injuries, and lineup changes can affect who plays."
        if len(fallback_teams):
            fallback_names = ", ".join(names[team_id] for team_id in fallback_teams)
            source = f"Player lists use last-known teams, with prior-season data for {fallback_names}. Rosters and availability may differ."
        if is_custom:
            dates = t.loc[t.season_start.eq(season_start), "date"]
            completed = json.loads((APP / "manifest.json").read_text())["latest_completed_start"]
            day = pd.Timestamp(when)
            offseason = (
                when.month in (7, 8, 9)
                or (not dates.empty and day < dates.min())
                or (season_start <= completed and not dates.empty and day > dates.max())
            )
            date_hint = "Try a regular-season date after both players have a recorded game."
            tasks = bundle("player", version)["tasks"]
            cutoff = max(pd.Timestamp(task["inference_available_after"]) for task in tasks.values())
            ranges = t.loc[t.date.gt(cutoff)].groupby("season_start").date.agg(["min", "max"])
            if not ranges.empty:
                distances = (ranges["min"] - day).clip(lower=pd.Timedelta(0)) + (
                    day - ranges["max"]
                ).clip(lower=pd.Timedelta(0))
                start, end = ranges.loc[distances.idxmin(), ["min", "max"]]
                date_hint = (
                    "Try regular-season dates after both players’ first recorded games "
                    f"({start:%b} {start.day}, {start.year}–{end:%b} {end.day}, {end.year})."
                )
            if offseason:
                date_hint = "Projections are unavailable on offseason dates. " + date_hint
    recent = ordered.groupby("player_id").tail(10)
    roster["recent_minutes"] = roster.player_id.map(recent.groupby("player_id").minutes.mean())
    away_col, home_col = st.columns(2)
    with away_col:
        b = choose(roster[roster.team_id.eq(away)], "p_b", f"Away player · {names[away]}")
    with home_col:
        a = choose(roster[roster.team_id.eq(home)], "p_a", f"Home player · {names[home]}")
    status = st.empty()
    latest = p.date.max()
    if a is None or b is None:
        notes.append("The data doesn’t provide a player list for both teams.")
        if date_hint:
            notes.append(date_hint)
        status.warning("**Matchup status.** " + source + "\n\n" +
                       "\n\n".join(notes))
        return
    player_names = roster.set_index("player_id").player_name
    home_color, away_color = pair_colors(teams, home, away)

    same_season = ordered.loc[ordered.season_start.eq(season_start) & ordered.player_id.isin([b, a])]
    eligible = set(same_season.player_id)
    if not offseason:
        missing = [player_names[pid] for pid in (b, a) if pid not in eligible]
        if missing:
            notes.append(f"No projection for {', '.join(missing)}. A projection requires an earlier recorded game that season.")
    recent_counts = (same_season.groupby("player_id").tail(10)
                     .groupby("player_id")[list(STAT_ABBR)].count().reindex([b, a], fill_value=0))
    forecasts = {}
    if eligible and not offseason:
        progress = st.progress(0, text="Loading the projection model…")
        try:
            modified = (APP.parent / "artifacts" / "player.pkl").stat().st_mtime_ns
            for position, (pid, opponent, is_home) in enumerate(((b, home, False), (a, away, True)), start=1):
                if pid in eligible:
                    progress.progress(35 * position, text=f"Projecting {player_names[pid]}…")
                    try:
                        forecasts[pid] = cached_player_forecast(version, modified, pid, opponent, when, is_home)
                    except (ValueError, FileNotFoundError) as exc:
                        notes.append(f"No projection for {player_names[pid]}. {exc}")
        except FileNotFoundError as exc:
            notes.append("Player projections are unavailable because the model file is missing.")
        finally:
            progress.empty()

    if forecasts:
        source += f" Projections use earlier box scores, with data available through {latest:%b %d, %Y}."
    elif date_hint and (offseason or not eligible):
        if not offseason:
            first_games = p.loc[
                p.played & p.season_start.eq(season_start) & p.player_id.isin([b, a])
            ].groupby("player_id").date.min()
            if len(first_games) == 2 and first_games.max() < latest:
                first_supported_day = first_games.max() + timedelta(days=1)
                date_hint = (
                    f"Try {first_supported_day:%b} {first_supported_day.day}, {first_supported_day.year} "
                    "or a later date in the same regular season, after both players have a recorded game."
                )
        notes.append(date_hint)
    if notes or len(fallback_teams):
        status.warning("\n\n".join(["**Matchup status.** " + source, *notes]))
    else:
        status.caption("**Matchup status.** " + source)
    actual = roster.set_index("player_id")[list(STAT_ABBR)].loc[[b, a]] if game is not None else None
    if actual is None and not forecasts:
        st.subheader("Selected players")
    elif forecasts:
        st.subheader("Projected and actual stat lines" if actual is not None else "Projected stat line")
    else:
        st.subheader("Actual stat lines")
    cards = [
        player_card(player_names[pid], names[team_id], side, color, forecasts.get(pid), recent_counts.loc[pid],
                    actual.loc[pid] if actual is not None else None)
        for pid, team_id, side, color in ((b, away, "Away", away_color), (a, home, "Home", home_color))
    ]
    st.html(f'<div class="ciq-cards">{"".join(cards)}</div>')
    if forecasts or (actual is not None and actual.notna().any().any()):
        player_projection_charts([
            (player_names[b], away_color, forecasts.get(b)),
            (player_names[a], home_color, forecasts.get(a)),
        ], recent_counts, actual)

    meetings = player_meetings(p, b, a, when)
    st.subheader("Past meetings")
    if meetings.empty:
        st.info(f"{player_names[a]} and {player_names[b]} haven't played against each other in this snapshot.")
    else:
        st.write(f"**{len(meetings)}** earlier {'game' if len(meetings) == 1 else 'games'} with both players "
                 "on opposite teams, newest first. Boxes mark the higher stat in each game.")
        display = pd.DataFrame({
            "date": meetings.date.map(lambda d: f"{d:%b} {d.day}, {d.year}"),
            "game": [f"{codes.get(x, '?')} vs {codes.get(y, '?')}" for x, y in zip(meetings.team_id_a, meetings.team_id_b)],
            **{f"{stat}_{side}": meetings[f"{stat}_{side}"].map(lambda v: "—" if pd.isna(v) else f"{v:.0f}")
               for side in ("a", "b") for stat in ("points", "rebounds", "assists", "minutes")},
        })
        higher = {
            f"{stat}_{side}": meetings[f"{stat}_{side}"].gt(meetings[f"{stat}_{other}"]).fillna(False).tolist()
            for stat in STAT_ABBR for side, other in (("a", "b"), ("b", "a"))
        }
        html_table(display, headers=["Date", "Teams", *(["PTS", "REB", "AST", "MIN"] * 2)],
                   groups=[("", 2), (player_names[b], 4), (player_names[a], 4)],
                   numeric=[c for c in display.columns if c[-2:] in ("_a", "_b")], higher=higher)
        if len(meetings) < 3:
            st.caption("Only a few meetings, so treat these as anecdotes rather than a trend.")
    player_accuracy(version)
    with st.expander("How to read Player Matchups"):
        st.markdown(
            f"""
- **Projection** — The model's expected points, rebounds and assists, using each player's recent games, rest, home court and the opponent's defense and pace.
- **Range** — Based on how far past projections missed. 8 in 10 past games landed inside it.
- **Comparison average** — The player's average over up to 10 earlier games that season. The label shows how many games were used. A projection requires an earlier recorded appearance that season.
- **Past meetings** — Games where both players appeared for opposing teams. Box scores don't show who guarded whom.
- **Coverage** — Projections only use games before the selected date. [Historical NBA box scores]({SOURCE_NBA})
            """
        )


@st.cache_data(show_spinner=False)
def breakout_history(seasons):
    return season_features(seasons)


def breakout_accuracy(version, history):
    path = APP / "backtest_breakout_breakout.csv.gz"
    if not path.exists():
        return
    test = table("backtest_breakout_breakout", version).query("period == 'test'")
    if test.empty:
        return
    test = test.sort_values("prediction", ascending=False, kind="stable").reset_index(drop=True)
    test["rank"] = test.index + 1
    top = test.head(15)
    hits = int(top.actual.sum())
    rate = test.actual.mean()
    outcome_start = int(test.season_start.iloc[0])
    outcome = f"{outcome_start}-{(outcome_start + 1) % 100:02d}"
    baseline = f"{outcome_start - 1}-{outcome_start % 100:02d}"
    st.subheader(f"How the model did in {outcome}")
    st.write(f"The model ranked candidates using {baseline} stats, then checked who met all three breakout criteria in {outcome}.")
    st.html(
        '<div class="ciq-cards">'
        '<article class="ciq-card breakout-score" style="--accent:#a8441a">'
        f'<strong>{hits} of {len(top)}</strong><span>top picks broke out</span>'
        '</article>'
        '<article class="ciq-card breakout-score" style="--accent:#317aca">'
        f'<strong>{rate:.1%}</strong><span>of all test players broke out '
        f'({int(test.actual.sum())} of {len(test)})</span></article></div>'
    )

    def change(before, after):
        if pd.isna(before) or pd.isna(after):
            return "—"
        return f"{after - before:+.1f}", f"{before:.1f} → {after:.1f}"

    prior = history.loc[history.season_start.eq(outcome_start - 1)].set_index("player_id")
    final = history.loc[history.season_start.eq(outcome_start)].set_index("player_id")
    hits_table = test.loc[test.actual.eq(1)].set_index("player_id")
    before, after = prior.reindex(hits_table.index), final.reindex(hits_table.index)
    rows = pd.DataFrame({
        "Rank": hits_table["rank"],
        "Player": after.player_name.fillna(before.player_name),
        "Minutes per game": [change(a, b) for a, b in zip(before.mpg, after.mpg)],
        "Production percentile": [change(a, b) for a, b in zip(before.pra_pctl, after.pra_pctl)],
        "Predicted chance": hits_table.prediction.map(breakout_chance_label),
    })
    comparison_columns = ("Minutes per game", "Production percentile")
    number_columns = {"Rank", "Predicted chance", *comparison_columns}
    if not rows.empty:
        st.markdown(f"**Players who broke out in {outcome}**")
        st.caption(
            f"Stats compare {baseline} → {outcome}. Rank and chance come from the preseason test predictions."
            + (f" Shaded rows mark top-{len(top)} picks." if hits else "")
        )
        html_table(rows, numeric=number_columns, stacked=comparison_columns,
                   highlight=rows["Rank"].le(len(top)).tolist())
    with st.expander("How accurate is Breakout Watch?"):
        st.write(f"We tested the model on {len(test):,} players heading into the {outcome} season. "
                 "It never saw that season while it was being built.")
        st.markdown(
            f"- **{hits} of its top 15 picks** actually broke out.\n"
            f"- Breakouts are rare: only **{rate:.0%}** of all players broke out, so 15 random picks would "
            f"average about **{15 * rate:.1f}**.\n"
            "- Treat the list as \"players worth watching\", not a guarantee. Most players on it won't break out."
        )
        evaluation_downloads("breakout")


def breakout_chance_label(probability):
    if probability < .001:
        return "<0.1%"
    return f"{probability:.1%}" if probability < .1 else f"{probability:.0%}"


def breakout_progress(history, selected, upcoming, forecast_start, version):
    season_players = history.loc[history.season_start.eq(forecast_start)]
    latest_completed = json.loads((APP / "manifest.json").read_text())["latest_completed_start"]
    games = table("player_games", version)
    through = games.loc[games.season_start.eq(forecast_start) & games.played, "date"].max()
    provisional = False
    if forecast_start > latest_completed and not season_players.empty:
        team_games = table("team_games", version)
        counts = team_games.loc[team_games.season.eq(upcoming)].groupby("team_id").game_id.nunique()
        provisional = counts.reindex(table("teams", version).team_id, fill_value=0).lt(20).any()
    min_games = 5 if provisional else 20
    hist = history.loc[history.player_id.eq(selected.player_id) & history.season_start.le(forecast_start)].copy()
    if provisional:
        eligible = season_players.games.ge(min_games) & season_players.mpg.ge(15)
        ranks = season_players.pra_per36.where(eligible).rank(method="average", pct=True) * 100
        hist.loc[hist.season_start.eq(forecast_start), "pra_pctl"] = ranks.reindex(hist.index)
    current_rows = hist.loc[hist.season_start.eq(forecast_start)]
    current = current_rows.iloc[0] if not current_rows.empty else None
    targets = {
        "mpg": max(20, selected.mpg + 5),
        "pra_pctl": selected.pra_pctl + 15,
    }
    metrics = {"mpg": "Minutes per game", "pra_pctl": "Production percentile", "pra_per36": "Production per 36"}
    colors = {"mpg": "#317aca", "pra_pctl": "#bd652e", "pra_per36": "#168458"}
    cards = []
    for metric, target in targets.items():
        value = current[metric] if current is not None else float("nan")
        current_label = f"{value:.1f}" if pd.notna(value) else '<span aria-label="Unavailable">—</span>'
        if pd.notna(value):
            current_rounded, previous_rounded = round(value, 1), round(selected[metric], 1)
            direction, symbol = ("up", "↑") if current_rounded > previous_rounded else (
                ("down", "↓") if current_rounded < previous_rounded else ("flat", "→")
            )
            description = {"up": "Higher", "down": "Lower", "flat": "Unchanged"}[direction]
            current_label += (
                f' <span class="breakout-direction {direction}" role="img"'
                f' aria-label="{description} compared with last season" title="{description} compared with last season">{symbol}</span>'
            )
        current_context = (
            ' · provisional<sup>*</sup>'
            if metric == "pra_pctl" and provisional and pd.notna(value) else ""
        )
        context = ""
        if metric == "pra_pctl" and pd.isna(value):
            if current is None:
                reason = "no games recorded this season"
            else:
                unmet = []
                if current.games < min_games:
                    unmet.append(f"{int(current.games)} games played ({min_games} required)")
                if pd.notna(current.mpg) and current.mpg < 15:
                    unmet.append(f"{current.mpg:.1f} MPG (15 MPG required)")
                reason = " and ".join(unmet) or "season stats are incomplete"
            context = f"<small>No production rank yet: {reason}.</small>"
        cards.append(
            f'<article class="ciq-card" style="--accent:{colors[metric]}"><h4>{metrics[metric]}</h4>'
            '<dl class="breakout-comparison">'
            f'<div><dt>Last season</dt><dd>{selected[metric]:.1f}</dd></div>'
            f'<div class="breakout-current"><dt>This season{current_context}</dt><dd>{current_label}</dd></div>'
            f'<div><dt>Target</dt><dd>{target:.1f}</dd></div>'
            f'</dl>{context}</article>'
        )
    st.html(f"""
        <style>
        .breakout-comparison {{margin:0 0 .3rem;}}
        .breakout-comparison > div {{display:flex;flex-wrap:wrap;justify-content:space-between;
            align-items:baseline;gap:.15rem .6rem;padding:.26rem .45rem;}}
        .breakout-comparison dd {{margin:0;font-weight:650;font-variant-numeric:tabular-nums;}}
        .breakout-current {{background:color-mix(in srgb,var(--accent) 12%,transparent);border-radius:.35rem;}}
        </style>
        <div class="ciq-cards">{"".join(cards)}</div>
    """)
    raw = f"{current.pra_per36:.1f}" if current is not None and pd.notna(current.pra_per36) else "Unavailable"
    st.markdown(f"**Production per 36 min this season:** {raw} · Points + rebounds + assists")
    in_progress = hist.season_start.eq(forecast_start) & (forecast_start > latest_completed)
    for column, (metric, label) in zip(st.columns(3), metrics.items()):
        with column:
            completed = hist.assign(**{metric: hist[metric].mask(in_progress)})
            line = px.line(completed, x="season", y=metric, markers=True,
                           color_discrete_sequence=[colors[metric]])
            hover = f"%{{x}}<br>{label}: %{{y:.1f}}<extra></extra>"
            line.update_traces(connectgaps=False, hovertemplate=hover)
            if in_progress.any() and pd.notna(current[metric]):
                previous = hist.loc[hist.season_start.eq(forecast_start - 1) & hist[metric].notna()]
                if not previous.empty:
                    line.add_scatter(
                        x=[previous.iloc[0].season, current.season],
                        y=[previous.iloc[0][metric], current[metric]], mode="lines",
                        line=dict(color=colors[metric], dash="dot"), hoverinfo="skip", showlegend=False,
                    )
                line.add_scatter(
                    x=[current.season], y=[current[metric]], mode="markers",
                    marker=dict(color=colors[metric], symbol="circle-open"), hovertemplate=hover, showlegend=False,
                )
            if metric in targets:
                line.add_hline(y=targets[metric], line_dash="dash", line_color=colors[metric],
                               annotation_text=f"Target {targets[metric]:.1f}", annotation_position="top left")
            if metric == "pra_pctl":
                line.update_yaxes(range=[0, 100])
            line.update_yaxes(title=None, nticks=5)
            line.update_xaxes(type="category", title=None, nticks=4, tickangle=0)
            line.update_layout(title=dict(text=label, font=dict(size=14), x=.02),
                               height=185, margin=dict(l=34, r=14, t=32, b=28))
            show_chart(line, config={"displayModeBar": False})
    if provisional:
        st.markdown(
            f"**\\* Early-season rankings.** {ranks.count()} players qualify with {min_games}+ games and 15+ minutes per game. "
            "Percentiles can shift as more players qualify. The tracker returns to the standard 20-game minimum "
            "once every team has 20 recorded games. Last season’s baseline and the official target use the standard cutoff."
        )
    if pd.notna(through):
        st.caption(
            f"The current-season progress metrics use {upcoming} NBA box scores "
            f"from games played through {through:%b} {through.day}, {through.year}."
        )


def breakout_page(seasons, version):
    st.header("Breakout Watch")
    up, down = forecast_result_colors()
    st.html(f"""<style>
    .breakout-score strong,.breakout-chance strong {{display:block;font-size:clamp(1.65rem,4vw,2.3rem);line-height:1.2;}}
    .breakout-score > span {{font-size:.9rem;}}
    .ciq-cell-detail {{margin-inline-start:.45rem;font-size:.78rem;opacity:.8;}}
    .breakout-direction {{margin-inline-start:.25rem;font-weight:700;}}
    .breakout-direction.up {{color:{up};}}
    .breakout-direction.down {{color:{down};}}
    </style>""")
    path = APP / "breakout_candidates.csv.gz"
    if not path.exists():
        st.info("Breakout model not prepared. Run the offline training command.")
        return
    f = table("breakout_candidates", version)
    if f.empty:
        st.info("No breakout candidates are available.")
        return
    forecast_start = int(f.season_start.max()) + 1
    upcoming = f"{forecast_start}-{(forecast_start + 1) % 100:02d}"
    history = breakout_history(seasons)
    page_intro(f"See which players the model thinks are most likely to take a big leap in {upcoming}.",
               ["Scan the top 10", "Pick a player to see his track record", "Check how past picks did"])
    st.html(
        '<div class="ciq-card" style="--accent:#a8441a"><b>What counts as a breakout?</b>'
        '<div class="ciq-stat-row" style="margin-top:.5rem">'
        '<div class="ciq-stat"><b>PLAYING TIME</b><strong>20+ MPG</strong><span>Season average</span></div>'
        '<div class="ciq-stat"><b>PLAYING TIME GAIN</b><strong>+5 MPG</strong><span>Vs. last season</span></div>'
        '<div class="ciq-stat"><b>PRODUCTION RANK GAIN</b><strong>+15</strong><span>Percentile points</span></div>'
        '</div><small style="display:block;margin-top:.5rem">All three are required. '
        'Production ranks points + rebounds + assists per 36 min among eligible NBA players.</small></div>')
    st.caption(f"Estimates use stats through the {f.season.iloc[0]} season. Rookies are excluded. "
               "Chances are model estimates, not guarantees.")
    st.subheader("Top 10 breakout chances")
    leaders = f.nlargest(10, "probability").sort_values("probability").copy()
    leaders["chance"] = leaders.probability.map(breakout_chance_label)
    chart = px.bar(leaders, x="probability", y="player_name", orientation="h", text="chance",
                   labels={"probability": "Estimated breakout chance", "player_name": "Player"},
                   color_discrete_sequence=["#a8441a"])
    chart.update_traces(textposition="outside", cliponaxis=False,
                        hovertemplate="%{y}: %{text}<extra></extra>")
    chart.update_xaxes(tickformat=".0%", range=[0, min(1, leaders.probability.max() * 1.18)])
    chart.update_yaxes(title_text=None, automargin=True)
    chart.update_layout(height=400, margin=dict(l=10, r=40, t=40, b=40), bargap=.35)
    show_chart(chart)
    st.subheader("Player track record")
    pid = choose(f, "breakout_player", "Search player")
    if pid is not None:
        selected = f[f.player_id.eq(pid)].iloc[0]
        rank = int(f.probability.rank(ascending=False, method="min")[f.player_id.eq(pid)].iloc[0])
        st.html(
            f'<div class="ciq-card" style="--accent:#a8441a"><small>Rank #{rank} of {len(f)}</small>'
            f'<h4>{escape(selected.player_name)}</h4><div class="breakout-chance">'
            f'<strong>{escape(breakout_chance_label(selected.probability))}</strong>'
            f'<span>Preseason chance of meeting all three breakout criteria by the end of {upcoming}.</span></div></div>')
        breakout_progress(history, selected, upcoming, forecast_start, version)
    breakout_accuracy(version, history)

"""CarteraLab: comparador de carteres amb dades històriques reals.

Executa:  streamlit run app.py
(La versió anterior de la interfície és a app_old.py.)
"""
from __future__ import annotations

import base64
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data as D
from core import portfolio as P

# Nom de l'app: canvia'l només aquí
APP_NAME = "CarteraLab"
APP_TAGLINE = "Compara la teva cartera amb dades reals"
ASSETS = Path(__file__).parent / "assets"
LOGO_SVG = ASSETS / "logo.svg"
LOGO_PNG = ASSETS / "logo.png"
LOGO_ICON = LOGO_PNG if LOGO_PNG.exists() else LOGO_SVG  # al núvol només hi ha l'SVG

st.set_page_config(page_title=APP_NAME, page_icon=str(LOGO_ICON), layout="wide",
                   initial_sidebar_state="collapsed")
st.logo(str(LOGO_ICON), size="large")

# --------------------------------------------------------------------------- #
# Estil
# --------------------------------------------------------------------------- #
PALETTE = ["#6C5CE7", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#257de0", "#ec4647"]
ASSET_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6C5CE7", "#008a17",
                "#ec4647", "#00a8c6", "#8d8d8d", "#b07d48"]
GRID = "rgba(128,128,128,0.18)"
USER = "La teva cartera"

ICON = {"SP500": "🇺🇸", "IBEX": "🇪🇸", "BTC": "₿", "ETH": "Ξ", "GOLD": "🪙", "NDX": "💻",
        "SX5E": "🇪🇺", "WORLD": "🌍", "BONDS": "🏛️", "CASH": "💶"}
VICON = {USER: "👤", "Sense cripto": "🙅", "10% en cripto": "🌱", "20% en cripto": "🚀",
         "Equiponderada": "⚖️", "Paritat de risc": "🧘", "Mínima volatilitat": "🛡️",
         "Màxim Sharpe": "🎯", "La meva variant": "🎛️"}

PRESETS = {
    "🧪 Exemple": {"SP500": 50, "IBEX": 20, "BTC": 10, "ETH": 5, "GOLD": 15},
    "🛡️ Conservadora": {"BONDS": 50, "WORLD": 20, "GOLD": 15, "CASH": 15},
    "⚖️ Equilibrada": {"SP500": 30, "SX5E": 20, "BONDS": 30, "GOLD": 20},
    "🔥 Agressiva": {"NDX": 40, "SP500": 30, "IBEX": 10, "BTC": 15, "ETH": 5},
    "🚀 Cripto 20 %": {"SP500": 40, "IBEX": 20, "GOLD": 20, "BTC": 15, "ETH": 5},
}

st.html("""<style>
.block-container {padding-top: 4rem; max-width: 1400px;}
[data-testid="stMetricValue"] {font-size: 2rem; font-weight: 700;}
.hero {display: flex; align-items: center; gap: .9rem;}
.hero img {width: 52px; height: 52px; flex: none;}
.hero h1 {font-size: 2.6rem; margin: 0; padding: 0;}
.hero p {font-size: 1.15rem; opacity: .75; margin-top: .2rem;}
.podium {text-align: center; font-size: 2.6rem; line-height: 1;}
.big {font-size: 1.6rem; font-weight: 700;}
.muted {opacity: .65; font-size: .9rem;}
</style>""")


import plotly.io as pio

pio.templates["carteralab"] = go.layout.Template(layout=dict(
    font=dict(size=14, color="#31333f"), separators=",.", hovermode="x unified",
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=20, t=30, b=10),
    hoverlabel=dict(bgcolor="white", font_size=13, bordercolor="#ddd"),
    xaxis=dict(showgrid=False, showline=False, zeroline=False, hoverformat="%d/%m/%Y", ticks=""),
    yaxis=dict(showgrid=True, gridcolor="rgba(128,128,128,0.15)", zeroline=False, showline=False),
    legend=dict(font=dict(size=13), bgcolor="rgba(0,0,0,0)"),
    colorway=["#6C5CE7", "#f4a261", "#2a9d8f", "#e9c46a", "#e76f9a", "#4ea8de", "#8d99ae", "#ef476f"]))
pio.templates.default = "plotly_white+carteralab"

# El mateix color per a la mateixa alternativa a tots els gràfics; la teva cartera sempre lila
VCOLOR = {"La teva cartera": "#6C5CE7", "Sense cripto": "#8d99ae", "10% en cripto": "#52b788",
          "20% en cripto": "#f4a261", "Equiponderada": "#e76f9a", "Paritat de risc": "#4ea8de",
          "Mínima volatilitat": "#2a9d8f", "Màxim Sharpe": "#e9b949", "La meva variant": "#ef476f"}


def style_fig(fig: go.Figure, pct: bool = False, height: int = 460) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=20, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=-0.15, font=dict(size=13)),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font=dict(size=14),
                      separators=",.")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickformat=".0%" if pct else ",.0f")
    return fig


def money(x: float, ccy: str) -> str:
    return f"{x:,.0f} {'€' if ccy == 'EUR' else '$'}".replace(",", ".")


def label(k: str) -> str:
    return f"{ICON.get(k, '📌')} {catalog[k]['name']}"


class MissingData(RuntimeError):
    pass


@st.cache_data(ttl=12 * 3600, show_spinner="⏳ Descarregant i contrastant dades reals…")
def get_data(keys: tuple[str, ...], ccy: str, custom: dict) -> D.MarketData:
    md = D.load_market_data(list(keys), ccy, custom=custom or None)
    # Si Yahoo ha fallat per a algun actiu, no ho guardem a la memòria cau (una excepció no es desa):
    # així el proper intent torna a descarregar en lloc de repetir l'error durant 12 h.
    cat = {**D.CATALOG, **(custom or {})}
    falten = [cat[k]["name"] for k in keys if cat[k]["yahoo"] and k not in md.prices.columns]
    if falten:
        raise MissingData(", ".join(falten))
    return md


# --------------------------------------------------------------------------- #
# Estat inicial i callbacks
# --------------------------------------------------------------------------- #
def apply_preset(name: str) -> None:
    p = PRESETS[name]
    st.session_state["assets"] = list(p)
    for k in D.CATALOG:
        st.session_state[f"w_{k}"] = int(p.get(k, 0))


def fit_100() -> None:
    sel = st.session_state.get("assets") or []
    w = {k: st.session_state.get(f"w_{k}", 0) for k in sel}
    tot = sum(w.values())
    if tot <= 0:
        w = {k: 1 for k in sel}
        tot = len(sel)
    raw = {k: v * 100 / tot for k, v in w.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[:100 - sum(out.values())]:
        out[k] += 1
    for k, v in out.items():
        st.session_state[f"w_{k}"] = v


if "assets" not in st.session_state:
    apply_preset("🧪 Exemple")

# --------------------------------------------------------------------------- #
# Opcions avançades (en un popover) i actiu personalitzat
# --------------------------------------------------------------------------- #
catalog = dict(D.CATALOG)

hero, opts = st.columns([5, 1], vertical_alignment="center")
logo_b64 = base64.b64encode(LOGO_SVG.read_bytes()).decode()
hero.html(f"<div class='hero'><img src='data:image/svg+xml;base64,{logo_b64}' alt=''>"
          f"<div><h1>{APP_NAME}</h1><p>{APP_TAGLINE}</p></div></div>")
with opts.popover("⚙️ Opcions", width="stretch"):
    ccy = st.segmented_control("Moneda", ["EUR", "USD"], default="EUR", required=True,
                               help="Els actius en dòlars es converteixen amb el tipus de canvi oficial (FRED).")
    rf = st.number_input("Tipus sense risc (%)", value=2.0, step=0.25,
                         help="Per a les ràtios de Sharpe i Sortino.") / 100
    opt_all = st.toggle("Optimitzar amb tots els actius", value=False,
                        help="Les carteres optimitzades poden fer servir actius que no tens.")

# Actius de Yahoo afegits per l'usuari (es guarden a la sessió i surten amb la resta d'actius)
st.session_state.setdefault("custom_assets", {})
custom = dict(st.session_state["custom_assets"])
catalog.update(custom)
if msg := st.session_state.pop("custom_msg", None):
    st.toast(msg, icon="✅" if msg.startswith("Afegit") else "⚠️")


def add_custom() -> None:
    t = st.session_state.get("new_ticker", "").strip().upper()
    if not t:
        return
    key = f"X:{t}"
    cur = D.yahoo_currency(t)
    if cur not in ("EUR", "USD"):
        st.session_state["custom_msg"] = f"No trobo {t} a Yahoo Finance en EUR o USD"
        return
    st.session_state["custom_assets"][key] = {"name": t, "yahoo": t, "ccy": cur,
                                              "type": st.session_state.get("new_type", "renda variable"),
                                              "check": None, "desc": "Afegit per tu (Yahoo Finance)"}
    if key not in st.session_state["assets"]:
        st.session_state["assets"] = st.session_state["assets"] + [key]
    st.session_state[f"w_{key}"] = 0
    st.session_state["new_ticker"] = ""
    st.session_state["custom_msg"] = f"Afegit {t} ({cur}). Posa-li un % amb el lliscador."

# --------------------------------------------------------------------------- #
# 1. Cartera
# --------------------------------------------------------------------------- #
st.subheader("1 · La teva cartera")
st.caption("Comença amb una cartera feta o tria els actius tu mateix 👇")
pcols = st.columns(len(PRESETS))
for col, name in zip(pcols, PRESETS):
    col.button(name, on_click=apply_preset, args=(name,), width="stretch")

options = list(catalog)
st.session_state["assets"] = [a for a in st.session_state["assets"] if a in options]
def remove_custom(key: str) -> None:
    st.session_state["custom_assets"].pop(key, None)
    st.session_state["assets"] = [a for a in st.session_state["assets"] if a != key]
    st.session_state.pop(f"w_{key}", None)


pc1, pc2 = st.columns([6, 1], vertical_alignment="top")
selected = pc1.pills("Actius", options, selection_mode="multi", key="assets", format_func=label,
                     label_visibility="collapsed", width="stretch", wrap=True)
with pc2.popover("➕ Altres", width="stretch", help="Afegeix qualsevol actiu de Yahoo Finance"):
    st.text_input("Ticker de Yahoo Finance", key="new_ticker", placeholder="p. ex. AAPL, SAN.MC",
                  help="El codi tal com surt a finance.yahoo.com. Ha de cotitzar en EUR o USD.")
    st.segmented_control("Tipus", ["renda variable", "cripto", "or", "bons"], key="new_type",
                         default="renda variable", required=True)
    st.button("➕ Afegir", on_click=add_custom, type="primary", width="stretch")
    for key, meta in custom.items():
        st.button(f"🗑️ Treure {meta['name']}", key=f"del_{key}", on_click=remove_custom, args=(key,),
                  width="stretch")
if not selected:
    st.info("👆 Toca algun actiu per començar.")
    st.stop()

left, right = st.columns([3, 2], gap="large")
with left:
    scols = st.columns(2)
    weights = {}
    for i, k in enumerate(selected):
        weights[k] = scols[i % 2].slider(label(k), 0, 100, key=f"w_{k}", format="%d %%",
                                         help=catalog[k].get("desc"))
    total = sum(weights.values())
with right:
    asset_color = {k: ASSET_COLORS[i % len(ASSET_COLORS)] for i, k in enumerate(options)}
    pos = {k: v for k, v in weights.items() if v > 0}
    fig = go.Figure(go.Pie(labels=[label(k) for k in pos], values=list(pos.values()), hole=0.62,
                           marker=dict(colors=[asset_color[k] for k in pos], line=dict(color="white", width=2)),
                           textinfo="percent", sort=False, hovertemplate="%{label}: %{value} %<extra></extra>"))
    ok = abs(total - 100) < 0.01
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=0, b=0), showlegend=True,
                      legend=dict(font=dict(size=13)), paper_bgcolor="rgba(0,0,0,0)",
                      annotations=[dict(text=f"<b>{total:.0f}%</b>", x=0.5, y=0.5, showarrow=False,
                                        font=dict(size=30, color="#00b894" if ok else "#ec4647"))])
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

if not ok:
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.warning(f"Els percentatges sumen **{total:.0f} %** — han de sumar 100 %.", icon="⚖️")
    c2.button("⚖️ Ajusta a 100 %", on_click=fit_100, type="primary", width="stretch")
    st.stop()
weights = pos
# --------------------------------------------------------------------------- #
# 2. Quant i quan
# --------------------------------------------------------------------------- #
st.subheader("2 · Quant i des de quan")
load_keys = list(dict.fromkeys(selected + (list(D.CATALOG) if opt_all else [])))
try:
    md = get_data(tuple(load_keys), ccy, custom)
except MissingData as e:
    st.error(f"Ara mateix Yahoo Finance no ens dona les dades de **{e}**. Sol passar quan el servei "
             "rep massa peticions: espera un minut i torna-ho a provar, o treu aquest actiu de la cartera.",
             icon="📡")
    st.button("🔄 Torna-ho a provar")
    st.stop()
except Exception as e:  # noqa: BLE001
    st.error(f"No s'han pogut descarregar les dades ({e}). Torna-ho a provar d'aquí a un moment.", icon="📡")
    st.button("🔄 Torna-ho a provar")
    st.stop()
missing = [k for k in weights if k not in md.prices.columns]
if missing:
    st.error("Falten dades de: " + ", ".join(catalog[k]["name"] for k in missing))
    st.stop()

avail = md.prices[list(weights) + [c for c in md.prices.columns if c not in weights]].dropna()
dmin, dmax = avail.index[0], avail.index[-1]
max_years = (dmax - dmin).days / 365.25
names_tmp = {**{k: v["name"] for k, v in catalog.items()}, **md.names}

MESOS = ["gen.", "febr.", "març", "abr.", "maig", "juny", "jul.", "ag.", "set.", "oct.", "nov.", "des."]


def mes(d: pd.Timestamp) -> str:
    return f"{MESOS[d.month - 1]} {d.year}"


a1, a3 = st.columns([1, 2], gap="large")
initial = a1.number_input(f"💰 Import inicial ({'€' if ccy == 'EUR' else '$'})", min_value=100,
                          value=30_000, step=1_000)
reb_map = {"Mai": "Mai (comprar i mantenir)", "Mensual": "Mensual", "Trimestral": "Trimestral",
           "Anual": "Anual"}
reb = a3.segmented_control("🔄 Rebalanceig", list(reb_map), default="Anual", required=True,
                           help="Cada quant es tornen a posar els pesos als % inicials.")
rebalance = P.REBALANCE_RULES[reb_map[reb]]

# Període: botons ràpids, un any concret o un rang lliure de mesos.
# La data mínima és la primera en què TOTS els actius triats tenen dades.
periods = {"Aquest any": "ytd", "1 any": 1, "3 anys": 3, "5 anys": 5, "Tot": None,
           "🗓️ Un any concret": "year", "📆 Tria dates": "custom"}
per_opts = [p for p, y in periods.items() if not isinstance(y, int) or y <= max_years]
firsts = {k: md.raw[k].index[0] for k in md.raw if k in weights}
limiter = max(firsts, key=firsts.get) if firsts else None
lim_txt = (f" (les dades de {names_tmp.get(limiter, limiter)} comencen el {mes(firsts[limiter])})"
           if limiter and firsts[limiter] >= dmin - pd.Timedelta(days=7) else "")
per = st.segmented_control("📅 Període", per_opts, default="Tot", required=True,
                           help=f"Es pot analitzar des del {mes(dmin)}{lim_txt} fins al {mes(dmax)}.")
end = dmax
kind = periods[per]
if kind == "custom":
    months = pd.period_range(dmin, dmax, freq="M")
    labels = [mes(m.start_time) for m in months]
    default_from = mes(max(dmin, dmax - pd.DateOffset(years=5)))
    r0, r1 = st.select_slider("📆 Des de … fins a …", options=labels,
                              value=(default_from if default_from in labels else labels[0], labels[-1]),
                              help="Arrossega els dos extrems per triar el mes d'inici i el de final.")
    start = max(months[labels.index(r0)].start_time, dmin)
    end = min(months[labels.index(r1)].end_time, dmax)
    st.caption(f"Pots començar com a molt aviat el {mes(dmin)}{lim_txt}.")
elif kind == "year":
    years = [y for y in range(dmin.year, dmax.year + 1)
             if (min(pd.Timestamp(f"{y}-12-31"), dmax) - max(pd.Timestamp(f"{y}-01-01"), dmin)).days >= 90]
    full = [y for y in years if y < dmax.year]
    yr_sel = st.pills("Quin any?", years[::-1], default=(full or years)[-1], required=True)
    start = max(pd.Timestamp(f"{yr_sel}-01-01"), dmin)
    end = min(pd.Timestamp(f"{yr_sel}-12-31"), dmax)
    if start > pd.Timestamp(f"{yr_sel}-01-01") or end < pd.Timestamp(f"{yr_sel}-12-31"):
        st.caption(f"⚠️ {yr_sel} no és complet a les dades: del {start:%d/%m} al {end:%d/%m}.")
elif kind == "ytd":
    start = max(pd.Timestamp(f"{dmax.year}-01-01"), dmin)
else:
    start = dmin if kind is None else max(dmin, dmax - pd.DateOffset(years=kind))
prices = avail.loc[start:end]
SHORT = len(prices) > 0 and (kind in ("ytd", "year") or (prices.index[-1] - prices.index[0]).days < 365)
if SHORT and len(prices) >= 60:
    st.info("Període curt (un any o menys): es mostra el **rendiment del període** en lloc del rendiment anual, "
            "i les mètriques anualitzades (volatilitat, Sharpe…) són menys fiables.", icon="💡")
if len(prices) < 60:
    st.error("El període és massa curt: tria com a mínim uns 3 mesos.", icon="📅")
    st.stop()

names = {**{k: v["name"] for k, v in catalog.items()}, **md.names}
crypto = [k for k in prices.columns if catalog[k]["type"] == "cripto"]
universe = list(prices.columns) if opt_all else list(weights)
variants = P.build_variants(weights, prices, crypto, rf=rf, optimize_universe=universe)

with st.expander("🎛️ Crea la teva pròpia variant"):
    ccols = st.columns(min(len(prices.columns), 5))
    cw = {}
    for i, k in enumerate(prices.columns):
        cw[k] = ccols[i % len(ccols)].slider(label(k) if k in catalog else names[k], 0, 100,
                                             int(round(weights.get(k, 0))), key=f"cw_{k}")
    if sum(cw.values()) > 0 and P.normalize(cw) != P.normalize(weights):
        variants.append(P.Variant("La meva variant", P.normalize(cw), "Variant manual (es normalitza a 100 %)."))
        st.success("Afegida al gràfic com a 🎛️ «La meva variant»")

# --------------------------------------------------------------------------- #
# Càlculs
# --------------------------------------------------------------------------- #
color = {v.name: VCOLOR.get(v.name, PALETTE[i % len(PALETTE)]) for i, v in enumerate(variants)}
series = {v.name: P.backtest(prices, v.weights, rebalance, initial) for v in variants}
base = series[USER]
rows = []
for v in variants:
    m = P.metrics(series[v.name], rf)
    m["Supera la teva (finestres d'1 any)"] = (np.nan if v.name == USER
                                                else P.rolling_win_rate(series[v.name], base, 365))
    rows.append({"Cartera": v.name, "Composició": P.describe_weights(v.weights, names),
                 "hindsight": v.hindsight, **m})
table = pd.DataFrame(rows).set_index("Cartera")


def vname(n: str) -> str:
    return f"{VICON.get(n, '✨')} {n}{' *' if table.loc[n, 'hindsight'] else ''}"


# --------------------------------------------------------------------------- #
# 3. Resultat
# --------------------------------------------------------------------------- #
_yrs = (prices.index[-1] - prices.index[0]).days / 365.25
_dur = f"{_yrs:.0f} anys" if _yrs >= 1.5 else ("1 any" if _yrs >= 0.95 else
                                               f"{round(_yrs * 12)} mesos")
st.subheader(f"3 · Resultat · Del {mes(prices.index[0])} al {mes(prices.index[-1])} · {_dur}",
             help=f"Exactament del {prices.index[0]:%d/%m/%Y} al {prices.index[-1]:%d/%m/%Y}. "
                  "La inversió inicial es fa el primer dia.")
um = table.loc[USER]
monthly = base.resample("ME").last()
spark_value = monthly.round(0).tolist()
spark_year = (pd.concat([base.iloc[:1], base.resample("YE").last()]).pct_change().dropna() * 100).round(1).tolist()
spark_vol = (base.pct_change().rolling(63).std() * np.sqrt(252) * 100).resample("ME").last().dropna().round(1).tolist()
spark_dd = (P.drawdown(base).resample("ME").min() * 100).round(1).tolist()
k1, k2, k3, k4 = st.columns(4)
k1.metric("💰 Valor final", money(um["Valor final"], ccy), f"{um['Rendibilitat total']:+.1%}",
          border=True, chart_data=spark_value, chart_type="area", help="Evolució mensual del valor.")
if SHORT:
    k2.metric("📈 Rendiment del període", f"{um['Rendibilitat total']:+.1%}", "no anualitzat",
              delta_color="off", delta_arrow="off", border=True, chart_data=spark_value, chart_type="line",
              help="Quant ha guanyat o perdut la cartera entre la data d'inici i la de final (no anualitzat).")
else:
    k2.metric("📈 Rendiment anual", f"{um['Rendibilitat anual (CAGR)']:.1%}", f"millor any {um['Millor any']:+.0%}",
              border=True, chart_data=spark_year, chart_type="bar",
              help="CAGR: creixement mitjà compost per any. Barres: rendiment de cada any natural.")
k3.metric("🎢 Volatilitat", f"{um['Volatilitat anual']:.1%}",
          "anualitzada" if SHORT else f"pitjor any {um['Pitjor any']:+.0%}",
          delta_color="off", delta_arrow="off", border=True, chart_data=spark_vol, chart_type="line",
          help="Com de fort puja i baixa la cartera (anual). Línia: volatilitat dels últims 3 mesos.")
k4.metric("📉 Pitjor caiguda", f"{um['Caiguda màxima']:.1%}", "des del màxim", delta_color="off",
          delta_arrow="off", border=True, chart_data=spark_dd, chart_type="area",
          help="La pèrdua més gran des d'un màxim fins al mínim següent.")

# Podi
st.markdown("#### 🏆 Quina hauria anat millor?")
rank_by = st.segmented_control(
    "Ordenar per", ["💰 Més guanys", "🎯 Millor risc/rendiment", "🛡️ Menys caiguda"],
    default="💰 Més guanys", required=True, label_visibility="collapsed")
col_rank = {"💰 Més guanys": ("Valor final", False), "🎯 Millor risc/rendiment": ("Sharpe", False),
            "🛡️ Menys caiguda": ("Caiguda màxima", False)}[rank_by]
ranked = table.sort_values(col_rank[0], ascending=col_rank[1])
user_pos = list(ranked.index).index(USER) + 1
medals = ["🥇", "🥈", "🥉"]
pc = st.columns(3)
for i, n in enumerate(ranked.index[:3]):
    r = ranked.loc[n]
    diff = r["Valor final"] - um["Valor final"]
    with pc[i].container(border=True):
        st.html(f"<div class='podium'>{medals[i]}</div>")
        st.markdown(f"<div style='text-align:center' class='big'>{vname(n)}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='text-align:center'><b>{money(r['Valor final'], ccy)}</b> · "
                    f"{(r['Rendibilitat total'] if SHORT else r['Rendibilitat anual (CAGR)']):.1%}{' en el període' if SHORT else '/any'} · caiguda {r['Caiguda màxima']:.0%}<br>"
                    f"<span class='muted'>{'és la teva!' if n == USER else f'{diff:+,.0f} {chr(8364) if ccy == "EUR" else "$"} vs la teva'.replace(',', '.')}"
                    f"</span></div>", unsafe_allow_html=True)
st.caption(f"👤 La teva cartera queda **{user_pos}a de {len(ranked)}**. "
           "\\* = calculada coneixent el resultat (a posteriori), no és una predicció.")

# --------------------------------------------------------------------------- #
# Gràfics
# --------------------------------------------------------------------------- #
others = [n for n in series if n != USER]
top3 = [n for n in table.drop(USER).sort_values("Valor final", ascending=False).index[:3]]
st.markdown("#### 📊 Explora els resultats")
show = st.pills("Compara la teva cartera amb", others, selection_mode="multi", default=top3,
                format_func=vname, help="Per defecte, les 3 alternatives que més haurien guanyat.")
show = [USER] + [n for n in others if n in (show or [])]
EUR = "€" if ccy == "EUR" else "$"
vw = {v.name: v.weights for v in variants}
x0, x1 = prices.index[0], prices.index[-1]
EPISODES = [("Crash punt-com", "2000-03-24", "2002-10-09"), ("Crisi financera", "2007-10-09", "2009-03-09"),
            ("COVID-19", "2020-02-19", "2020-03-23"), ("Inflació i pujada de tipus", "2022-01-03", "2022-10-12")]


def chart_title(title: str, how: str) -> None:
    st.markdown(f"##### {title}")
    st.caption(how)


def add_episodes(fig: go.Figure) -> None:
    for txt, a, b in EPISODES:
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        if b < x0 or a > x1:
            continue
        fig.add_vrect(x0=max(a, x0), x1=min(b, x1), fillcolor="#ec4647", opacity=0.07, line_width=0,
                      annotation_text=txt, annotation_position="top left",
                      annotation_font=dict(size=12, color="#c0392b"))


def spread_labels(values: list[float], gap: float) -> list[float]:
    """Separa verticalment les etiquetes perquè no es trepitgin."""
    order = np.argsort(values)
    out = np.array(values, dtype=float)
    for i in range(1, len(order)):
        prev, cur = order[i - 1], order[i]
        if out[cur] - out[prev] < gap:
            out[cur] = out[prev] + gap
    return out.tolist()


tabs = st.tabs(["📈 Evolució", "🧩 Composició", "📉 Caigudes", "📅 Any a any", "🎯 Risc vs rendiment",
                "🔗 Correlacions", "🧮 Indicadors", "✅ Fonts"])

# ---- Evolució ---------------------------------------------------------------
with tabs[0]:
    fin = base.iloc[-1]
    best_alt = max(show[1:], key=lambda n: series[n].iloc[-1]) if len(show) > 1 else None
    extra = ""
    if best_alt and series[best_alt].iloc[-1] > fin:
        extra = f" · amb {VICON.get(best_alt, '✨')} {best_alt} n'hauries tingut {money(series[best_alt].iloc[-1], ccy)}"
    chart_title(f"La teva cartera hauria passat de {money(initial, ccy)} a {money(fin, ccy)}{extra}",
                "Cada línia és quants diners tindries cada dia. La gruixuda lila és la teva; "
                "les zones vermelles són les grans crisis del període.")
    log = st.toggle("Escala logarítmica", value=False,
                    help="Cada marca de l'eix és el doble de l'anterior: va bé per comparar pujades en %.")
    fig = go.Figure()
    add_episodes(fig)
    fig.add_hline(y=initial, line_dash="dot", line_color="#888", opacity=0.8,
                  annotation_text="inversió inicial", annotation_position="bottom right",
                  annotation_font=dict(size=12, color="#888"))
    for n in show[::-1]:
        me = n == USER
        s = series[n]
        fig.add_scatter(x=s.index, y=s.values, name=vname(n), mode="lines",
                        line=dict(color=color[n], width=4 if me else 2), opacity=1 if me else 0.8,
                        hovertemplate="%{y:,.0f} " + EUR)
    ends = [series[n].iloc[-1] for n in show]
    ys = np.log10(ends) if log else np.array(ends)
    span = (np.log10(max(ends + [initial])) - np.log10(min(ends + [initial]))) if log else \
        (max(ends + [initial]) - min(min(ends), initial))
    pos = spread_labels(list(ys), span * 0.07 if span > 0 else 1)
    for n, yv, v in zip(show, pos, ends):
        fig.add_annotation(x=x1, y=yv, xref="x", yref="y", xanchor="left", showarrow=False, xshift=8,
                           text=f"<b>{money(v, ccy)}</b> {VICON.get(n, '✨')}",
                           font=dict(size=13 if n == USER else 12, color=color[n]))
    fig.update_layout(height=520, showlegend=True, margin=dict(r=130),
                      legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom", traceorder="reversed"))
    fig.update_yaxes(title=f"Valor ({EUR})", tickformat=",.0f", ticksuffix=f" {EUR}")
    if log:
        fig.update_yaxes(type="log", tick0=np.log10(initial), dtick=np.log10(2))
    st.plotly_chart(fig, width="stretch")

# ---- Composició --------------------------------------------------------------
with tabs[1]:
    chart_title("Què canvia a cada alternativa?",
                "Cada barra és una cartera repartida al 100 %. A la dreta, quants diners tindries avui.")
    fig = go.Figure()
    vs = show[::-1]
    vw = {v.name: v.weights for v in variants}
    for k in prices.columns:
        vals = [vw[n].get(k, 0) for n in vs]
        if not any(vals):
            continue
        fig.add_bar(y=[vname(n) for n in vs], x=vals, name=label(k) if k in catalog else names[k],
                    orientation="h", marker=dict(color=asset_color.get(k, "#8d8d8d"), line=dict(width=1, color="white")),
                    text=[f"{x:.0%}" if x >= 0.06 else "" for x in vals], textposition="inside",
                    insidetextanchor="middle", textfont=dict(color="white", size=13),
                    hovertemplate="%{x:.1%}<extra>" + names[k] + "</extra>")
    for n in vs:
        fig.add_annotation(x=1, xref="paper", y=vname(n), xanchor="left", xshift=8, showarrow=False,
                           text=f"<b>{money(series[n].iloc[-1], ccy)}</b>",
                           font=dict(size=13, color=color[n]))
    fig.update_layout(barmode="stack", height=110 + 56 * len(vs), hovermode="closest", bargap=0.3,
                      margin=dict(r=110), legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom",
                                                       traceorder="normal"))
    fig.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch")

# ---- Caigudes ----------------------------------------------------------------
with tabs[2]:
    dd_user = P.drawdown(base)
    trough = dd_user.idxmin()
    peak = dd_user.loc[:trough][dd_user.loc[:trough] >= 0].index[-1]
    after = dd_user.loc[trough:]
    rec = after[after >= 0].index[0] if (after >= 0).any() else None
    months = lambda a, b: max(1, round((b - a).days / 30.44))  # noqa: E731
    rec_txt = (f"va trigar {months(trough, rec)} mesos a recuperar-se" if rec is not None
               else "encara no s'ha recuperat del tot")
    chart_title(f"En el pitjor moment, la teva cartera va arribar a perdre un {-dd_user.min():.0%}",
                f"Mesura quant perdies respecte al màxim anterior. Va caure del {peak:%d/%m/%Y} al "
                f"{trough:%d/%m/%Y} i {rec_txt}. Com més petita la zona vermella, més tranquil·la la inversió.")
    comp = st.segmented_control("Compara amb", show[1:] or ["—"], default=(show[1:] or ["—"])[0],
                                format_func=lambda n: vname(n) if n in series else n, key="dd_cmp")
    fig = go.Figure()
    add_episodes(fig)
    if comp in series:
        dd_c = P.drawdown(series[comp])
        fig.add_scatter(x=dd_c.index, y=dd_c.values, name=vname(comp), mode="lines",
                        line=dict(color=color[comp], width=2), hovertemplate="%{y:.1%}")
    fig.add_scatter(x=dd_user.index, y=dd_user.values, name=vname(USER), mode="lines", fill="tozeroy",
                    line=dict(color=color[USER], width=2.5), fillcolor="rgba(236,70,71,0.18)",
                    hovertemplate="%{y:.1%}")
    fig.add_annotation(x=trough, y=dd_user.min(), text=f"Pitjor moment: <b>{dd_user.min():.0%}</b><br>{trough:%m/%Y}",
                       showarrow=True, arrowhead=2, ax=50, ay=30, font=dict(size=13, color="#c0392b"),
                       bgcolor="rgba(255,255,255,0.85)")
    fig.update_layout(height=420, legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom"))
    fig.update_yaxes(tickformat=".0%", title="Pèrdua des del màxim")
    st.plotly_chart(fig, width="stretch")
    # Resum: pitjor caiguda de cada cartera
    dds = table.loc[show, "Caiguda màxima"].sort_values()
    fig = go.Figure(go.Bar(y=[vname(n) for n in dds.index], x=dds.values, orientation="h",
                           marker_color=[color[n] for n in dds.index], text=[f"{v:.0%}" for v in dds.values],
                           textposition="outside", hovertemplate="%{x:.1%}<extra></extra>"))
    fig.update_layout(height=80 + 42 * len(dds), hovermode="closest", showlegend=False,
                      title=dict(text="Pitjor caiguda de cada cartera", font=dict(size=15)),
                      margin=dict(t=40))
    fig.update_xaxes(tickformat=".0%", range=[dds.min() * 1.25, 0], showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch")

# ---- Any a any ---------------------------------------------------------------
with tabs[3]:
    yr = {}
    for n in show:
        s = series[n]
        y = pd.concat([s.iloc[:1], s.resample("YE").last()]).pct_change().dropna()
        yr[n] = pd.Series(y.values, index=[d.year for d in y.index])
    ydf = pd.DataFrame(yr).T
    cols_lbl = [f"{c}*" if c in (x0.year, x1.year) and not ((c == x0.year and x0.day_of_year < 8) or
                                                            (c == x1.year and x1.month == 12 and x1.day > 24))
                else str(c) for c in ydf.columns]
    pos_years = int((ydf.loc[USER] > 0).sum())
    chart_title(f"La teva cartera va guanyar {pos_years} de {ydf.shape[1]} anys",
                "Cada casella és el resultat d'un any: 🟩 verd = va guanyar, 🟥 vermell = va perdre. "
                "* = any incomplet.")
    lim = float(np.nanpercentile(np.abs(ydf.values), 95)) or 0.1
    fig = go.Figure(go.Heatmap(
        z=ydf.values, x=cols_lbl, y=[vname(n) for n in ydf.index], zmin=-lim, zmax=lim, zmid=0,
        colorscale=[[0, "#d64545"], [0.5, "#f7f7f7"], [1, "#2a9d55"]], showscale=False,
        text=[[f"{v:+.0%}" if pd.notna(v) else "" for v in row] for row in ydf.values],
        texttemplate="%{text}", textfont=dict(size=13), xgap=3, ygap=3,
        hovertemplate="%{y} · %{x}: %{z:.1%}<extra></extra>"))
    fig.update_layout(height=90 + 52 * len(ydf), hovermode="closest")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top", showgrid=False, type="category")
    st.plotly_chart(fig, width="stretch")

# ---- Risc vs rendiment -------------------------------------------------------
with tabs[4]:
    r_u = prices[[c for c in universe if c in prices.columns]].pct_change().dropna()
    ppy = P.periods_per_year(prices.index)
    chart_title("Quin risc vas prendre per cada euro guanyat?",
                "Cap a la dreta = més sotracs; cap amunt = més rendiment. "
                "El millor lloc és a dalt a l'esquerra. Els punts grisos són altres combinacions possibles.")
    fig = go.Figure()
    if r_u.shape[1] > 1:
        rp = P.random_portfolios(r_u, n=5000, rf=rf)
        fig.add_scatter(x=rp["vol"], y=rp["ret"], mode="markers", name="Altres combinacions",
                        marker=dict(size=4, color="rgba(140,140,160,0.18)"), hoverinfo="skip", showlegend=False)
    # mateix càlcul que el núvol de punts (pesos fixos sobre rendiments diaris) perquè siguin comparables
    r_all = prices.pct_change().dropna()
    mu_all, cov_all = r_all.mean() * ppy, r_all.cov() * ppy
    pts = {}
    for n in show:
        w = pd.Series(vw[n]).reindex(r_all.columns).fillna(0)
        pts[n] = (float(np.sqrt(w @ cov_all @ w)), float(w @ mu_all))
    for n in show[::-1]:
        xv, yv = pts[n]
        me = n == USER
        fig.add_scatter(x=[xv], y=[yv], mode="markers", name=vname(n), showlegend=False,
                        marker=dict(size=24 if me else 15, color=color[n], line=dict(width=2.5, color="white")),
                        hovertemplate=f"{n}<br>Risc (volatilitat): %{{x:.1%}}<br>Rendiment mitjà: %{{y:.1%}}<extra></extra>")
    # etiquetes amb fletxa, repartides amunt i avall perquè no es trepitgin
    offsets = [(70, -45), (70, 45), (-80, -40), (-80, 45), (110, -80), (110, 80), (-120, -80), (-120, 80), (0, -95)]
    for i, n in enumerate(sorted(pts, key=lambda k: pts[k][1], reverse=True)):
        ax, ay = offsets[i % len(offsets)]
        fig.add_annotation(x=pts[n][0], y=pts[n][1], ax=ax, ay=ay, showarrow=True, arrowhead=0,
                           arrowcolor=color[n], arrowwidth=1.5, standoff=8,
                           text=f"<b>{vname(n)}</b>" if n == USER else vname(n),
                           font=dict(size=14 if n == USER else 12, color=color[n]),
                           bgcolor="rgba(255,255,255,0.85)", borderpad=2)
    fig.add_annotation(xref="paper", yref="paper", x=0.01, y=0.99, showarrow=False, xanchor="left",
                       text="😊 Menys risc, més rendiment", font=dict(size=13, color="#2a9d55"))
    fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.01, showarrow=False, xanchor="right",
                       text="😬 Més risc, menys rendiment", font=dict(size=13, color="#d64545"))
    fig.update_layout(height=520, hovermode="closest", margin=dict(r=40))
    fig.update_xaxes(title="Risc: com de fort puja i baixa (volatilitat anual) →", tickformat=".0%",
                     showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title="Rendiment mitjà anual →", tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

# ---- Correlacions ------------------------------------------------------------
with tabs[5]:
    cc = [c for c in prices.columns if c != "CASH"]
    if len(cc) > 1:
        corr = P.correlation(prices[cc])
        short = [f"{ICON.get(c, '📌')} {names[c].split(' (')[0]}" for c in corr.columns]
        z = corr.values.copy()
        z[np.triu_indices_from(z)] = np.nan
        tri = corr.where(~np.triu(np.ones(corr.shape, dtype=bool)))
        pair = tri.stack().idxmin() if tri.stack().size else None
        best = (f"Els que menys es mouen junts: {names[pair[0]]} i {names[pair[1]]} "
                f"({tri.stack().min():.2f}).".replace(".", ",", 1) if pair else "")
        chart_title("Quins actius es mouen junts?",
                    "1 = pugen i baixen alhora · 0 = no tenen relació · −1 = fan el contrari. "
                    "Combinar actius poc relacionats (blau) redueix el risc. " + best)
        fig = go.Figure(go.Heatmap(
            z=z[1:, :-1], x=short[:-1], y=short[1:], zmin=-1, zmax=1, zmid=0,
            colorscale=[[0, "#257de0"], [0.5, "#f7f7f7"], [1, "#d64545"]], showscale=False, xgap=3, ygap=3,
            text=[[f"{v:.2f}".replace(".", ",") if pd.notna(v) else "" for v in row] for row in z[1:, :-1]],
            texttemplate="%{text}", textfont=dict(size=14),
            hovertemplate="%{y} i %{x}: %{z:.2f}<extra></extra>"))
        fig.update_layout(height=120 + 60 * (len(cc) - 1), hovermode="closest")
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=False, autorange="reversed")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Calen almenys dos actius.")

with tabs[6]:
    PCT_COLS = ["Rendibilitat total", "Rendibilitat anual (CAGR)", "Volatilitat anual", "Caiguda màxima",
                "VaR 95% diari", "CVaR 95% diari", "Millor any", "Pitjor any",
                "Supera la teva (finestres d'1 any)"]
    t = table.drop(columns="hindsight")
    t.index = [vname(n) for n in t.index]
    fmt = {c: "{:.1%}" for c in PCT_COLS}
    fmt.update({"Valor final": "{:,.0f}", "Sharpe": "{:.2f}", "Sortino": "{:.2f}", "Calmar": "{:.2f}"})
    st.dataframe(t.style.format(fmt, na_rep="—"), width="stretch")
    with st.popover("ℹ️ Què vol dir cada indicador?"):
        st.markdown("""
- **CAGR**: creixement anual mitjà compost.
- **Volatilitat**: desviació típica anualitzada dels rendiments diaris.
- **Sharpe / Sortino**: rendiment per unitat de risc (Sortino només compta el risc a la baixa).
- **Calmar**: CAGR / caiguda màxima.
- **VaR / CVaR 95 %**: pèrdua diària que només se supera el 5 % dels dies / pèrdua mitjana d'aquests dies.
- **Supera la teva**: % de períodes d'un any en què la variant guanya la teva cartera.
""")
    for v in variants:
        if v.note:
            st.caption(f"{VICON.get(v.name, '✨')} **{v.name}**: {v.note}")

with tabs[7]:
    icon = {"coincideix": "✅", "diferències petites": "🟡", "revisar": "🔴"}
    chk = pd.DataFrame(md.checks)
    if not chk.empty:
        ccols = st.columns(min(len(chk), 4))
        for i, r in chk.iterrows():
            with ccols[i % len(ccols)].container(border=True):
                st.markdown(f"**{icon.get(r['status'], '⚪')} {r['Actiu']}**")
                if pd.notna(r.get("median")):
                    src = " ".join(w for w in str(r["Font de contrast"]).split() if ":" not in w and "/" not in w)
                    st.caption(f"{src}\n\nDif. mediana {r['median']:.2%} · "
                               f"màx. {r['max']:.2%}")
                else:
                    st.caption(r["status"])
    with st.expander("📋 Detall de les sèries i del contrast"):
        st.dataframe(md.sources, width="stretch", hide_index=True)
        if not chk.empty:
            d = chk.copy()
            for c in ("median", "max"):
                if c in d:
                    d[c] = d[c].map(lambda x: f"{x:.2%}" if pd.notna(x) else "—")
            st.dataframe(d.rename(columns={"status": "Resultat", "n": "Mesos", "median": "Dif. mediana",
                                           "max": "Dif. màxima", "max_month": "Mes amb més dif.",
                                           "from": "Des de", "to": "Fins a", "error": "Error"}),
                         width="stretch", hide_index=True)
        st.caption("Petites diferències són normals: cada font tanca a una hora diferent (la cripto cotitza "
                   "24 h) i l'or del Banc Mundial és una mitjana mensual del preu al comptat.")
    st.download_button("⬇️ Descarregar preus (CSV)", prices.to_csv().encode(),
                       file_name=f"preus_{ccy}_{prices.index[0].date()}_{prices.index[-1].date()}.csv",
                       mime="text/csv")

# --------------------------------------------------------------------------- #
# Peu
# --------------------------------------------------------------------------- #
st.divider()
f1, f2 = st.columns([5, 1], vertical_alignment="center")
f1.caption("⚠️ Eina educativa, **no és assessorament financer**. Rendiments passats no garanteixen "
           "rendiments futurs. Sense comissions, impostos ni dividends dels índexs. · 📡 Dades: Yahoo Finance, "
           "contrastades amb FRED (Fed), Banc d'Espanya, BCE i Banc Mundial.")
with f2.popover("ℹ️ Com es calcula", width="stretch"):
    st.markdown(f"""
- **Preus**: tancament diari de Yahoo Finance. Els actius en USD es passen a {ccy} amb el tipus de canvi
  oficial de la Fed (FRED DEXUSEU).
- **Calendari**: dies feiners; el cap de setmana de la cripto s'acumula al dilluns. El període comença quan
  *tots* els actius tenen dades.
- **Simulació**: s'inverteix tot el primer dia i, si hi ha rebalanceig, es tornen a ajustar els pesos al final
  de cada període.
- **Índexs** (S&P 500, IBEX 35, Nasdaq 100, Euro Stoxx 50): sense dividends. Els ETF (URTH, IEF) sí que els
  inclouen.
- **Carteres amb \\***: optimitzades amb dades del mateix període. Mostren el millor possible, no una predicció.
""")

"""CarteraLab: crea carteres amb productes reals, compara-les amb dades històriques reals i treu conclusions.

Executa:  streamlit run app.py
Pas a pas: 1 Perfil → 2 Cartera → 3 Resultats → 4 Conclusions → 5 Les meves carteres.
"""
from __future__ import annotations

import base64
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

import importlib

from core import costs as C
from core import data as D
from core import portfolio as P
from core import products as PR
from core import storage as S
from core import subscribers as SUB

# Quan s'actualitza el codi al núvol, Streamlit només recarrega app.py: forcem que també recarregui core/
for _m in (D, PR, C, P, S, SUB):
    importlib.reload(_m)

APP_NAME = "CarteraLab"
APP_TAGLINE = "Crea la teva cartera amb productes reals i aprèn per què guanya o perd"
ASSETS = Path(__file__).parent / "assets"
LOGO_SVG = ASSETS / "logo.svg"
LOGO_PNG = ASSETS / "logo.png"
LOGO_ICON = LOGO_PNG if LOGO_PNG.exists() else LOGO_SVG  # al núvol només hi ha l'SVG

st.set_page_config(page_title=f"{APP_NAME} · Simulador de carteres d'inversió amb dades reals",
                   page_icon=str(LOGO_ICON), layout="wide", initial_sidebar_state="auto")

# --------------------------------------------------------------------------- #
# Estil
# --------------------------------------------------------------------------- #
# Colors a l'estil de TradingView (tema fosc)
UP, DOWN, BLUE, TEXT, MUTED, BORDER, CARD = "#22ab94", "#f23645", "#2962ff", "#d1d4dc", "#787b86", "#2a2e39", "#131722"
PALETTE = ["#2962ff", "#ff9800", "#22ab94", "#f7c948", "#e040fb", "#00bcd4", "#9598a1", "#f23645"]
ASSET_COLORS = ["#2962ff", "#ff9800", "#22ab94", "#f7c948", "#e040fb", "#00bcd4", "#7e57c2",
                "#f23645", "#26c6da", "#9598a1", "#b07d48", "#5c6bc0", "#66bb6a"]
GRID = "rgba(255,255,255,0.06)"
USER = "La teva cartera"
MINE = "La meva variant"
EUR = "€"

VCOLOR = {USER: "#2962ff", "Sense cripto": "#9598a1", "10% en cripto": "#66bb6a",
          "20% en cripto": "#ff9800", "Equiponderada": "#e040fb", "Paritat de risc": "#00bcd4",
          "Mínima volatilitat": "#22ab94", "Màxim Sharpe": "#f7c948", MINE: "#f23645"}

# Plantilles amb productes reals (el % es pot canviar després)
TEMPLATES = {
    "Exemple": {"SXR8": 50, "LYXIB": 20, "BTC": 10, "ETH": 5, "IGLN": 15},
    "Conservadora": {"IEGA": 50, "EUNL": 20, "IGLN": 15, "CASH": 15},
    "Equilibrada": {"SXR8": 30, "EUN2": 20, "IEGA": 30, "IGLN": 20},
    "Agressiva": {"SXRV": 40, "SXR8": 30, "LYXIB": 10, "BTC": 15, "ETH": 5},
    "Cripto 20 %": {"SXR8": 40, "LYXIB": 20, "IGLN": 20, "BTC": 15, "ETH": 5},
    "Fons indexats": {"F_VGLOBAL": 70, "F_VEM": 10, "F_VEGOV": 20},
}
PROFILE_TEMPLATE = {"Conservador": "Conservadora", "Moderat": "Equilibrada", "Agressiu": "Agressiva"}
STEPS = ["1 · Perfil", "2 · Cartera", "3 · Resultats", "4 · Conclusions", "5 · Les meves carteres"]
REB = {"Mai": None, "Mensual": "M", "Trimestral": "Q", "Anual": "Y"}

st.html("""<style>
.block-container {padding-top: 3.6rem; max-width: 1500px;}
[data-testid="stMetricValue"] {font-size: 1.9rem; font-weight: 600; letter-spacing: -.02em;}
[data-testid="stMetric"] {background: #0b0d12;}
h1, h2, h3, h4, h5 {letter-spacing: -.01em; font-weight: 600 !important;}
.topbar img {width: 46px; height: 46px; display: block;}
.podium {text-align: center; font-size: 1.05rem; font-weight: 700; color: #8aa2ff; letter-spacing: .04em;
         margin: 0 auto .3rem; width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center;
         border: 1.5px solid #2962ff; background: rgba(41,98,255,.12);}
.eyebrow-sm {color: #6f8cff; font-size: .72rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase;}
.big {font-size: 1.35rem; font-weight: 600;}
.muted {color: #787b86; font-size: .9rem;}
.prod {font-size: .85rem; color: #787b86; margin-top: -.6rem;}
/* Watchlist a la dreta, com a TradingView */
[data-testid="stAppViewContainer"] {flex-direction: row-reverse;}
[data-testid="stSidebar"] {border-left: 1px solid #2a2e39; border-right: none; background: #000;}
[data-testid="stSidebar"][data-collapsed="true"] {display: none;}
@media (min-width: 768px) {
  [data-testid="stSidebar"][data-collapsed="false"] {width: 380px !important; min-width: 380px !important;
                                                   max-width: 380px !important;}
}
@media (max-width: 767px) {
  .wl-row {grid-template-columns: minmax(0, 1fr) 40px 72px 58px; gap: .3rem; font-size: .8rem;}
}
@media (max-width: 640px) {
  .block-container {padding-top: 3rem; padding-left: 1rem; padding-right: 1rem;}
  .hero h1 {font-size: 1.6rem !important;} .hero-chips {gap: .4rem;}
  .hero {padding: 1.2rem 1.1rem;}
  .wl-row {grid-template-columns: minmax(0, 1fr) 40px 72px 58px; gap: .3rem; font-size: .8rem;}
}
/* Barra de passos (indicador de progrés) */
.st-key-step_w [role="radiogroup"] {counter-reset: stp; display: flex; gap: 0 !important; background: none !important;
                                    border: none !important; box-shadow: none !important; overflow: visible !important;}
.st-key-step_w button {flex: 1 1 0; position: relative; counter-increment: stp; display: flex !important;
                       flex-direction: column; align-items: center; gap: .4rem; min-height: 0 !important; height: auto !important;
                       overflow: visible !important;
                       padding: .25rem .2rem !important; background: transparent !important; border: none !important;
                       border-radius: 0 !important; box-shadow: none !important; outline: none !important;}
.st-key-step_w button::before {content: counter(stp); width: 32px; height: 32px; border-radius: 50%; display: grid;
                               place-items: center; border: 1.5px solid #363a45; background: #0b0e15; color: #787b86;
                               font-weight: 600; font-size: .85rem; position: relative; z-index: 1;
                               transition: all .2s ease;}
.st-key-step_w button::after {content: ""; position: absolute; top: calc(.25rem + 16px); height: 2px;
                              left: calc(50% + 22px); right: calc(-50% + 22px); background: #2a2e39; border-radius: 2px;}
.st-key-step_w button:last-child::after {display: none;}
.st-key-step_w button > div, .st-key-step_w button span {height: auto !important; overflow: visible !important;}
.st-key-step_w button p {color: #787b86 !important; font-size: .86rem; font-weight: 500; white-space: nowrap; margin: 0;}
.st-key-step_w button:hover::before {border-color: #6f8cff; color: #d1d4dc;}
.st-key-step_w button:hover p {color: #d1d4dc !important;}
.st-key-step_w button[data-selected="true"]::before {background: #2962ff; border-color: #2962ff; color: #fff;
                                                     box-shadow: 0 0 0 5px rgba(41,98,255,.18);}
.st-key-step_w button[data-selected="true"] p {color: #fff !important; font-weight: 600;}
.st-key-step_w button:has(~ button[data-selected="true"])::before {content: "✓"; background: rgba(41,98,255,.14);
                                                                    border-color: #2962ff; color: #8aa2ff;}
.st-key-step_w button:has(~ button[data-selected="true"])::after {background: #2962ff;}
.st-key-step_w button:has(~ button[data-selected="true"]) p {color: #b2b5be !important;}
@media (max-width: 640px) {
  .st-key-step_w button {min-width: 0 !important;}
  .st-key-step_w button:not([data-selected="true"]) p {display: none;}
  .st-key-step_w button p {font-size: .78rem;}
}
/* Portada */
.hero {padding: 1.6rem 1.8rem; margin: .2rem 0 1.4rem; border: 1px solid #2a2e39; border-radius: 18px;
       background: radial-gradient(1200px 300px at 0% 0%, rgba(41,98,255,.20), transparent 60%),
                   linear-gradient(180deg, #0b0e15, #05070b);}
.hero .eyebrow {color: #6f8cff; font-size: .78rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase;}
.hero h1 {font-size: 2.15rem; line-height: 1.15; margin: .35rem 0 .5rem; padding: 0; color: #f2f3f5;
          font-weight: 700 !important; letter-spacing: -.02em;}
.hero p {color: #9aa0ad; font-size: 1.02rem; max-width: 760px; margin: 0 0 1rem;}
.hero-chips {display: flex; flex-wrap: wrap; gap: .6rem;}
.hero-src {margin: .9rem 0 0 !important; font-size: .82rem !important; color: #787b86 !important; line-height: 1.5;}
.hero-src b {color: #b2b5be;}
.hero-chip {display: inline-block; padding: .45rem .8rem; border-radius: 999px;
            background: rgba(255,255,255,.04); border: 1px solid #2a2e39; color: #d1d4dc; font-size: .86rem;}
.hero-chip b {color: #fff;}
.hero-chip::before {content: ""; display: inline-block; width: 6px; height: 6px; border-radius: 50%;
                    background: #2962ff; margin-right: .5rem; vertical-align: middle;}
.hero-steps {display: flex; flex-wrap: wrap; gap: 1.4rem; margin-top: 1.1rem; color: #787b86; font-size: .85rem;}
.hero-steps span b {color: #d1d4dc; margin-right: .3rem;}
/* Peu de pàgina */
.foot {margin-top: 2.2rem; padding-top: 1.1rem; border-top: 1px solid #2a2e39; color: #6b7080; font-size: .78rem;
       line-height: 1.55;}
.foot b {color: #9aa0ad;}
[data-testid="stSidebar"] [data-testid="stDataFrame"] {font-size: .85rem;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top: .5rem;}
.wl-title {font-size: 1.05rem; font-weight: 600; color: #d1d4dc; margin: .2rem 0 .3rem;}
.wl-head {font-size: .72rem; color: #787b86; letter-spacing: .08em; text-transform: uppercase;
          margin: 1rem 0 .25rem; padding-bottom: .3rem; border-bottom: 1px solid #2a2e39;}
.wl-row {display: grid; grid-template-columns: minmax(0, 1fr) 56px 78px 64px; align-items: center; gap: .4rem;
         padding: .42rem .35rem; border-radius: 6px; font-size: .86rem; color: #d1d4dc;}
.wl-row:hover {background: #131722;}
.wl-name {overflow: hidden; white-space: nowrap; text-overflow: ellipsis; line-height: 1.15;}
.wl-name small {display: block; color: #787b86; font-size: .7rem;}
.wl-last {text-align: right; font-variant-numeric: tabular-nums;}
.wl-chg {text-align: right; font-variant-numeric: tabular-nums; font-size: .8rem; font-weight: 600;
         padding: .15rem .35rem; border-radius: 4px;}
.wl-chg.up {background: rgba(34,171,148,.14);} .wl-chg.down {background: rgba(242,54,69,.14);}
.wl-foot {color: #787b86; font-size: .72rem; margin-top: .6rem;}
.wl-price {font-size: 2rem; font-weight: 600; letter-spacing: -.02em; line-height: 1.1;}
.up {color: #22ab94;} .down {color: #f23645;}
</style>""")

pio.templates["carteralab"] = go.layout.Template(layout=dict(
    font=dict(size=14, color=TEXT), separators=",.", hovermode="x unified",
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=20, t=30, b=10),
    hoverlabel=dict(bgcolor=CARD, font_size=13, font_color=TEXT, bordercolor=BORDER),
    xaxis=dict(showgrid=False, showline=False, zeroline=False, hoverformat="%d/%m/%Y", ticks="",
               tickfont=dict(color=MUTED)),
    yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, showline=False, tickfont=dict(color=MUTED)),
    legend=dict(font=dict(size=13, color=TEXT), bgcolor="rgba(0,0,0,0)"),
    colorway=PALETTE))
pio.templates.default = "plotly_dark+carteralab"

MESOS = ["gen.", "febr.", "març", "abr.", "maig", "juny", "jul.", "ag.", "set.", "oct.", "nov.", "des."]


def mes(d: pd.Timestamp) -> str:
    return f"{MESOS[d.month - 1]} {d.year}"


def money(x: float) -> str:
    return f"{x:,.0f} €".replace(",", ".")


def money2(x: float) -> str:
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def pct(x: float, d: int = 1, sign: bool = False) -> str:
    return f"{x:{'+' if sign else ''}.{d}%}".replace(".", ",")


ss = st.session_state

PROFILE_FIELDS = ("name", "horizon", "reaction", "goal", "experience")


def profile_complete(pr: dict) -> bool:
    """El pas 1 és obligatori: nom i les quatre preguntes."""
    return all(str(pr.get(k) or "").strip() for k in PROFILE_FIELDS)

# --------------------------------------------------------------------------- #
# Estat
# --------------------------------------------------------------------------- #
if "store" not in ss:
    ss.store = S.load()
    ss.profile = {"name": "", "horizon": None, "reaction": None, "goal": None, "experience": None,
                  "broker": "myinvestor", "initial": 10_000, "rebalance": "Anual", "rf": 2.0,
                  "crypto_pct": 0.0, **ss.store.get("profile", {})}
    ss.port = {}
    ss.custom = {}           # productes afegits amb el cercador (acció, ETF, fons de Yahoo)
    ss.lock100 = True
    ss.step = STEPS[0]
    ss.period = "Tot"
    ss.opt_all = False
    ss.variant = {}          # «La meva variant»
    ss.profile_saved = profile_complete(ss.profile) and bool(ss.store.get("profile"))


def all_products() -> dict:
    return {**PR.PRODUCTS, **ss.custom}


def prod(pid: str) -> dict:
    return all_products()[pid]


def label(pid: str) -> str:
    return prod(pid)['name']

# --------------------------------------------------------------------------- #
# Composició per producte i recomanacions
# --------------------------------------------------------------------------- #
RISK_LIMITS = {  # orientatiu: el que sol encaixar en cada perfil
    "Conservador": {"rf_min": 0.50, "eq_max": 0.40, "crypto_max": 0.00, "stock_max": 0.05},
    "Moderat": {"rf_min": 0.20, "eq_max": 0.70, "crypto_max": 0.05, "stock_max": 0.10},
    "Agressiu": {"rf_min": 0.00, "eq_max": 1.00, "crypto_max": 0.25, "stock_max": 0.15},
}


def product_breakdown(weights, prices, initial, allp, rf, short_period, names) -> list[dict]:
    rows = []
    for k, w in sorted(P.normalize(weights).items(), key=lambda kv: -kv[1]):
        s_k = prices[k].dropna()
        if len(s_k) < 2:
            continue
        m = P.metrics(s_k, rf)
        put = initial * w
        fin = put * s_k.iloc[-1] / s_k.iloc[0]
        rows.append({"Producte": names.get(k, k), "Tipus": allp[k]["cat"], "Pes": w, "Hi poses": put,
                     "Valor final": fin, "Guany o pèrdua": fin - put,
                     ("Rendibilitat del període" if short_period else "Rendibilitat anual"):
                         m["Rendibilitat total"] if short_period else m["Rendibilitat anual (CAGR)"],
                     "Volatilitat": m["Volatilitat anual"], "Pitjor caiguda": m["Caiguda màxima"],
                     "TER": (allp[k].get("ter") or 0) / 100})
    return rows


def recommendations(weights, prices, allp, risk, broker, table, initial, rebalance, crypto_fee) -> list[tuple]:
    """Idees de millora segons el perfil de risc i les dades del període: (icona, títol, text)."""
    lim = RISK_LIMITS.get(risk, RISK_LIMITS["Moderat"])
    wn = P.normalize(weights)
    typ = {}
    for k, w in wn.items():
        t = PR.CAT_TYPE.get(allp[k]["cat"], "renda variable")
        typ[t] = typ.get(t, 0) + w
    safe, eq, cr = typ.get("bons", 0) + typ.get("efectiu", 0), typ.get("renda variable", 0), typ.get("cripto", 0)
    um = table.loc[USER]
    out = []
    warn, idea, money_i = ":orange[:material/warning:]", ":blue[:material/lightbulb:]", ":green[:material/savings:]"
    # 1. Cripto
    if cr > lim["crypto_max"] + 1e-9:
        alt = "Sense cripto" if lim["crypto_max"] == 0 or "10 % cripto" not in table.index else "10 % cripto"
        extra = ""
        if alt in table.index:
            a = table.loc[alt]
            extra = (f" En aquest període, la versió «{alt}» hauria acabat amb {money(a['Valor final'])} i una pitjor "
                     f"caiguda del {pct(a['Caiguda màxima'], 0)} (la teva: {money(um['Valor final'])} i "
                     f"{pct(um['Caiguda màxima'], 0)}).")
        out.append((warn, "Massa cripto per al teu perfil",
                    f"Tens un {pct(cr, 0)} en cripto i per a un perfil {risk.lower()} se sol recomanar com a màxim un "
                    f"{pct(lim['crypto_max'], 0)}.{extra}"))
    # 2. Renda fixa i renda variable
    if safe < lim["rf_min"] - 1e-9:
        out.append((warn, "Poca renda fixa per al teu perfil",
                    f"Només tens un {pct(safe, 0)} en bons o efectiu; per a un perfil {risk.lower()} se sol tenir "
                    f"almenys un {pct(lim['rf_min'], 0)}. Un fons de bons globals com "
                    f"**{PR.PRODUCTS['AGGH']['name']}** redueix les caigudes."))
    if eq > lim["eq_max"] + 1e-9:
        out.append((warn, "Massa renda variable per al teu perfil",
                    f"Tens un {pct(eq, 0)} en accions i ETF de borsa; per a un perfil {risk.lower()} se sol tenir com a "
                    f"màxim un {pct(lim['eq_max'], 0)}. La teva pitjor caiguda va ser del {pct(um['Caiguda màxima'], 0)}."))
    # 3. Concentració
    for k, w in wn.items():
        p = allp[k]
        if p.get("kind") == "Acció" and w > lim["stock_max"] + 1e-9:
            out.append((warn, f"Molt pes en una sola empresa: {p['name']}",
                        f"Té un {pct(w, 0)} de la cartera. Si a aquesta empresa li va malament, arrossega tota la "
                        f"cartera; per a un perfil {risk.lower()} se sol posar com a màxim un {pct(lim['stock_max'], 0)} "
                        "en una sola acció."))
        elif w > 0.6 and p.get("zone") not in ("Món", "Efectiu") and p.get("cat") not in ("Renda fixa",):
            out.append((idea, f"Gairebé tot en un sol producte: {p['name']}",
                        f"Té un {pct(w, 0)} de la cartera. Un ETF de Món (p. ex. **{PR.PRODUCTS['VWCE']['name']}**) "
                        "reparteix el risc entre milers d'empreses de tots els països."))
    eq_zones = {allp[k].get("zone") for k in wn if PR.CAT_TYPE.get(allp[k]["cat"]) == "renda variable"}
    if eq > 0.3 and len(eq_zones) == 1 and "Món" not in eq_zones:
        out.append((idea, "Tota la borsa en una sola zona",
                    f"Tota la renda variable és a «{next(iter(eq_zones))}». Afegir-hi una part de Món o d'Europa "
                    "diversifica per països i monedes."))
    # 4. Productes més barats que segueixen la mateixa zona
    for k, w in wn.items():
        p = allp[k]
        if p.get("ter") is None or p.get("kind") not in ("ETF", "Fons indexat"):
            continue
        cands = [(q["ter"], j) for j, q in PR.PRODUCTS.items() if j != k and q.get("zone") == p.get("zone")
                 and q.get("ter") is not None and q.get("kind") in ("ETF", "Fons indexat")
                 and q["ter"] <= p["ter"] - 0.05]
        if cands:
            ter_alt, j = min(cands)
            save = (p["ter"] - ter_alt) / 100 * initial * w
            out.append((money_i, f"Hi ha un producte més barat per a «{p.get('zone')}»",
                        f"**{p['name']}** cobra un TER del {num(p['ter'])} % l'any. **{PR.PRODUCTS[j]['name']}** "
                        f"segueix la mateixa zona amb un {num(ter_alt)} %: uns {money2(save)} menys cada any amb el "
                        "teu import (i més com més anys)."))
    # 5. Bròker més barat
    my_cost = um["Comissions (€)"]
    best = None
    for bk, b in C.BROKERS.items():
        if bk in ("none", broker.key):
            continue
        _, c_b = P.simulate(prices, weights, rebalance, initial, b, allp, crypto_fee)
        tot = sum(c_b.values())
        if best is None or tot < best[1]:
            best = (b.name, tot)
    if best and my_cost - best[1] > max(20, 0.15 * my_cost):
        out.append((money_i, f"Amb {best[0]} pagaries menys comissions",
                    f"Amb {broker.name} pagues {money2(my_cost)} en comissions en aquest període; amb {best[0]} "
                    f"serien {money2(best[1])}. Ho pots comparar a la pestanya Comissions."))
    # 6. Repartiment
    if "Paritat de risc" in table.index and len(wn) > 1:
        rp = table.loc["Paritat de risc"]
        if rp["Sharpe"] > um["Sharpe"] + 0.1 and rp["Caiguda màxima"] > um["Caiguda màxima"]:
            out.append((idea, "Amb els mateixos productes, un altre repartiment",
                        f"Repartint el pes segons el risc de cada producte (paritat de risc) hauries tingut més "
                        f"rendiment per unitat de risc (Sharpe {num(rp['Sharpe'])} contra {num(um['Sharpe'])}) i una "
                        f"caiguda menor ({pct(rp['Caiguda màxima'], 0)}). És una regla que no depèn d'endevinar el futur."))
    # 7. Productes que fan el mateix
    if len(wn) > 2:
        cm = prices[list(wn)].pct_change().dropna().corr()
        pairs = [(cm.loc[a, b], a, b) for i, a in enumerate(cm.index) for b in cm.index[i + 1:]]
        hi = [x for x in pairs if x[0] > 0.95]
        if hi:
            c, a, b = max(hi)
            out.append((idea, "Dos productes que fan pràcticament el mateix",
                        f"**{short(a)}** i **{short(b)}** es mouen gairebé igual (correlació {num(c)}). Tenir-los tots "
                        "dos no diversifica: pots quedar-te amb el més barat i fer servir el pes per a una altra zona."))
    return out[:8]



def short(pid: str) -> str:
    n = prod(pid)["name"]
    for cut in (" UCITS ETF", " Index Fund", " Stock Index", " (compra directa)"):
        n = n.split(cut)[0]
    return n


def src_name(pid: str) -> str:
    p = prod(pid)
    if p["market"] == "CASH":
        return "—"
    if p.get("ft") and (p.get("prefer") == "ft" or not p.get("yahoo")):
        return f"Financial Times ({p.get('ft_symbol')})" + (f" · reserva Yahoo ({p['yahoo']})" if p.get("yahoo") else "")
    return f"Yahoo Finance ({p['yahoo']})"


def prod_line(pid: str) -> str:
    p = prod(pid)
    bits = [p["kind"]]
    if p["manager"] != "—":
        bits.append(p["manager"])
    if p["isin"] != "—":
        bits.append(f"ISIN {p['isin']}")
    elif p["kind"] == "Acció" and p.get("yahoo"):
        bits.append(p["yahoo"])
    if p.get("ter") is not None:
        bits.append(f"TER {p['ter']:.2f} %".replace(".", ","))
    bits.append(PR.MARKET_NAME.get(p["market"], p["market"]))
    return " · ".join(bits)


# --------------------------------------------------------------------------- #
# Pesos: sempre al 100 % de manera automàtica
# --------------------------------------------------------------------------- #
def _distribute(keys: list[str], total: int, base: dict[str, float]) -> dict[str, int]:
    """Reparteix `total` punts entre `keys` proporcionalment a `base` (o a parts iguals), en enters."""
    if not keys:
        return {}
    b = {k: max(float(base.get(k, 0)), 0) for k in keys}
    s = sum(b.values())
    raw = {k: (b[k] / s if s > 0 else 1 / len(keys)) * total for k in keys}
    out = {k: int(np.floor(v)) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[:total - sum(out.values())]:
        out[k] += 1
    return out


def _sync_widgets() -> None:
    for k, v in ss.port.items():
        ss[f"w_{k}"] = int(v)


def on_weight(pid: str) -> None:
    new = int(ss[f"w_{pid}"])
    ss.port[pid] = new
    if ss.lock100:
        others = [k for k in ss.port if k != pid]
        if not others:
            ss.port[pid] = 100
        else:
            ss.port.update(_distribute(others, 100 - new, ss.port))
    _sync_widgets()


def add_asset(pid: str) -> None:
    if pid in ss.port:
        ss.msg = f"{prod(pid)['name']} ja és a la cartera."
        return
    if ss.lock100 and ss.port:
        share = int(round(100 / (len(ss.port) + 1)))
        ss.port = {**_distribute(list(ss.port), 100 - share, ss.port), pid: share}
    else:
        ss.port[pid] = 100 if not ss.port else 10
    ss.msg = f"Afegit: {prod(pid)['name']} ({ss.port[pid]} %)."
    _sync_widgets()


def remove_asset(pid: str) -> None:
    ss.port.pop(pid, None)
    ss.pop(f"w_{pid}", None)
    if ss.lock100 and ss.port:
        ss.port = _distribute(list(ss.port), 100, ss.port)
    _sync_widgets()


def apply_template(name: str) -> None:
    for k in list(ss.port):
        ss.pop(f"w_{k}", None)
    ss.port = dict(TEMPLATES[name])
    ss.variant = {}
    _sync_widgets()


def start_empty() -> None:
    for k in list(ss.port):
        ss.pop(f"w_{k}", None)
    ss.port = {}
    ss.variant = {}


def on_lock() -> None:
    ss.lock100 = ss.lock_w
    if ss.lock100 and ss.port:
        ss.port = _distribute(list(ss.port), 100, ss.port)
        _sync_widgets()


def go_step(i: int) -> None:
    ss.step = STEPS[i]
    ss.step_w = STEPS[i]


# --------------------------------------------------------------------------- #
# Dades
# --------------------------------------------------------------------------- #
class MissingData(RuntimeError):
    pass


def catalog_for(keys) -> dict:
    allp = all_products()
    return {k: PR.catalog_entry(k, allp[k]) for k in keys}


@st.cache_data(ttl=12 * 3600, show_spinner="Descarregant preus reals de Yahoo Finance…")
def get_data(keys: tuple[str, ...], cat: dict) -> D.MarketData:
    md = D.load_market_data(list(keys), "EUR", custom=cat, verify=False)
    falten = [cat[k]["name"] for k in keys if D.has_prices(cat[k]) and k not in md.prices.columns]
    if falten:  # una excepció no es desa a la memòria cau: el proper intent torna a provar
        raise MissingData(", ".join(falten))
    return md


@st.cache_data(ttl=12 * 3600, show_spinner="Contrastant amb fonts independents (FRED, BdE, BCE, Banc Mundial)…")
def get_verification(keys: tuple[str, ...], cat: dict) -> tuple[list[dict], pd.DataFrame]:
    """Contrast de cada índex amb una segona font i seguiment de cada producte respecte del seu índex."""
    md = D.load_market_data(list(keys), "EUR", custom=cat, verify=True)
    rows = []
    for k, p in PR.PRODUCTS.items():
        ref = p.get("ref")
        if k in md.raw and ref in md.raw:
            a = md.prices[k].resample("ME").last().pct_change().dropna()
            b = md.prices[ref].resample("ME").last().pct_change().dropna()
            common = a.index.intersection(b.index)
            if len(common) >= 12:
                yrs = len(common) / 12
                ga = (1 + a[common]).prod() ** (1 / yrs) - 1
                gb = (1 + b[common]).prod() ** (1 / yrs) - 1
                rows.append({"Producte": p["name"], "Índex": PR.PRODUCTS[ref]["name"],
                             "Mesos": len(common), "Correlació mensual": float(a[common].corr(b[common])),
                             "Rend. anual producte": ga, "Rend. anual índex (sense dividends)": gb})
    checks = list(md.checks)
    for k in keys:  # fons: Financial Times contra Yahoo Finance
        c = D.cross_check(cat[k])
        if c:
            checks = [x for x in checks if x.get("Actiu") != c["Actiu"]] + [c]
    return checks, pd.DataFrame(rows)


def load(keys: list[str], retry_key: str = "") -> D.MarketData | None:
    keys = list(dict.fromkeys(keys))
    try:
        return get_data(tuple(keys), catalog_for(keys))
    except MissingData as e:
        st.error(f"Ara mateix ni Yahoo Finance ni el Financial Times ens donen les dades de **{e}**. Sol passar quan el servei rep "
                 "massa peticions: espera un minut i torna-ho a provar, o treu aquest actiu.", icon=":material/wifi_off:")
    except Exception as e:  # noqa: BLE001
        st.error(f"No s'han pogut descarregar les dades ({e}). Torna-ho a provar d'aquí a un moment.", icon=":material/wifi_off:")
    st.button("Torna-ho a provar", key=f"retry_{retry_key}_{'_'.join(keys)}")
    return None


@st.cache_data(ttl=3600, show_spinner="Buscant a Yahoo Finance i al Financial Times…")
def search(q: str) -> tuple[list[dict], list[str]]:
    """Cerca a les dues fonts. Retorna (resultats, avisos)."""
    from concurrent.futures import ThreadPoolExecutor
    out, warn = [], []
    try:
        out += [{**r, "source": "Yahoo Finance"} for r in D.search_yahoo(q)]
    except Exception as e:  # noqa: BLE001
        warn.append(f"Yahoo Finance no respon ({str(e)[:60]})")
    try:
        ft = D.ft_search(q)[:6]
        with ThreadPoolExecutor(max_workers=6) as pool:
            ccys = list(pool.map(lambda r: _safe(D.ft_currency, r["symbol"], r["kind"]), ft))
        out += [{**r, "ccy": c} for r, c in zip(ft, ccys)]
    except Exception as e:  # noqa: BLE001
        warn.append(f"el Financial Times no respon ({str(e)[:60]})")
    return [r for r in out if r.get("ccy") in ("EUR", "USD")], warn


def _safe(f, *a):
    try:
        return f(*a)
    except Exception:  # noqa: BLE001
        return None


def persist() -> None:
    ss.store["profile"] = {k: v for k, v in ss.profile.items()}
    S.save(ss.store)
    ss.ls_cmd = S.dumps(ss.store)  # també al navegador (localStorage): es recupera en tornar a entrar


def subscribe_url() -> str | None:
    return st.secrets.get("SUBSCRIBE_URL") if _has_secrets() else None


def save_profile() -> None:
    """Desa el perfil (obligatori per continuar) i n'envia una fila al full de seguiment."""
    if not profile_complete(ss.profile):
        return
    persist()
    first = not ss.get("profile_logged")
    ss.profile_saved = True
    if first:
        pr = ss.profile
        SUB.log_profile({k: pr.get(k) for k in ("name", "horizon", "reaction", "goal", "experience", "risk",
                                                 "broker", "initial")} | {"newsletter": bool(pr.get("newsletter"))},
                        url=subscribe_url(), local=not S.on_cloud())
        ss.profile_logged = True
    ss.msg = "Desat el perfil."


@st.dialog("Privacitat i avís legal", width="large")
def legal_dialog() -> None:
    st.markdown("""
**Què és CarteraLab.** Un simulador educatiu: calcula com hauria evolucionat una cartera amb preus històrics
reals. **No és assessorament financer** ni una recomanació de compra o venda. Rendiments passats no garanteixen
rendiments futurs. Les comissions dels brókers són les publicades a les seves tarifes oficials i poden canviar.

**Fonts de dades.** Yahoo Finance i Financial Times (preus), FRED, Banc d'Espanya, BCE i Banc Mundial (contrast).
Poden tenir errors o retards; l'app indica quan dues fonts no coincideixen.

**Dades personals que es recullen**
- *Perfil* (nom i respostes del pas 1): per proposar-te una cartera i, de forma agregada, millorar l'app.
- *Correu electrònic*, només si marques la casella de consentiment: per enviar-te novetats i ofertes de
  CarteraLab. Base legal: el teu consentiment (RGPD art. 6.1.a i LSSI art. 21). No es cedeix a tercers.
- Les carteres que crees no surten del teu navegador si no les descarregues tu.
- El navegador recorda el teu correu (emmagatzematge local) perquè no l'hagis de tornar a escriure; el botó
  *No sóc jo* l'esborra.

**Els teus drets.** Pots retirar el consentiment i demanar accedir, rectificar o suprimir les teves dades en
qualsevol moment responent a qualsevol correu de CarteraLab. Si creus que no s'han respectat, pots reclamar a
l'Agència Espanyola de Protecció de Dades (aepd.es).
""")


def footer() -> None:
    st.html(f"""<div class="foot"><b>{APP_NAME}</b> · Simulador educatiu de carteres d'inversió. No és
    assessorament financer: rendiments passats no garanteixen rendiments futurs.<br>
    Preus: Yahoo Finance i Financial Times · Contrast: FRED, Banc d'Espanya, BCE i Banc Mundial ·
    Comissions: tarifes publicades per cada bròker.</div>""")
    st.button("Privacitat i avís legal", key="legal_btn", on_click=legal_dialog, type="tertiary",
              icon=":material/policy:")


def nav(i: int) -> None:
    """Botons Enrere / Següent al final de cada pantalla."""
    st.divider()
    b1, _, b2 = st.columns([1, 3, 1])
    if i > 0:
        b1.button(f"← {STEPS[i - 1].split('·')[1].strip()}", on_click=go_step, args=(i - 1,), width="stretch")
    if i == 0:
        def save_and_go():
            save_profile()
            go_step(1)
        b2.button("Desa i continua →", on_click=save_and_go, type="primary", width="stretch",
                  disabled=not profile_complete(ss.profile))
    elif i < len(STEPS) - 1:
        b2.button(f"{STEPS[i + 1].split('·')[1].strip()} →", on_click=go_step, args=(i + 1,), type="primary",
                  width="stretch", disabled=(i == 1 and not ss.port))
    footer()


# --------------------------------------------------------------------------- #
# Capçalera i passos
# --------------------------------------------------------------------------- #
logo_b64 = base64.b64encode(LOGO_SVG.read_bytes()).decode()
h_logo, h_nav = st.columns([1, 14], vertical_alignment="center")
h_logo.html(f"<div class='topbar'><img src='data:image/svg+xml;base64,{logo_b64}' alt='{APP_NAME}' "
            f"title='{APP_NAME}'></div>")
ss.setdefault("step_w", ss.step)
step = h_nav.segmented_control("Pas", STEPS, key="step_w", required=True, label_visibility="collapsed",
                               width="stretch", format_func=lambda x: x.split("· ", 1)[-1])
ss.step = step
STEP = STEPS.index(step)
if STEP != 0 and not ss.get("profile_saved"):
    st.warning("Primer completa i desa el teu perfil (pas 1). És obligatori per fer servir CarteraLab.")
    STEP = 0
# ---- Subscriptors que tornen: el navegador recorda el correu (galeta) i no cal tornar-lo a posar ------------------
SUB_COOKIE = "carteralab_sub"


def mask_email(e: str) -> str:
    user, _, dom = e.partition("@")
    return f"{user[:2]}{'•' * max(len(user) - 2, 1)}@{dom}"


_SUB_JS = """
export default function({ data, setStateValue }) {
  const K = "%s";
  try {
    if (data && typeof data.set === "string") {
      if (data.set) localStorage.setItem(K, data.set); else localStorage.removeItem(K);
    }
    const v = localStorage.getItem(K) || "";
    if (window.__clSubSent !== v) { window.__clSubSent = v; setStateValue("mail", v); }
  } catch (e) {}
}
""" % SUB_COOKIE
_sub_store = st.components.v2.component("carteralab_sub_store", js=_SUB_JS)
_known = ""
try:  # el navegador recorda el correu (localStorage) i el torna a Python
    _cmd = ss.pop("cookie_cmd", None)
    _res = _sub_store(key="sub_store", data={"set": _cmd} if _cmd is not None else {}, on_mail_change=lambda: None)
    _raw = getattr(_res, "mail", None)
    _known = _raw.strip().lower() if isinstance(_raw, str) else ""
except Exception:  # noqa: BLE001
    pass
# ---- Perfil i carteres desats al navegador (localStorage): no es perden en tancar la pàgina -----------------
DATA_KEY = "carteralab_data"
_DATA_JS = """
export default function({ data, setStateValue }) {
  const K = "%s";
  try {
    if (data && typeof data.set === "string") {
      if (data.set) localStorage.setItem(K, data.set); else localStorage.removeItem(K);
    }
    const v = localStorage.getItem(K) || "";
    if (window.__clDataSent !== v) { window.__clDataSent = v; setStateValue("val", v); }
  } catch (e) {}
}
""" % DATA_KEY
_data_store = st.components.v2.component("carteralab_data_store", js=_DATA_JS)
try:
    _dcmd = ss.pop("ls_cmd", None)
    _dres = _data_store(key="data_store", data={"set": _dcmd} if _dcmd is not None else {}, on_val_change=lambda: None)
    _draw = getattr(_dres, "val", None)
    if isinstance(_draw, str) and _draw and not ss.get("ls_loaded"):
        ss.ls_loaded = True
        _saved = S.parse(_draw)
        _names = {p["name"] for p in ss.store["portfolios"]}
        _new = [p for p in _saved["portfolios"] if p["name"] not in _names]
        ss.store["portfolios"] += _new
        if _saved["profile"] and not ss.get("profile_saved"):
            ss.profile.update(_saved["profile"])
            ss.store["profile"] = dict(ss.profile)
            ss.profile_saved = profile_complete(ss.profile)
        if _new or ss.get("profile_saved"):
            st.toast(f"Hem recuperat el teu perfil{f' i {len(_new)} carteres desades' if _new else ''} d'aquest "
                     "navegador.", icon=":material/restore:")
            if ss.get("profile_saved") and STEP == 0 and _saved["profile"]:
                st.rerun()
    elif isinstance(_draw, str):
        ss.ls_loaded = True
except Exception:  # noqa: BLE001
    pass
if SUB.valid(_known) and not ss.get("sub_welcomed"):
    ss.sub_welcomed = True
    if ss.profile.get("newsletter") != _known:
        ss.profile["newsletter"] = _known
        st.toast(f"Hola de nou! Ja tenim el teu correu ({mask_email(_known)}): no cal que el tornis a posar.",
                 icon=":material/waving_hand:", duration="long")
if ss.get("_last_step", STEP) != STEP:  # en canviar de pantalla, torna a dalt de tot
    st.iframe("<script>const d=window.parent.document;(d.querySelector('[data-testid=\"stMain\"]')||"
              "d.scrollingElement).scrollTo(0,0);window.parent.scrollTo(0,0);</script>", height=1)
ss._last_step = STEP
if msg := ss.pop("msg", None):
    st.toast(msg, icon=":material/check_circle:" if msg.startswith(("Afegit", "Desat", "Carregat")) else ":material/info:")

# --------------------------------------------------------------------------- #
# Watchlist (a la dreta): índexs, cripto, matèries primeres i accions en directe
# --------------------------------------------------------------------------- #
WATCH = {
    "Índexs": [("^GSPC", "S&P 500"), ("^NDX", "Nasdaq 100"), ("^DJI", "Dow Jones"), ("^IBEX", "IBEX 35"),
               ("^STOXX50E", "Euro Stoxx 50"), ("^GDAXI", "DAX")],
    "Cripto, or i divises": [("BTC-EUR", "Bitcoin"), ("ETH-EUR", "Ethereum"), ("GC=F", "Or"),
                             ("EURUSD=X", "EUR/USD")],
    "Accions": [("AAPL", "Apple"), ("NVDA", "Nvidia"), ("MSFT", "Microsoft"), ("SAN.MC", "Santander"),
                ("ITX.MC", "Inditex"), ("IBE.MC", "Iberdrola")],
}


@st.cache_data(ttl=60, show_spinner=False)
def watch_quotes(tickers: tuple[str, ...]) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Preus diaris d'un mes (per al canvi i l'evolució) i intradia d'avui (per a l'últim preu), d'una sola
    petició cadascun. Yahoo dona els preus amb uns minuts de retard."""
    import yfinance as yf
    daily = yf.download(list(tickers), period="1mo", interval="1d", auto_adjust=False, progress=False,
                        threads=True, group_by="column")["Close"]
    intra = yf.download(list(tickers), period="1d", interval="5m", auto_adjust=False, progress=False,
                        threads=True, group_by="column")["Close"]
    return daily, intra, pd.Timestamp.now(tz="Europe/Madrid")


@st.cache_data(ttl=300, show_spinner=False)
def watch_history(ticker: str, period: str, interval: str) -> pd.Series:
    import yfinance as yf
    df = yf.download(ticker, period=period, interval=interval, auto_adjust=False, progress=False, threads=False)
    c = df["Close"]
    return (c.iloc[:, 0] if isinstance(c, pd.DataFrame) else c).dropna()


def fmt_price(x: float) -> str:
    d = 4 if abs(x) < 10 else 2
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def sparkline(vals: list[float], color: str, w: int = 64, h: int = 24) -> str:
    v = [x for x in vals if x == x]
    if len(v) < 2:
        return "<div></div>"
    lo, hi = min(v), max(v)
    span = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(v) - 1):.1f},{h - 2 - (x - lo) / span * (h - 4):.1f}" for i, x in enumerate(v))
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
           f"<polyline points='{pts}' fill='none' stroke='{color}' stroke-width='1.5' stroke-linejoin='round'/></svg>")
    return f"<img alt='' width='{w}' height='{h}' src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'>"


@st.fragment(run_every="60s")
def watchlist() -> None:
    extra = ss.profile.setdefault("watch_extra", [])
    groups = {**WATCH, **({"Afegits per tu": [(t, t) for t in extra]} if extra else {})}
    names = {t: n for g in groups.values() for t, n in g}
    tickers = tuple(names)
    try:
        daily, intra, when = watch_quotes(tickers)
    except Exception as e:  # noqa: BLE001
        st.caption(f"Yahoo Finance no respon ara mateix ({str(e)[:80]}). Es tornarà a provar en un minut.")
        return
    rows = []
    for g, items in groups.items():
        for t, n in items:
            d = daily[t].dropna() if t in daily else pd.Series(dtype=float)
            if len(d) < 2:
                continue
            i = intra[t].dropna() if t in intra else pd.Series(dtype=float)
            last = float(i.iloc[-1]) if len(i) else float(d.iloc[-1])
            prev = float(d.iloc[-2]) if len(i) and i.index[-1].date() == d.index[-1].date() else float(d.iloc[-1])
            if not len(i):
                prev = float(d.iloc[-2])
            rows.append({"Grup": g, "Símbol": n, "Últim": last, "Canvi": last / prev - 1,
                         "1 mes": d.tolist()[-22:], "_t": t})
    if not rows:
        st.caption("Sense dades ara mateix.")
        return
    df = pd.DataFrame(rows)
    html = ["<div class='wl-title'>Watchlist</div>"]
    for g in groups:
        part = df[df["Grup"] == g]
        if part.empty:
            continue
        html.append(f"<div class='wl-head'>{g}</div>")
        for _, r in part.iterrows():
            cls = "up" if r["Canvi"] >= 0 else "down"
            code = r["_t"].replace("^", "").replace("=X", "").replace("=F", "")
            html.append(f"<div class='wl-row'><div class='wl-name'>{r['Símbol']}<small>{code}</small></div>"
                        f"{sparkline(r['1 mes'], UP if r['1 mes'][-1] >= r['1 mes'][0] else DOWN)}"
                        f"<div class='wl-last'>{fmt_price(r['Últim'])}</div>"
                        f"<div class='wl-chg {cls}'>{pct(r['Canvi'], 2, sign=True)}</div></div>")
    html.append(f"<div class='wl-foot'>Actualitzat a les {when:%H:%M} · Yahoo Finance, amb uns minuts de retard "
                "· es refresca cada minut</div>")
    st.html("".join(html))
    opts = list(df["_t"])
    ss.setdefault("wl_sel", "^IBEX" if "^IBEX" in opts else opts[0])
    t = st.selectbox("Gràfic de", opts, key="wl_sel", format_func=lambda x: names[x])
    r = df[df["_t"] == t]
    if r.empty:
        return
    r = r.iloc[0]
    st.markdown(f"#### {names[t]} <span class='muted'>{t}</span>", unsafe_allow_html=True)
    cls = "up" if r["Canvi"] >= 0 else "down"
    st.html(f"<div class='wl-price'>{fmt_price(r['Últim'])} <span class='{cls}' style='font-size:1rem'>"
            f"{pct(r['Canvi'], 2, sign=True)}</span></div>")
    rng = st.segmented_control("Període", ["1D", "5D", "1M", "1A", "5A"], default="1M", key="wl_rng",
                               label_visibility="collapsed", width="stretch")
    period, interval = {"1D": ("1d", "5m"), "5D": ("5d", "30m"), "1M": ("1mo", "1d"), "1A": ("1y", "1d"),
                        "5A": ("5y", "1wk")}[rng or "1M"]
    try:
        h = watch_history(t, period, interval)
    except Exception:  # noqa: BLE001
        h = pd.Series(dtype=float)
    if len(h) > 1:
        up = h.iloc[-1] >= h.iloc[0]
        col = UP if up else DOWN
        fig = go.Figure(go.Scatter(x=h.index, y=h.values, mode="lines", line=dict(color=col, width=2),
                                   fill="tozeroy", fillcolor=("rgba(34,171,148,0.12)" if up else "rgba(242,54,69,0.12)"),
                                   hovertemplate="%{y:,.2f}<extra></extra>"))
        fig.update_layout(height=220, margin=dict(l=0, r=0, t=5, b=0), showlegend=False, hovermode="x unified")
        fig.update_yaxes(range=[h.min() * 0.995, h.max() * 1.005], side="right", tickformat=",.0f" if h.max() > 100 else ",.2f")
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="wl_chart")
        st.caption(f"{rng}: {'+' if up else ''}{(h.iloc[-1] / h.iloc[0] - 1):.2%}".replace(".", ","))
    with st.popover("Afegir a la watchlist", width="stretch"):
        new = st.text_input("Codi de Yahoo Finance", placeholder="p. ex. TSLA, REP.MC, VWCE.DE", key="wl_new")
        if st.button("Afegir", key="wl_add", type="primary") and new.strip():
            t2 = new.strip().upper()
            if t2 not in tickers:
                extra.append(t2)
                persist()
            st.rerun(scope="fragment")
        if extra:
            drop = st.selectbox("Treure", extra, index=None, key="wl_drop", placeholder="Tria'n un per treure'l")
            if drop and st.button("Treure", key="wl_rm"):
                extra.remove(drop)
                persist()
                st.rerun(scope="fragment")


with st.sidebar:
    watchlist()

broker = C.BROKERS[ss.profile["broker"]]
initial = float(ss.profile["initial"])
rebalance = REB[ss.profile["rebalance"]]
rf = float(ss.profile["rf"]) / 100

# =========================================================================== #
# 1 · PERFIL
# =========================================================================== #
def forget_email() -> None:
    ss.profile.pop("newsletter", None)
    ss.cookie_cmd = ""
    persist()


def newsletter_box(pr: dict) -> None:
    """Correu per rebre novetats (opcional i amb consentiment explícit)."""
    if S.on_cloud() and not _has_secrets():
        return  # al núvol, fins que no hi hagi on desar-los (SUBSCRIBE_URL als Secrets), no es demana el correu
    if pr.get("newsletter"):
        st.success(f"Ja estàs subscrit amb **{pr['newsletter']}**. No cal que tornis a posar el correu: "
                   "aquest navegador el recorda.")
        st.button("No sóc jo / fer servir un altre correu", key="nl_forget", on_click=forget_email,
                  type="tertiary")
        return
    with st.container(border=True):
        st.markdown("**Vols rebre novetats i ofertes de CarteraLab?**")
        email = st.text_input("Correu electrònic", key="nl_email", placeholder="nom@exemple.com",
                              label_visibility="collapsed")
        ok = st.checkbox("Accepto que CarteraLab desi el meu correu per enviar-me novetats i comunicacions "
                         "comercials. Em puc donar de baixa quan vulgui.", key="nl_ok")
        if st.button("Subscriure'm", key="nl_btn", disabled=not (ok and email.strip())):
            url = subscribe_url()
            done, msg = SUB.subscribe(email, pr.get("name", ""), pr.get("risk", ""), url=url,
                                      local=not S.on_cloud())
            if done:
                pr["newsletter"] = email.strip().lower()
                ss.cookie_cmd = pr["newsletter"]
                persist()
                st.toast(msg, icon=":material/check_circle:")
                st.rerun()
            else:
                st.error(msg)
        st.caption("Opcional. Només es fa servir per enviar-te correus de CarteraLab; no es comparteix amb ningú. "
                   "Detalls a *Privacitat i avís legal*, al peu de la pàgina.")


def _has_secrets() -> bool:
    try:
        return "SUBSCRIBE_URL" in st.secrets
    except Exception:  # noqa: BLE001 (sense fitxer de secrets)
        return False


if STEP == 0:
    if not ss.get("profile_saved"):
        n_assets = sum(1 for p in PR.PRODUCTS.values() if p["market"] != "INDEX")
        cover = 100 * PR.STOCKS_MCAP_USD_T / PR.WORLD_MCAP_USD_T
        brk = [b.name for b in C.BROKERS.values() if b.key != "none"]
        st.html(f"""<div class="hero">
  <div class="eyebrow">Simulador de carteres · dades reals</div>
  <h1>Descobreix com hauria anat la teva inversió abans d'invertir-hi un euro</h1>
  <p>Construeix una cartera amb ETF, fons indexats, accions, or o cripto i mira què hauria passat amb preus
     històrics reals, les comissions del teu bròker i el rebalanceig. Gratuït i sense registre.</p>
  <div class="hero-chips">
    <div class="hero-chip"><b>{n_assets}</b> actius a punt · les accions sumen el <b>{cover:.0f} %</b> de la borsa mundial</div>
    <div class="hero-chip">Comissions de <b>{len(brk)}</b> brókers</div>
    <div class="hero-chip">Preus històrics des del <b>2000</b></div>
    <div class="hero-chip">Preus de <b>Yahoo Finance</b> contrastats amb el <b>Financial Times</b></div>
  </div>
  <p class="hero-src"><b>Brókers:</b> {" · ".join(brk)}.<br><b>Fonts de contrast:</b> Financial Times, Reserva
     Federal de St. Louis (FRED), Banc Central Europeu, Banc d'Espanya i Banc Mundial. Detall a Resultats → Fonts.</p>
</div>""")
    st.subheader("El teu perfil d'inversor")
    st.caption("Respon quatre preguntes. Serveixen per proposar-te una cartera de partida i triar on invertiries "
               "(el bròker), que decideix quines comissions pagaràs.")
    pr = ss.profile
    c1, c2 = st.columns(2, gap="large")
    with c1:
        pr["name"] = st.text_input("Nom *", value=pr["name"], placeholder="p. ex. Roger", max_chars=60)

        def ask(label, opts, key, horizontal=True):
            cur = pr.get(key)
            pr[key] = st.radio(label + " *", opts, index=opts.index(cur) if cur in opts else None,
                               horizontal=horizontal, key=f"q_{key}")
        H = ["Menys de 3 anys", "De 3 a 10 anys", "Més de 10 anys"]
        ask("Quant de temps penses deixar els diners invertits?", H, "horizon")
        R = ["Ho vendria tot", "Esperaria que es recuperés", "Compraria més"]
        ask("Si la teva cartera caigués un 20 % en un mes, què faries?", R, "reaction")
        G = ["No perdre diners", "Fer créixer els diners amb un risc moderat", "Guanyar el màxim possible"]
        ask("Què és el més important per a tu?", G, "goal", horizontal=False)
        E = ["Cap", "Una mica", "Bastanta"]
        ask("Experiència invertint", E, "experience")
        st.caption(r"\* Obligatori. En desar el perfil, les respostes es guarden per millorar CarteraLab.")
        newsletter_box(pr)
    complete = profile_complete(pr)
    if complete:
        score = (H.index(pr["horizon"]) + R.index(pr["reaction"]) + G.index(pr["goal"])
                 + E.index(pr["experience"]) * 0.5)
        risk = "Conservador" if score <= 2 else ("Moderat" if score <= 4.5 else "Agressiu")
        pr["risk"] = risk
    with c2:
        if not complete:
            st.info("Escriu el teu nom i respon les quatre preguntes per veure el teu perfil d'inversor.")
        else:
            with st.container(border=True):
                st.markdown("<div class='eyebrow-sm'>El teu perfil</div>", unsafe_allow_html=True)
                st.markdown(f"### Perfil {risk.lower()}")
                st.caption({"Conservador": "Prioritzes no perdre. T'encaixa una cartera amb molta renda fixa i poc "
                                           "risc, encara que guanyi menys.",
                            "Moderat": "Acceptes alts i baixos a canvi de més rendiment. T'encaixa una cartera "
                                       "equilibrada entre accions, bons i or.",
                            "Agressiu": "Tens temps i aguantes caigudes fortes. T'encaixa una cartera amb molta renda "
                                        "variable i, si vols, una part de cripto."}[risk])
                st.button(f"Fes servir la plantilla {PROFILE_TEMPLATE[risk]} →", type="primary",
                          on_click=lambda: (save_profile(), apply_template(PROFILE_TEMPLATE[risk]), go_step(1)))
        bk = list(C.BROKERS)
        pr["broker"] = st.selectbox("On invertiries? (bròker)", bk, index=bk.index(pr["broker"]),
                                    format_func=lambda k: C.BROKERS[k].name,
                                    help="Cada bròker cobra comissions diferents per comprar, vendre i guardar els "
                                         "productes. Es resten de la simulació.")
        b = C.BROKERS[pr["broker"]]
        st.caption(f"{b.verified}" + (f" [Tarifes oficials]({b.url})" if b.url else ""))
        for u in b.unverified:
            st.caption(f"{u}")
        cc1, cc2 = st.columns(2)
        pr["initial"] = cc1.number_input("Import inicial (€)", min_value=100, value=int(pr["initial"]), step=1000)
        pr["rebalance"] = cc2.selectbox("Rebalanceig", list(REB), index=list(REB).index(pr["rebalance"]),
                                        help="Cada quant tornes a posar els % inicials. Cada rebalanceig paga "
                                             "comissions de compra i venda.")
        with st.expander("Opcions avançades"):
            pr["rf"] = st.number_input("Tipus sense risc (%) per a la ràtio de Sharpe", value=float(pr["rf"]),
                                       step=0.25)
            pr["crypto_pct"] = st.number_input(
                "Comissió de l'exchange de cripto (%)", value=float(pr["crypto_pct"]), min_value=0.0, step=0.1,
                help="La cripto es calcula com si es comprés en un exchange. "
                     "Posa-hi la comissió del teu (per defecte 0 %).")
    if not complete:
        st.caption("Completa els camps obligatoris per poder desar el perfil i continuar.")
    nav(0)
    st.stop()

# =========================================================================== #
# 2 · CARTERA
# =========================================================================== #
if STEP == 1:
    st.subheader("Crea la teva cartera")
    st.caption("Parteix d'una plantilla o comença de zero. Tria la zona on vols invertir i el **producte concret** "
               f"(ETF, fons indexat o acció). Hi ha {sum(1 for p in PR.PRODUCTS.values() if p['market'] != 'INDEX')} "
               "actius a punt, sense haver de buscar cap codi. Els % s'ajusten sols perquè sumin 100 %.")
    with st.expander("Fiabilitat de la mostra: quants actius hi ha i quina part del mercat representen"):
        inv = [p for p in PR.PRODUCTS.values() if p["market"] != "INDEX"]
        cnt = {}
        for p in inv:
            cnt[p["cat"]] = cnt.get(p["cat"], 0) + 1
        st.dataframe(pd.DataFrame([{"Tipus": c, "Actius": n, "% del catàleg": n / len(inv)} for c, n in cnt.items()])
                     .style.format({"% del catàleg": "{:.0%}"}), hide_index=True, width="stretch")
        st.markdown(
            f"- Les **{cnt.get('Accions', 0)} accions** individuals sumen uns **{num(PR.STOCKS_MCAP_USD_T, 0)} bilions de $**, "
            f"el **{100 * PR.STOCKS_MCAP_USD_T / PR.WORLD_MCAP_USD_T:.0f} %** de tota la borsa mundial "
            f"({num(PR.WORLD_MCAP_USD_T, 1)} bilions de $, [SIFMA 2026]({PR.WORLD_MCAP_SRC})).\n"
            f"- Un sol ETF de Món com el Vanguard FTSE All-World (VWCE) ja cobreix el **{PR.WORLD_ETF_COVERAGE}** de "
            f"la borsa mundial invertible ([FTSE Russell]({PR.WORLD_ETF_SRC})), és a dir, milers d'empreses.\n"
            "- Per això la mostra és fiable per comparar estratègies: amb els ETF i fons es pot invertir en "
            "pràcticament tot el mercat, i les accions soltes permeten provar empreses concretes.")
        st.caption("Capitalització de cada acció consultada a Yahoo Finance el 24/12/2026.")
    st.markdown("**Punt de partida**")
    names_t = list(TEMPLATES)
    tcols = st.columns(4)
    for i, name in enumerate(names_t):
        tcols[i % 4].button(name, on_click=apply_template, args=(name,), width="stretch")
    tcols[len(names_t) % 4].button("Començar de zero", on_click=start_empty, width="stretch", type="secondary",
                                   help="Buida la cartera i tria tu els actius i els % que vulguis.")

    left, right = st.columns([3, 2], gap="large")
    # ---- Afegir un actiu --------------------------------------------------------------------------------------
    with right:
        with st.container(border=True):
            st.markdown("**Afegeix un actiu**")
            cat = st.segmented_control("Categoria", list(PR.CATEGORIES) + ["Cerca"], default="Renda variable",
                                       key="add_cat", required=True, label_visibility="collapsed")
            if cat == "Cerca":
                q = st.text_input("Busca una acció, ETF o fons pel nom, el codi o l'ISIN", key="search_q",
                                  placeholder="p. ex. Santander, Apple, VWCE, IE00B03HD191")
                st.caption("Busca a **Yahoo Finance** i al **Financial Times**: si un valor no és a Yahoo (molts "
                           "fons d'inversió, per exemple), el trobaràs pel seu ISIN al Financial Times.")
                if q.strip():
                    res, warn = search(q.strip())
                    for w in warn:
                        st.caption(f"{w}")
                    if res:
                        pick = st.radio("Resultats", range(len(res)), key="search_pick",
                                        format_func=lambda i: f"{res[i]['name']} · {res[i]['symbol']} · "
                                                              f"{res[i]['kind']} · {res[i]['ccy']} · "
                                                              f"{'Yahoo' if res[i]['source'].startswith('Yahoo') else 'FT'}")
                        r = res[min(pick, len(res) - 1)]
                        kind = st.selectbox("És…", ["Renda variable", "Accions", "Renda fixa", "Or",
                                                    "Plata"], key="search_type",
                                            help="Serveix per a les variants (p. ex. «sense cripto»).")

                        def add_found(r=r, kind=kind):
                            from_ft = r["source"] == "Financial Times"
                            pid = f"{'FT' if from_ft else 'X'}:{r['symbol']}"
                            code = r["symbol"].split(":")[0]
                            ss.custom[pid] = dict(
                                name=r["name"], manager="—",
                                isin=code if from_ft and len(code) == 12 and code[:2].isalpha() else "—",
                                yahoo=None if from_ft else r["symbol"], ft=r.get("xid"),
                                ft_symbol=r["symbol"] if from_ft else None, market=r["market"], ter=None, cat=kind,
                                zone="Altres", kind=r["kind"], ccy=r["ccy"], policy="—", ref=None, ter_src=None,
                                desc=f"{r['kind']} afegit per tu · {r['symbol']} ({r['source']})")
                            add_asset(pid)
                        st.button(f"Afegir {r['symbol']}", on_click=add_found, type="primary", width="stretch")
                    else:
                        st.info("No hi ha resultats en euros o dòlars. Prova amb un altre nom o amb l'ISIN.")
            else:
                zones = PR.CATEGORIES[cat]
                zone = zones[0] if len(zones) == 1 else st.selectbox(
                    "De quina borsa?" if cat == "Accions" else "A quin índex o zona et vols indexar?", zones,
                    key=f"zone_{cat}")
                opts = PR.products_in_zone(zone)
                if len(opts) == 1:
                    pid = opts[0]
                elif len(opts) <= 6:
                    pid = st.radio("Quin producte concret?", opts, key=f"prod_{zone}",
                                   format_func=lambda k: PR.PRODUCTS[k]["name"])
                else:
                    pid = st.selectbox(
                        "Quina empresa?" if cat == "Accions" else "Quin producte concret?", opts,
                        key=f"prod_{zone}", help="Pots escriure per buscar a la llista.",
                        format_func=lambda k: f"{PR.PRODUCTS[k]['name']} · {PR.PRODUCTS[k]['yahoo']}"
                        if PR.PRODUCTS[k]["kind"] == "Acció" else PR.PRODUCTS[k]["name"])
                p = PR.PRODUCTS[pid]
                st.caption(prod_line(pid) + (f" · {p['policy']}" if p["policy"] != "—" else ""))
                if p["market"] == "INDEX":
                    st.caption("Un índex no es pot comprar directament: serveix per veure la història llarga "
                               "(abans que existissin els ETF) sense costos ni dividends.")
                if p["market"] == "FUND":
                    st.caption("Fons indexat: es compra a comercialitzadors com MyInvestor (sense comissió de "
                               "compra). Preus del Financial Times (des del 2000 en la majoria) contrastats amb Yahoo.")
                if p.get("ter_src"):
                    st.caption(f"[Fitxa i TER del producte]({p['ter_src']})")
                st.button("Afegir a la cartera", on_click=add_asset, args=(pid,), type="primary", width="stretch")

    # ---- La cartera -------------------------------------------------------------------------------------------
    with left:
        st.toggle("Mantenir sempre el 100 %", key="lock_w", value=ss.lock100, on_change=on_lock,
                  help="Activat: quan mous un %, la resta s'ajusta proporcionalment i quan afegeixes un actiu li fa "
                       "lloc. Desactivat: posa els % que vulguis; es reescalen al 100 % automàticament.")
        if not ss.port:
            st.info("La cartera és buida: afegeix actius amb el panell de la dreta o tria una plantilla.")
        for pid in list(ss.port):
            ss.setdefault(f"w_{pid}", int(ss.port[pid]))
            c1, c2 = st.columns([12, 1], vertical_alignment="center")
            c1.slider(label(pid), 0, 100, key=f"w_{pid}", format="%d %%", on_change=on_weight, args=(pid,))
            c1.html(f"<div class='prod'>{prod_line(pid)}</div>")
            c2.button("", icon=":material/delete:", key=f"rm_{pid}", on_click=remove_asset, args=(pid,),
                      help="Treure de la cartera")
    total = sum(ss.port.values())
    if ss.port:
        with right:
            pos = {k: v for k, v in ss.port.items() if v > 0}
            colors = {k: ASSET_COLORS[i % len(ASSET_COLORS)] for i, k in enumerate(ss.port)}
            fig = go.Figure(go.Pie(labels=[short(k) for k in pos], values=list(pos.values()), hole=0.62,
                                   marker=dict(colors=[colors[k] for k in pos], line=dict(color="#000", width=2)),
                                   textinfo="percent", sort=False, hovertemplate="%{label}: %{percent}<extra></extra>"))
            fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), showlegend=True,
                              legend=dict(font=dict(size=12), orientation="h", y=-0.05, x=0.5, xanchor="center",
                                          yanchor="top"),
                              annotations=[dict(text="<b>100%</b>", x=0.5, y=0.5, showarrow=False,
                                                font=dict(size=28, color=UP))])
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            if total != 100 and total > 0:
                st.caption(f"Has posat {total} % en total: cada pes es reescala automàticament perquè sumin "
                           "100 % (és el que mostra el gràfic).")
            st.caption(f"Cost anual dels productes (TER mitjà): **{pct(PR.weighted_ter(pos, all_products()), 2)}** "
                       "(ja inclòs als preus). Bròker: **" + broker.name + "**.")
        if total == 0:
            st.warning("Posa algun % a la cartera.")
    nav(1)
    st.stop()

# =========================================================================== #
# A partir d'aquí cal una cartera: càlculs comuns dels passos 3 i 4
# =========================================================================== #
weights = {k: v for k, v in ss.port.items() if v > 0}
if STEP in (2, 3) and not weights:
    st.info("Primer crea una cartera al pas 2.")
    st.button("Anar a la cartera", on_click=go_step, args=(1,), type="primary")
    st.stop()


def analyse(weights: dict) -> D.MarketData:
    """Carrega les dades de la cartera. Amb «optimitzar amb tots els productes» hi afegeix un producte per zona,
    però només els que tenen dades des de l'inici de la teva cartera (per no escurçar el període)."""
    md = load(list(weights))
    if md is None:
        st.stop()
    if not ss.opt_all:
        return md
    extras = [k for k in dict.fromkeys(PR.DEFAULT_BY_ZONE.values()) if k not in weights]
    mde = load(extras, "ext")
    if mde is None:
        return md
    first_user = md.prices.index[0]
    keep = list(weights) + [k for k in extras if k == "CASH" or (k in mde.raw and mde.raw[k].index[0] <= first_user)]
    return load(keep, "all") or md


# ---- període ------------------------------------------------------------------------------------------------
PERIODS = {"Aquest any": "ytd", "1 any": 1, "3 anys": 3, "5 anys": 5, "10 anys": 10, "Tot": None,
           "Un any concret": "year", "Tria dates": "custom"}

if STEP in (2, 3):
    _title = st.empty()  # substitueix de seguida la pantalla anterior mentre es descarreguen els preus
    _title.subheader("Resultats: com hauria anat?" if STEP == 2 else "Conclusions")
    md = analyse(weights)
    _title.empty()
    avail = md.prices[list(weights) + [c for c in md.prices.columns if c not in weights]].dropna()
    dmin, dmax = avail.index[0], avail.index[-1]
    max_years = (dmax - dmin).days / 365.25
    names = {k: prod(k)["name"] for k in md.prices.columns}
    firsts = {k: md.raw[k].index[0] for k in md.raw if k in weights}
    limiter = max(firsts, key=firsts.get) if firsts else None

    if STEP == 2:
        st.subheader("Resultats: com hauria anat?")
        per_opts = [p for p, y in PERIODS.items() if not isinstance(y, int) or y <= max_years]
        if ss.period not in per_opts:
            ss.period = "Tot"
        lim_txt = (f" Les dades comencen el {mes(dmin)} perquè és quan comença "
                   f"**{names.get(limiter, limiter)}**." if limiter else "")
        ss.period = st.segmented_control("Període", per_opts, default=ss.period, required=True, key="per_w")
        ss.opt_all = st.toggle("Optimitzar amb tots els productes", value=ss.opt_all,
                               help="Les carteres de mínima volatilitat i màxim Sharpe poden triar també productes "
                                    "que no tens (un per zona).")
        st.caption(f"Es pot analitzar del {mes(dmin)} al {mes(dmax)}.{lim_txt} "
                   f"Bròker: **{broker.name}** · Import: **{money(initial)}** · Rebalanceig: "
                   f"**{ss.profile['rebalance'].lower()}** (es canvia al pas 1).")
    kind = PERIODS.get(ss.period)
    end = dmax
    if kind == "custom":
        months = pd.period_range(dmin, dmax, freq="M")
        labels = [mes(m.start_time) for m in months]
        default_from = mes(max(dmin, dmax - pd.DateOffset(years=5)))
        rng = ss.get("range_v", (default_from if default_from in labels else labels[0], labels[-1]))
        if rng[0] not in labels or rng[1] not in labels:
            rng = (labels[0], labels[-1])
        if STEP == 2:
            rng = st.select_slider("Des de … fins a …", options=labels, value=rng, key="range_w")
        ss.range_v = rng
        start = max(months[labels.index(rng[0])].start_time, dmin)
        end = min(months[labels.index(rng[1])].end_time, dmax)
    elif kind == "year":
        years = [y for y in range(dmin.year, dmax.year + 1)
                 if (min(pd.Timestamp(f"{y}-12-31"), dmax) - max(pd.Timestamp(f"{y}-01-01"), dmin)).days >= 90]
        full = [y for y in years if y < dmax.year]
        yv = ss.get("year_v", (full or years)[-1])
        if yv not in years:
            yv = (full or years)[-1]
        if STEP == 2:
            yv = st.pills("Quin any?", years[::-1], default=yv, required=True, key="year_w")
        ss.year_v = yv
        start = max(pd.Timestamp(f"{yv}-01-01"), dmin)
        end = min(pd.Timestamp(f"{yv}-12-31"), dmax)
    elif kind == "ytd":
        start = max(pd.Timestamp(f"{dmax.year}-01-01"), dmin)
    else:
        start = dmin if kind is None else max(dmin, dmax - pd.DateOffset(years=kind))
    prices = avail.loc[start:end]
    if len(prices) < 60:
        st.error("El període és massa curt: tria com a mínim uns 3 mesos.", icon=":material/event:")
        st.stop()
    SHORT = kind in ("ytd", "year") or (prices.index[-1] - prices.index[0]).days < 365

    allp = all_products()
    crypto = [k for k in prices.columns if allp[k]["cat"] == "Cripto"]
    universe = list(prices.columns) if ss.opt_all else list(weights)
    variants = P.build_variants(weights, prices, crypto, rf=rf, optimize_universe=universe)

    # ---- La meva variant ----------------------------------------------------------------------------------
    _wn = P.normalize(weights)
    seed = {k: int(round(_wn.get(k, 0) * 100)) for k in prices.columns}
    if STEP == 2:
        with st.expander("Crea la teva pròpia variant: què passaria si canviessis els %?", expanded=any(ss.variant.get(k, seed[k]) != seed[k] for k in prices.columns)):
            st.caption("Parteix dels % de la teva cartera. Mou-ne algun (p. ex. treu l'or o posa-hi més bons) i la "
                       "variant apareix a **tots** els gràfics i al rànquing com a «La meva variant», per veure "
                       "si el canvi hauria millorat el resultat.")
            vc = st.columns(min(len(prices.columns), 4))
            for i, k in enumerate(prices.columns):
                key = f"cw_{k}"
                ss.setdefault(key, int(ss.variant.get(k, seed[k])))
                vc[i % len(vc)].slider(short(k), 0, 100, key=key, format="%d %%")
            ss.variant = {k: ss[f"cw_{k}"] for k in prices.columns}
            if st.button("↩Torna a començar la variant"):
                for k in prices.columns:
                    ss.pop(f"cw_{k}", None)
                ss.variant = {}
                st.rerun()
    var_w = {k: v for k, v in ss.variant.items() if v > 0 and k in prices.columns}
    touched = any(ss.variant.get(k, seed[k]) != seed[k] for k in prices.columns)
    if var_w and touched:
        variants.append(P.Variant(MINE, P.normalize(var_w), "La variant que has creat tu (els teus % reescalats a 100 %)."))

    # ---- Càlculs amb comissions -------------------------------------------------------------------------
    color = {v.name: VCOLOR.get(v.name, PALETTE[i % len(PALETTE)]) for i, v in enumerate(variants)}
    series, costs = {}, {}
    for v in variants:
        series[v.name], costs[v.name] = P.simulate(prices, v.weights, rebalance, initial, broker, allp,
                                                   float(ss.profile["crypto_pct"]) / 100)
    base = series[USER]
    rows = []
    for v in variants:
        m = P.metrics(series[v.name], rf)
        m["Supera la teva (finestres d'1 any)"] = (np.nan if v.name == USER
                                                    else P.rolling_win_rate(series[v.name], base, 365))
        m["Comissions (€)"] = sum(costs[v.name].values())
        rows.append({"Cartera": v.name, "Composició": P.describe_weights(v.weights, {k: short(k) for k in v.weights}),
                     "hindsight": v.hindsight, **m})
    table = pd.DataFrame(rows).set_index("Cartera")
    vw = {v.name: v.weights for v in variants}

    def vname(n: str) -> str:
        return f"{n}{' *' if table.loc[n, 'hindsight'] else ''}"

    asset_color = {k: ASSET_COLORS[i % len(ASSET_COLORS)] for i, k in enumerate(prices.columns)}
    x0, x1 = prices.index[0], prices.index[-1]
    _yrs = (x1 - x0).days / 365.25
    um = table.loc[USER]

# =========================================================================== #
# 3 · RESULTATS
# =========================================================================== #
if STEP == 2:
    _dur = f"{_yrs:.0f} anys" if _yrs >= 1.5 else ("1 any" if _yrs >= 0.95 else f"{round(_yrs * 12)} mesos")
    st.markdown(f"#### Del {mes(x0)} al {mes(x1)} · {_dur}",
                help=f"Exactament del {x0:%d/%m/%Y} al {x1:%d/%m/%Y}. La inversió es fa el primer dia.")
    if SHORT:
        st.info("Període curt (un any o menys): es mostra el **rendiment del període** en lloc de l'anual.", icon=":material/lightbulb:")
    monthly = base.resample("ME").last()
    spark_value = monthly.round(0).tolist()
    spark_year = (pd.concat([base.iloc[:1], base.resample("YE").last()]).pct_change().dropna() * 100).round(1).tolist()
    spark_vol = (base.pct_change().rolling(63).std() * np.sqrt(252) * 100).resample("ME").last().dropna().round(1).tolist()
    spark_dd = (P.drawdown(base).resample("ME").min() * 100).round(1).tolist()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Valor final", money(um["Valor final"]), pct(um["Rendibilitat total"]),
              border=True, chart_data=spark_value, chart_type="area",
              help=f"Ja descomptades les comissions de {broker.name}: {money2(um['Comissions (€)'])}.")
    if SHORT:
        k2.metric("Rendiment del període", pct(um["Rendibilitat total"]), "no anualitzat",
                  delta_color="off", delta_arrow="off", border=True, chart_data=spark_value, chart_type="line")
    else:
        k2.metric("Rendiment anual", pct(um["Rendibilitat anual (CAGR)"]), f"millor any {pct(um['Millor any'], 0)}",
                  border=True, chart_data=spark_year, chart_type="bar",
                  help="CAGR: creixement mitjà compost per any. Barres: rendiment de cada any natural.")
    k3.metric("Volatilitat", pct(um["Volatilitat anual"]),
              "anualitzada" if SHORT else f"pitjor any {pct(um['Pitjor any'], 0)}",
              delta_color="off", delta_arrow="off", border=True, chart_data=spark_vol, chart_type="line",
              help="Com de fort puja i baixa la cartera (anual).")
    k4.metric("Pitjor caiguda", pct(um["Caiguda màxima"]), "des del màxim", delta_color="off",
              delta_arrow="off", border=True, chart_data=spark_dd, chart_type="area",
              help="La pèrdua més gran des d'un màxim fins al mínim següent.")

    # ---- Composició producte a producte -------------------------------------------------------------------
    st.markdown("#### La teva cartera, producte a producte")
    st.caption("Què va fer cada producte pel seu compte en aquest període amb els euros que hi poses al principi "
               "(sense comissions ni rebalanceig), per veure què aporta cadascun al resultat.")
    _ret_lbl = "Rendibilitat del període" if SHORT else "Rendibilitat anual"
    ct = pd.DataFrame(product_breakdown(weights, prices, initial, allp, rf, SHORT, names))
    st.dataframe(ct.style.format(decimal=",", thousands=".", formatter={
        "Pes": "{:.0%}", "Hi poses": "{:,.0f} €", "Valor final": "{:,.0f} €", "Guany o pèrdua": "{:+,.0f} €",
        _ret_lbl: "{:.1%}", "Volatilitat": "{:.1%}", "Pitjor caiguda": "{:.0%}", "TER": "{:.2%}"}),
        hide_index=True, width="stretch")
    if len(ct) > 1:
        _b, _w = ct.loc[ct["Guany o pèrdua"].idxmax()], ct.loc[ct["Guany o pèrdua"].idxmin()]
        st.caption(f"El que més va aportar: **{_b['Producte']}** ({_b['Guany o pèrdua']:+,.0f} €). "
                   f"El que menys: **{_w['Producte']}** ({_w['Guany o pèrdua']:+,.0f} €).".replace(",", "."))

    # ---- Recomanacions ------------------------------------------------------------------------------------
    st.markdown("#### Recomanacions: què podries millorar dins del teu perfil")
    _risk = ss.profile.get("risk") or "Moderat"
    recs = recommendations(weights, prices, allp, _risk, broker, table, initial, rebalance,
                           float(ss.profile["crypto_pct"]) / 100)
    st.caption(f"Comparem la teva cartera amb el que sol encaixar en un perfil **{_risk.lower()}** i amb les dades "
               "d'aquest període. Són idees educatives per analitzar, **no són assessorament financer**.")
    if not recs:
        st.success("La teva cartera ja encaixa amb el teu perfil i no hem trobat cap millora clara.",
                   icon=":material/check_circle:")
    for icon, title, text in recs:
        with st.container(border=True):
            st.markdown(f"{icon} **{title}**  \n{text}")

    # ---- Rànquing -----------------------------------------------------------------------------------------
    st.markdown("#### Rànquing: la teva cartera contra les alternatives")
    st.caption("Agafem la teva cartera i en fem versions diferents (amb els mateixos productes o d'altres) per "
               "respondre una pregunta: **amb una altra combinació, hauries guanyat més o hauries patit menys?** "
               "Tria el criteri d'ordenació. Totes paguen les mateixes comissions del teu bròker.")
    crit = {"Més diners al final": ("Valor final", False),
            "Millor rendiment per unitat de risc (Sharpe)": ("Sharpe", False),
            "Menys caiguda": ("Caiguda màxima", False)}
    rank_by = st.segmented_control("Ordenar per", list(crit), default=list(crit)[0], required=True,
                                   label_visibility="collapsed")
    col_rank = crit[rank_by]
    ranked = table.sort_values(col_rank[0], ascending=col_rank[1])
    user_pos = list(ranked.index).index(USER) + 1
    medals = ["1r", "2n", "3r"]
    pc = st.columns(3)
    for i, n in enumerate(ranked.index[:3]):
        r = ranked.loc[n]
        diff = r["Valor final"] - um["Valor final"]
        with pc[i].container(border=True):
            st.html(f"<div class='podium'>{medals[i]}</div>")
            st.markdown(f"<div style='text-align:center' class='big'>{vname(n)}</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center'><b>{money(r['Valor final'])}</b> · "
                        f"{pct(r['Rendibilitat total'] if SHORT else r['Rendibilitat anual (CAGR)'])}"
                        f"{' en el període' if SHORT else '/any'} · caiguda {pct(r['Caiguda màxima'], 0)}<br>"
                        f"<span class='muted'>{'és la teva!' if n == USER else (('+' if diff >= 0 else '−') + money(abs(diff)) + ' vs la teva')}"
                        f"</span></div>", unsafe_allow_html=True)
    rk = ranked[["Valor final", "Rendibilitat anual (CAGR)", "Volatilitat anual", "Caiguda màxima", "Sharpe",
                 "Comissions (€)", "Composició"]].copy()
    rk.insert(0, "Posició", range(1, len(rk) + 1))
    rk.index = [vname(n) for n in rk.index]
    st.caption(f"La teva cartera queda **{user_pos}a de {len(ranked)}**. "
               "\\* = calculada coneixent el resultat (a posteriori): mostra el millor possible, no és una predicció.")
    with st.expander("Rànquing complet i què és cada alternativa", expanded=MINE in table.index):
        st.dataframe(rk.style.format(decimal=",", thousands=".", formatter={"Valor final": "{:,.0f} €", "Rendibilitat anual (CAGR)": "{:.1%}",
                                      "Volatilitat anual": "{:.1%}", "Caiguda màxima": "{:.1%}", "Sharpe": "{:.2f}",
                                      "Comissions (€)": "{:,.0f} €"}), width="stretch")
        st.markdown("""
- **La teva cartera**: els productes i % que has triat.
- **Sense cripto** / **10 %** / **20 % en cripto**: la teva cartera amb més o menys cripto (la resta manté les proporcions).
- **Equiponderada**: el mateix % per a cada producte que tens.
- **Paritat de risc**: més pes als productes que es mouen menys, perquè cada un aporti el mateix risc.
- **Mínima volatilitat** \\*: entre 15.000 combinacions possibles, la que menys es va moure en aquest període.
- **Màxim Sharpe** \\*: la combinació que va donar més rendiment per cada unitat de risc en aquest període.
- **La meva variant**: la que crees tu amb els lliscadors de dalt.
""")

    # ---- Gràfics ------------------------------------------------------------------------------------------
    others = [n for n in series if n != USER]
    top3 = [n for n in table.drop(USER).sort_values("Valor final", ascending=False).index[:3]]
    default_show = top3 + ([MINE] if MINE in others and MINE not in top3 else [])
    st.markdown("#### Explora els resultats")
    show = st.pills("Compara la teva cartera amb", others, selection_mode="multi", default=default_show,
                    format_func=vname, key=f"show_{'_'.join(others)}",
                    help="Per defecte, les 3 alternatives que més haurien guanyat (i la teva variant si n'has fet).")
    show = [USER] + [n for n in others if n in (show or [])]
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
            fig.add_vrect(x0=max(a, x0), x1=min(b, x1), fillcolor=DOWN, opacity=0.07, line_width=0,
                          annotation_text=txt, annotation_position="top left",
                          annotation_font=dict(size=12, color=DOWN))

    def spread_labels(values: list[float], gap: float) -> list[float]:
        order = np.argsort(values)
        out = np.array(values, dtype=float)
        for i in range(1, len(order)):
            prev, cur = order[i - 1], order[i]
            if out[cur] - out[prev] < gap:
                out[cur] = out[prev] + gap
        return out.tolist()

    tabs = st.tabs(["Evolució", "Productes de cada cartera", "Comissions", "Caigudes", "Any a any",
                    "Risc vs rendiment", "Correlacions", "Indicadors", "Fonts"])

    with tabs[0]:
        fin = base.iloc[-1]
        best_alt = max(show[1:], key=lambda n: series[n].iloc[-1]) if len(show) > 1 else None
        extra = ""
        if best_alt and series[best_alt].iloc[-1] > fin:
            extra = f" · amb {best_alt} n'hauries tingut {money(series[best_alt].iloc[-1])}"
        chart_title(f"La teva cartera hauria passat de {money(initial)} a {money(fin)}{extra}",
                    "Cada línia és quants diners tindries cada dia, ja descomptades les comissions. La gruixuda blava "
                    "és la teva; les zones vermelles són les grans crisis del període.")
        log = st.toggle("Escala logarítmica", value=False)
        fig = go.Figure()
        add_episodes(fig)
        fig.add_hline(y=initial, line_dash="dot", line_color="#888", opacity=0.8, annotation_text="inversió inicial",
                      annotation_position="bottom right", annotation_font=dict(size=12, color="#888"))
        for n in show[::-1]:
            me = n == USER
            s = series[n]
            fig.add_scatter(x=s.index, y=s.values, name=vname(n), mode="lines",
                            line=dict(color=color[n], width=4 if me else 2), opacity=1 if me else 0.8,
                            hovertemplate="%{y:,.0f} €")
        ends = [series[n].iloc[-1] for n in show]
        ys = np.log10(ends) if log else np.array(ends)
        span = (np.log10(max(ends + [initial])) - np.log10(min(ends + [initial]))) if log else \
            (max(ends + [initial]) - min(min(ends), initial))
        lpos = spread_labels(list(ys), span * 0.07 if span > 0 else 1)
        for n, yv, v in zip(show, lpos, ends):
            fig.add_annotation(x=x1, y=yv, xref="x", yref="y", xanchor="left", showarrow=False, xshift=8,
                               text=f"<b>{money(v)}</b>",
                               font=dict(size=13 if n == USER else 12, color=color[n]))
        fig.update_layout(height=520, showlegend=True, margin=dict(r=130),
                          legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom", traceorder="reversed"))
        fig.update_yaxes(title="Valor (€)", tickformat=",.0f", ticksuffix=" €")
        if log:
            fig.update_yaxes(type="log", tick0=np.log10(initial), dtick=np.log10(2))
        st.plotly_chart(fig, width="stretch")

    with tabs[1]:
        chart_title("Quins productes concrets té cada cartera?",
                    "Cada barra és una cartera repartida al 100 %. A sota, el detall: gestora, ISIN i % de cada "
                    "producte. Les optimitzades (\\*) trien entre els productes de la teva cartera, o entre un "
                    "producte per zona si actives «Optimitzar amb tots els productes».")
        fig = go.Figure()
        vs = show[::-1]
        for k in prices.columns:
            vals = [vw[n].get(k, 0) for n in vs]
            if not any(vals):
                continue
            fig.add_bar(y=[vname(n) for n in vs], x=vals, name=short(k), orientation="h",
                        marker=dict(color=asset_color.get(k, "#8d8d8d"), line=dict(width=1, color="#000")),
                        text=[f"{x:.0%}" if x >= 0.06 else "" for x in vals], textposition="inside",
                        insidetextanchor="middle", textfont=dict(color="white", size=13),
                        hovertemplate="%{x:.1%}<extra>" + names[k] + "</extra>")
        for n in vs:
            fig.add_annotation(x=1, xref="paper", y=vname(n), xanchor="left", xshift=8, showarrow=False,
                               text=f"<b>{money(series[n].iloc[-1])}</b>", font=dict(size=13, color=color[n]))
        fig.update_layout(barmode="stack", height=110 + 56 * len(vs), hovermode="closest", bargap=0.3,
                          margin=dict(r=110), legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"))
        fig.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=False, showticklabels=False)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch")
        sel = st.selectbox("Detall de la cartera", list(series), format_func=vname)
        det = pd.DataFrame([{"%": w, "Producte": prod(k)["name"], "Gestora": prod(k)["manager"],
                             "ISIN": prod(k)["isin"], "Font de preus": src_name(k),
                             "Borsa": PR.MARKET_NAME.get(prod(k)["market"], prod(k)["market"]),
                             "TER": (prod(k)["ter"] / 100 if prod(k).get("ter") is not None else np.nan)}
                            for k, w in sorted(vw[sel].items(), key=lambda x: -x[1])])
        st.dataframe(det.style.format(decimal=",", thousands=".", formatter={"%": "{:.1%}", "TER": "{:.2%}"}, na_rep="—"), width="stretch", hide_index=True)
        st.caption(next(v.note for v in variants if v.name == sel))

    with tabs[2]:
        cb = pd.DataFrame(costs).T.loc[show]
        cb["Total"] = cb.sum(axis=1)
        chart_title(f"Quant t'haurien costat les comissions de {broker.name}?",
                    "Compra inicial, compres i vendes de cada rebalanceig, custòdia i connectivitat. Ja estan "
                    "descomptades a tots els resultats. El TER dels productes ja està inclòs al seu preu.")
        if broker.key == "none":
            st.info("Has triat «Sense comissions». Tria un bròker al pas 1 per veure'n l'efecte.")
        if broker.key in ("degiro", "caixabank") and any(allp[k]["market"] == "FUND" for k in prices.columns):
            st.warning(f"{broker.name} no publica a la seva pàgina de tarifes la comissió per comprar aquests fons "
                       "indexats: es calculen sense comissió de compra. Normalment es compren a MyInvestor.", icon=":material/warning:")
        if any(allp[k]["market"] == "CRYPTO" for k in prices.columns):
            st.caption(f"La cripto es calcula amb una comissió d'exchange del "
                       f"{num(float(ss.profile['crypto_pct']), 2)} % (es canvia al pas 1, opcions avançades).")
        cbs = cb.copy()
        cbs.index = [vname(n) for n in cbs.index]
        st.dataframe(cbs.style.format(decimal=",", thousands=".", formatter="{:,.2f} €"), width="stretch")
        ter_user = PR.weighted_ter(weights, allp)
        st.caption(f"TER mitjà de la teva cartera: **{pct(ter_user, 2)} l'any** ≈ {money(ter_user * base.mean() * _yrs)} "
                   "en tot el període (ja inclòs en el preu de cada producte; no es torna a restar).")
        st.markdown("##### La mateixa cartera a cada bròker")
        bk_all = list(C.BROKERS)
        bk_sel = st.multiselect("Brókers que vols comparar", bk_all, default=bk_all, key="bk_cmp",
                                format_func=lambda k: C.BROKERS[k].name,
                                help="Afegeix o treu brókers de la comparació. El teu bròker sempre hi surt.")
        bk_sel = [k for k in bk_all if k in bk_sel or k == ss.profile["broker"]]
        bt = []
        for bk in bk_sel:
            b = C.BROKERS[bk]
            s_b, c_b = P.simulate(prices, weights, rebalance, initial, b, allp, float(ss.profile["crypto_pct"]) / 100)
            mm = P.metrics(s_b, rf)
            bt.append({"Bròker": b.name, "Valor final": s_b.iloc[-1], "Comissions totals": sum(c_b.values()),
                       "Rendiment anual": mm["Rendibilitat anual (CAGR)"], **{k: v for k, v in c_b.items()}})
        bt = pd.DataFrame(bt).sort_values("Valor final", ascending=False)
        st.dataframe(bt.style.format(decimal=",", thousands=".", formatter={"Valor final": "{:,.0f} €", "Comissions totals": "{:,.2f} €",
                                      "Rendiment anual": "{:.2%}", "Compra inicial": "{:,.2f} €",
                                      "Rebalanceigs": "{:,.2f} €", "Custòdia": "{:,.2f} €",
                                      "Connectivitat": "{:,.2f} €"}), width="stretch", hide_index=True)
        with st.popover("Tarifes que es fan servir i fonts"):
            for b in (C.BROKERS[k] for k in bk_sel):
                if b.key == "none":
                    continue
                st.markdown(f"**{b.name}** · [web]({b.url})  \n{b.verified}")
                for u in b.unverified:
                    st.caption(f"{u}")
            st.caption("DEGIRO, MyInvestor i CaixaBank consultats el 19/12/2026; la resta, el 24/12/2026. No inclou impostos (IRPF sobre plusvàlues) ni el diferencial de "
                       "compra-venda.")

    with tabs[3]:
        dd_user = P.drawdown(base)
        trough = dd_user.idxmin()
        peak = dd_user.loc[:trough][dd_user.loc[:trough] >= 0].index[-1]
        after = dd_user.loc[trough:]
        rec = after[after >= 0].index[0] if (after >= 0).any() else None
        nmonths = lambda a, b: max(1, round((b - a).days / 30.44))  # noqa: E731
        rec_txt = f"va trigar {nmonths(trough, rec)} mesos a recuperar-se" if rec is not None else "encara no s'ha recuperat del tot"
        chart_title(f"En el pitjor moment, la teva cartera va arribar a perdre un {-dd_user.min():.0%}",
                    f"Quant perdies respecte al màxim anterior. Va caure del {peak:%d/%m/%Y} al {trough:%d/%m/%Y} i "
                    f"{rec_txt}.")
        comp = st.segmented_control("Compara amb", show[1:] or ["—"], default=(show[1:] or ["—"])[0],
                                    format_func=lambda n: vname(n) if n in series else n, key="dd_cmp")
        fig = go.Figure()
        add_episodes(fig)
        if comp in series:
            dd_c = P.drawdown(series[comp])
            fig.add_scatter(x=dd_c.index, y=dd_c.values, name=vname(comp), mode="lines",
                            line=dict(color=color[comp], width=2), hovertemplate="%{y:.1%}")
        fig.add_scatter(x=dd_user.index, y=dd_user.values, name=vname(USER), mode="lines", fill="tozeroy",
                        line=dict(color=color[USER], width=2.5), fillcolor="rgba(242,54,69,0.15)", hovertemplate="%{y:.1%}")
        fig.add_annotation(x=trough, y=dd_user.min(), text=f"Pitjor moment: <b>{dd_user.min():.0%}</b><br>{trough:%m/%Y}",
                           showarrow=True, arrowhead=2, ax=50, ay=30, font=dict(size=13, color=DOWN),
                           bgcolor="rgba(19,23,34,0.9)")
        fig.update_layout(height=420, legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom"))
        fig.update_yaxes(tickformat=".0%", title="Pèrdua des del màxim")
        st.plotly_chart(fig, width="stretch")

    with tabs[4]:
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
                    "Verd = va guanyar, vermell = va perdre. * = any incomplet.")
        lim = float(np.nanpercentile(np.abs(ydf.values), 95)) or 0.1
        fig = go.Figure(go.Heatmap(
            z=ydf.values, x=cols_lbl, y=[vname(n) for n in ydf.index], zmin=-lim, zmax=lim, zmid=0,
            colorscale=[[0, DOWN], [0.5, "#1e222d"], [1, UP]], showscale=False,
            text=[[f"{v:+.0%}" if pd.notna(v) else "" for v in row] for row in ydf.values],
            texttemplate="%{text}", textfont=dict(size=13), xgap=3, ygap=3,
            hovertemplate="%{y} · %{x}: %{z:.1%}<extra></extra>"))
        fig.update_layout(height=90 + 52 * len(ydf), hovermode="closest")
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(side="top", showgrid=False, type="category")
        st.plotly_chart(fig, width="stretch")

    with tabs[5]:
        r_u = prices[[c for c in universe if c in prices.columns]].pct_change().dropna()
        ppy = P.periods_per_year(prices.index)
        chart_title("Quin risc vas prendre per cada euro guanyat?",
                    "Cap a la dreta = més sotracs; cap amunt = més rendiment. El millor lloc és a dalt a l'esquerra. "
                    "Els punts grisos són altres combinacions possibles dels mateixos productes.")
        fig = go.Figure()
        if r_u.shape[1] > 1:
            rp = P.random_portfolios(r_u, n=5000, rf=rf)
            fig.add_scatter(x=rp["vol"], y=rp["ret"], mode="markers", marker=dict(size=4, color="rgba(140,140,160,0.18)"),
                            hoverinfo="skip", showlegend=False)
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
                            marker=dict(size=24 if me else 15, color=color[n], line=dict(width=2.5, color="#000")),
                            hovertemplate=f"{n}<br>Risc: %{{x:.1%}}<br>Rendiment mitjà: %{{y:.1%}}<extra></extra>")
        offsets = [(70, -45), (70, 45), (-80, -40), (-80, 45), (110, -80), (110, 80), (-120, -80), (-120, 80), (0, -95)]
        for i, n in enumerate(sorted(pts, key=lambda k: pts[k][1], reverse=True)):
            ax, ay = offsets[i % len(offsets)]
            fig.add_annotation(x=pts[n][0], y=pts[n][1], ax=ax, ay=ay, showarrow=True, arrowhead=0,
                               arrowcolor=color[n], arrowwidth=1.5, standoff=8,
                               text=f"<b>{vname(n)}</b>" if n == USER else vname(n),
                               font=dict(size=14 if n == USER else 12, color=color[n]),
                               bgcolor="rgba(19,23,34,0.9)", borderpad=2)
        fig.update_layout(height=520, hovermode="closest", margin=dict(r=40))
        fig.update_xaxes(title="Risc: volatilitat anual →", tickformat=".0%", showgrid=True, gridcolor=GRID)
        fig.update_yaxes(title="Rendiment mitjà anual →", tickformat=".0%")
        st.plotly_chart(fig, width="stretch")

    with tabs[6]:
        cc = [c for c in prices.columns if c != "CASH"]
        if len(cc) > 1:
            corr = P.correlation(prices[cc])
            sh = [short(c) for c in corr.columns]
            z = corr.values.copy()
            z[np.triu_indices_from(z)] = np.nan
            chart_title("Quins productes es mouen junts?",
                        "1 = pugen i baixen alhora · 0 = no tenen relació · −1 = fan el contrari. Combinar productes "
                        "poc relacionats (blau) redueix el risc.")
            fig = go.Figure(go.Heatmap(
                z=z[1:, :-1], x=sh[:-1], y=sh[1:], zmin=-1, zmax=1, zmid=0,
                colorscale=[[0, BLUE], [0.5, "#1e222d"], [1, DOWN]], showscale=False, xgap=3, ygap=3,
                text=[[f"{v:.2f}".replace(".", ",") if pd.notna(v) else "" for v in row] for row in z[1:, :-1]],
                texttemplate="%{text}", textfont=dict(size=14), hovertemplate="%{y} i %{x}: %{z:.2f}<extra></extra>"))
            fig.update_layout(height=120 + 60 * (len(cc) - 1), hovermode="closest")
            fig.update_yaxes(showgrid=False, autorange="reversed")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Calen almenys dos productes.")

    with tabs[7]:
        PCT_COLS = ["Rendibilitat total", "Rendibilitat anual (CAGR)", "Volatilitat anual", "Caiguda màxima",
                    "VaR 95% diari", "CVaR 95% diari", "Millor any", "Pitjor any", "Supera la teva (finestres d'1 any)"]
        t = table.drop(columns="hindsight")
        t.index = [vname(n) for n in t.index]
        fmt = {c: "{:.1%}" for c in PCT_COLS}
        fmt.update({"Valor final": "{:,.0f}", "Sharpe": "{:.2f}", "Sortino": "{:.2f}", "Calmar": "{:.2f}",
                    "Comissions (€)": "{:,.2f}"})
        st.dataframe(t.style.format(decimal=",", thousands=".", formatter=fmt, na_rep="—"), width="stretch")
        with st.popover("Què vol dir cada indicador?"):
            st.markdown("""
- **CAGR**: creixement anual mitjà compost.
- **Volatilitat**: desviació típica anualitzada dels rendiments diaris.
- **Sharpe / Sortino**: rendiment per unitat de risc (Sortino només compta el risc a la baixa).
- **Calmar**: CAGR / caiguda màxima.
- **VaR / CVaR 95 %**: pèrdua diària que només se supera el 5 % dels dies / pèrdua mitjana d'aquests dies.
- **Supera la teva**: % de períodes d'un any en què l'alternativa guanya la teva cartera.
""")

    with tabs[8]:
        st.markdown("##### D'on surten les dades i com es poden comprovar")
        src = pd.DataFrame([{"Producte": prod(k)["name"], "ISIN": prod(k)["isin"], "Font de preus": src_name(k),
                             "Primera dada": md.raw[k].index[0].date() if k in md.raw else "—",
                             "Última dada": md.raw[k].index[-1].date() if k in md.raw else "—",
                             "Fitxa (TER)": prod(k).get("ter_src") or ""} for k in prices.columns])
        st.dataframe(src, width="stretch", hide_index=True,
                     column_config={"Fitxa (TER)": st.column_config.LinkColumn(display_text="obrir")})
        st.caption("Preus de tancament diaris de Yahoo Finance (ajustats per dividends) o, per als fons i els valors "
                   "que no són a Yahoo, del Financial Times (markets.ft.com). Els productes en dòlars es passen a euros amb el tipus de canvi oficial de la Fed (FRED DEXUSEU).")
        if st.toggle("Contrastar amb fonts independents (FRED, Banc d'Espanya, BCE, Banc Mundial, Financial Times)",
                     help="Tarda uns segons: descarrega els índexs de referència d'una segona font."):
            refs = [prod(k).get("ref") for k in prices.columns if prod(k).get("ref")]
            vkeys = list(dict.fromkeys([k for k in prices.columns if prod(k).get("check")] + refs +
                                       [k for k in prices.columns if prod(k).get("ft") and prod(k).get("yahoo")] +
                                       [k for k in prices.columns if prod(k).get("ref")]))
            if vkeys:
                checks, track = get_verification(tuple(vkeys), catalog_for(vkeys))
                icon = {"coincideix": ":green[:material/check_circle:]", "diferències petites": ":orange[:material/error:]",
                        "revisar": ":red[:material/cancel:]"}
                chk = pd.DataFrame(checks)
                if not chk.empty:
                    st.markdown("**1. Cada sèrie contra una segona font (mes a mes)**")
                    ccols = st.columns(min(len(chk), 4))
                    for i, r in chk.iterrows():
                        with ccols[i % len(ccols)].container(border=True):
                            st.markdown(f"**{icon.get(r['status'], ':gray[:material/help:]')} {r['Actiu']}**")
                            if pd.notna(r.get("median")):
                                st.caption(f"{r['Font de contrast']}\n\nDif. mediana {r['median']:.2%} · màx. {r['max']:.2%}")
                            else:
                                st.caption(r["status"])
                if not track.empty:
                    st.markdown("**2. Cada ETF segueix el seu índex?** (rendiments mensuals en euros)")
                    st.dataframe(track.style.format(decimal=",", thousands=".", formatter={"Correlació mensual": "{:.3f}", "Rend. anual producte": "{:.2%}",
                                                     "Rend. anual índex (sense dividends)": "{:.2%}"}),
                                 width="stretch", hide_index=True)
                    st.caption("Una correlació propera a 1 vol dir que el producte reprodueix l'índex. El producte "
                               "rendeix una mica més perquè inclou els dividends (l'índex de preus no) menys el TER.")
            else:
                st.info("Cap dels productes de la cartera té una segona font gratuïta (ETF de Món, Europa, "
                        "Emergents i bons). Es poden comprovar a la fitxa de cada producte.")
        st.download_button("Descarregar preus (CSV)", prices.to_csv().encode(),
                           file_name=f"preus_{prices.index[0].date()}_{prices.index[-1].date()}.csv", mime="text/csv")
    nav(2)
    st.stop()

# =========================================================================== #
# 4 · CONCLUSIONS
# =========================================================================== #
if STEP == 3:
    st.subheader("Conclusions: què n'hem après i què pots repetir")
    st.caption(f"Del {mes(x0)} al {mes(x1)}, amb {broker.name}, {money(initial)} i rebalanceig "
               f"{ss.profile['rebalance'].lower()}. Són conclusions automàtiques a partir de les dades: llegeix-les "
               "com a pistes per analitzar, no com a recomanacions.")
    ret_col = "Rendibilitat total" if SHORT else "Rendibilitat anual (CAGR)"
    ret_txt = "en el període" if SHORT else "l'any"
    by_val = table.sort_values("Valor final", ascending=False)
    by_sh = table.sort_values("Sharpe", ascending=False)
    by_dd = table.sort_values("Caiguda màxima", ascending=False)
    pos_user = list(by_val.index).index(USER) + 1

    def comp_mix(w: dict) -> dict:
        out = {}
        for k, v in w.items():
            c = allp[k]["cat"]
            out[c] = out.get(c, 0) + v
        return out

    mixes = {n: comp_mix(vw[n]) for n in table.index}

    # 1. Resultat
    st.markdown("### 1. Com ha anat")
    c1, c2, c3 = st.columns(3)
    c1.metric("La teva cartera", money(um["Valor final"]), f"{pct(um[ret_col])} {ret_txt}", border=True)
    c2.metric("Posició al rànquing (diners)", f"{pos_user}a de {len(table)}", border=True)
    c3.metric("Pitjor caiguda", pct(um["Caiguda màxima"]), border=True, delta_color="off")
    w1 = by_val.index[0]
    st.markdown(
        f"- **Més diners**: **{w1}** ({money(by_val.iloc[0]['Valor final'])}, "
        f"{pct(by_val.iloc[0][ret_col])} {ret_txt}).\n"
        f"- **Millor relació rendiment/risc**: **{by_sh.index[0]}** "
        f"(Sharpe {num(by_sh.iloc[0]['Sharpe'])}; la teva {num(um['Sharpe'])}).\n"
        f"- **Menys patiment**: **{by_dd.index[0]}** "
        f"(caiguda màxima {pct(by_dd.iloc[0]['Caiguda màxima'])}; la teva {pct(um['Caiguda màxima'])}).")

    # 2. Per què
    st.markdown("### 2. Per què s'ha comportat així")
    contrib = P.contributions(prices, weights)
    tot = contrib.sum()
    fig = go.Figure(go.Bar(x=contrib.values, y=[short(k) for k in contrib.index], orientation="h",
                           marker_color=[UP if v >= 0 else DOWN for v in contrib.values],
                           text=[f"{v:+.1%}".replace(".", ",") for v in contrib.values], textposition="outside",
                           hovertemplate="%{y}: %{x:.1%}<extra></extra>"))
    fig.update_layout(height=80 + 45 * len(contrib), hovermode="closest", showlegend=False, margin=dict(t=10, r=60))
    fig.update_xaxes(tickformat=".0%", zeroline=True, zerolinecolor="#999")
    best_k, worst_k = contrib.idxmax(), contrib.idxmin()
    st.caption(f"Quants punts de la rendibilitat total ({pct(tot)}, sense rebalanceig ni comissions) ha aportat cada "
               "producte. Aportació = pes inicial × el que ha pujat o baixat el producte.")
    st.plotly_chart(fig, width="stretch")
    rows_mix = []
    for n in by_val.index:
        mx = mixes[n]
        rows_mix.append({"Cartera": f"{n}", "Renda variable": mx.get("Renda variable", 0),
                         "Renda fixa": mx.get("Renda fixa", 0), "Or": mx.get("Or", 0),
                         "Cripto": mx.get("Cripto", 0), "Efectiu": mx.get("Efectiu", 0),
                         ret_col: table.loc[n, ret_col], "Caiguda màxima": table.loc[n, "Caiguda màxima"]})
    mixdf = pd.DataFrame(rows_mix).set_index("Cartera")
    topn = max(1, len(mixdf) // 3)
    top_mix, bot_mix = mixdf.iloc[:topn].mean(), mixdf.iloc[-topn:].mean()
    def pp(x: float) -> str:
        return f"{x * 100:+.1f} punts".replace(".", ",")

    lines = [f"- El producte que més ha empès és **{short(best_k)}** ({pp(contrib[best_k])} dels {pct(tot)} totals)"
             + (f" i el que més ha frenat, **{short(worst_k)}** ({pp(contrib[worst_k])})" if contrib[worst_k] < 0 else
                f"; el que menys ha aportat, **{short(worst_k)}** ({pp(contrib[worst_k])})") + "."]
    for cat_name, col in (("cripto", "Cripto"), ("renda variable", "Renda variable"), ("renda fixa", "Renda fixa"),
                          ("or", "Or")):
        d = top_mix[col] - bot_mix[col]
        if abs(d) >= 0.05:
            lines.append(f"- Les carteres que més han guanyat tenien de mitjana **{pct(top_mix[col], 0)} en {cat_name}**, "
                         f"i les que menys, **{pct(bot_mix[col], 0)}**: en aquest període, "
                         f"{'més' if d > 0 else 'menys'} {cat_name} ha anat bé.")
    rmix = mixdf[[ret_col, "Caiguda màxima"]]
    if len(rmix) > 2 and rmix[ret_col].std() > 0:
        cor = rmix[ret_col].corr(rmix["Caiguda màxima"])
        if pd.notna(cor) and cor < -0.5:
            lines.append("- Les carteres que més han guanyat també són les que més han caigut en el pitjor moment: "
                         "**més rendiment ha vingut amb més risc**.")
    st.markdown("\n".join(lines))
    with st.expander("Composició per tipus d'actiu de cada cartera (ordenades per diners al final)"):
        st.dataframe(mixdf.style.format(decimal=",", thousands=".", formatter={c: "{:.0%}" for c in mixdf.columns}), width="stretch")
    if len([c for c in prices.columns if c != "CASH"]) > 1:
        cc = [c for c in prices.columns if c != "CASH"]
        corr = P.correlation(prices[cc])
        tri = corr.where(~np.triu(np.ones(corr.shape, dtype=bool))).stack()
        a, b = tri.idxmin()
        corr_txt = f"{tri.min():.2f}".replace(".", ",")
        st.markdown(f"- Els productes que menys es mouen junts són **{short(a)}** i **{short(b)}** "
                    f"(correlació {corr_txt}). Combinar-los és el que redueix el risc de la cartera (diversificació).")

    # 3. Comissions
    st.markdown("### 3. El paper de les comissions")
    bres = {}
    for bk, b in C.BROKERS.items():
        s_b, c_b = P.simulate(prices, weights, rebalance, initial, b, allp, float(ss.profile["crypto_pct"]) / 100)
        bres[b.name] = (s_b.iloc[-1], sum(c_b.values()))
    cheapest = min((k for k in bres if "Sense" not in k), key=lambda k: bres[k][1])
    dear = max((k for k in bres if "Sense" not in k), key=lambda k: bres[k][1])
    st.markdown(f"- Amb **{broker.name}** hauries pagat **{money2(um['Comissions (€)'])}** en comissions.\n"
                f"- El bròker més barat per a aquesta cartera hauria estat **{cheapest}** "
                f"({money2(bres[cheapest][1])}) i el més car **{dear}** ({money2(bres[dear][1])}): "
                f"una diferència de **{money(bres[cheapest][0] - bres[dear][0])}** al final.\n"
                f"- A més, el TER mitjà dels productes és del **{pct(PR.weighted_ter(weights, allp), 2)} l'any** "
                "(ja inclòs als preus). Com més rebalanceigs i més productes en borses estrangeres, més comissions.")

    # 4. Prova de futur
    st.markdown("### 4. Es pot repetir el patró guanyador? Prova de futur")
    wf = P.walk_forward(prices, universe, rf)
    if wf:
        mid = wf["mid"]
        test_user = P.metrics(P.backtest(prices.loc[mid:], weights, rebalance))
        eq = {k: 1 / len(universe) for k in universe}
        test_eq = P.metrics(P.backtest(prices.loc[mid:], eq, rebalance))
        rr = []
        for lab in ("Màxim Sharpe", "Mínima volatilitat"):
            d = wf[lab]
            rr.append({"Cartera": f"{lab} (triada amb la 1a meitat)",
                       "1a meitat (coneguda)": d["train"]["Rendibilitat anual (CAGR)"],
                       "2a meitat (futur)": d["test"]["Rendibilitat anual (CAGR)"],
                       "Caiguda 2a meitat": d["test"]["Caiguda màxima"],
                       "Composició": P.describe_weights(d["weights"], {k: short(k) for k in d["weights"]})})
        rr.append({"Cartera": "La teva cartera", "1a meitat (coneguda)": np.nan,
                   "2a meitat (futur)": test_user["Rendibilitat anual (CAGR)"], "Caiguda 2a meitat": test_user["Caiguda màxima"]})
        rr.append({"Cartera": "Equiponderada", "1a meitat (coneguda)": np.nan,
                   "2a meitat (futur)": test_eq["Rendibilitat anual (CAGR)"], "Caiguda 2a meitat": test_eq["Caiguda màxima"]})
        st.caption(f"Partim el període en dues meitats. Amb les dades fins al {mid:%d/%m/%Y} triem la «millor» cartera i "
                   "mirem què hauria fet després, quan encara no se sabia. És el que passaria si avui copiessis el patró "
                   "guanyador del passat. (Rendiments anuals, sense comissions.)")
        st.dataframe(pd.DataFrame(rr).set_index("Cartera").style.format(decimal=",", thousands=".", formatter=
            {"1a meitat (coneguda)": "{:.1%}", "2a meitat (futur)": "{:.1%}", "Caiguda 2a meitat": "{:.1%}"}, na_rep="—"),
            width="stretch")
        ms = wf["Màxim Sharpe"]
        kept = ms["test"]["Rendibilitat anual (CAGR)"] >= 0.5 * ms["train"]["Rendibilitat anual (CAGR)"]
        st.markdown(f"- La cartera de màxim Sharpe va fer **{pct(ms['train']['Rendibilitat anual (CAGR)'])}** l'any quan "
                    f"es va triar i **{pct(ms['test']['Rendibilitat anual (CAGR)'])}** després. "
                    + ("El patró **s'ha mantingut força** en aquest cas." if kept else
                       "El patró **no s'ha repetit**: el que va ser el millor en el passat no ho va ser després."))
    else:
        st.info("Per a la prova de futur calen almenys dos productes i uns dos anys de dades.")

    # 5. Lliçons
    st.markdown("### 5. Què tenir en compte per invertir en el futur")
    lessons = []
    if um["Caiguda màxima"] < -0.3:
        lessons.append(f"La teva cartera va arribar a perdre un {pct(-um['Caiguda màxima'], 0)}. Pregunta't si "
                       f"l'hauries aguantat sense vendre (el teu perfil és **{ss.profile.get('risk', '—').lower()}**).")
    if mixes[USER].get("Cripto", 0) > 0:
        nc = table.loc["Sense cripto"] if "Sense cripto" in table.index else None
        if nc is not None:
            lessons.append(f"La cripto ({pct(mixes[USER]['Cripto'], 0)} de la cartera) va canviar el resultat de "
                           f"{money(nc['Valor final'])} (sense) a {money(um['Valor final'])} (amb), i la caiguda màxima de "
                           f"{pct(nc['Caiguda màxima'], 0)} a {pct(um['Caiguda màxima'], 0)}. Petits % de cripto mouen molt "
                           "el resultat en tots dos sentits.")
    if "Paritat de risc" in table.index and table.loc["Paritat de risc", "Sharpe"] > um["Sharpe"]:
        lessons.append("Repartir el risc (paritat de risc) hauria donat més rendiment per unitat de risc que la teva "
                       "cartera: és una regla que no depèn de saber el futur.")
    lessons += ["Les carteres optimitzades (\\*) són les millors **a posteriori**: la prova de futur mostra si el patró "
                "es manté. Prioritza regles simples (diversificar, rebalancejar, comissions baixes).",
                "Tria productes amb TER baix i un bròker barat per a la teva manera d'invertir: són l'únic rendiment "
                "segur.",
                "Rendiments passats no garanteixen rendiments futurs. Eina educativa, no és assessorament financer."]
    st.markdown("\n".join(f"{i}. {t}" for i, t in enumerate(lessons, 1)))

    # Desar
    st.markdown("### Desa aquesta cartera")
    st.caption("Desa-la per tornar-hi o per **seguir-la en viu**: a «Les meves carteres» veuràs com va des d'avui "
               "amb preus reals.")
    s1, s2, s3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    pname = s1.text_input("Nom de la cartera", value=f"Cartera {len(ss.store['portfolios']) + 1}")
    start_opt = s2.selectbox("Seguir des de", ["Avui (en viu)", f"L'inici de l'anàlisi ({x0:%d/%m/%Y})"])
    if s3.button("Desar", type="primary", width="stretch"):
        ss.store["portfolios"].append({
            "name": pname, "created": str(date.today()),
            "start": str(date.today()) if start_opt.startswith("Avui") else str(x0.date()),
            "weights": {k: float(v) for k, v in P.normalize(weights).items()},
            "custom": {k: v for k, v in ss.custom.items() if k in weights},
            "broker": broker.key, "initial": initial, "rebalance": ss.profile["rebalance"],
            "analysis": {"from": str(x0.date()), "to": str(x1.date()), "cagr": float(um["Rendibilitat anual (CAGR)"]),
                         "max_dd": float(um["Caiguda màxima"]), "sharpe": float(um["Sharpe"]),
                         "rank": f"{pos_user}/{len(table)}"}})
        persist()
        ss.msg = f"Desat: {pname}."
        st.rerun()
    nav(3)
    st.stop()

# =========================================================================== #
# 5 · LES MEVES CARTERES
# =========================================================================== #
st.subheader("Les meves carteres")
if S.on_cloud():
    st.info("Les carteres i el perfil es desen **en aquest navegador**: quan tornis a entrar des d'aquest mateix "
            "ordinador o mòbil, hi seran. Si vols fer-les servir en un altre dispositiu o fer-ne una còpia de "
            "seguretat, descarrega-les i torna-les a pujar.", icon=":material/lightbulb:")
else:
    st.caption(f"Es desen al teu ordinador, a `{S.FILE.relative_to(Path(__file__).resolve().parent)}`.")

d1, d2 = st.columns(2)
d1.download_button("Descarregar les meves carteres (JSON)", S.dumps({**ss.store, "profile": ss.profile}).encode(),
                   file_name="carteralab.json", mime="application/json", width="stretch")
up = d2.file_uploader("Pujar un fitxer de carteres", type="json", label_visibility="collapsed")
if up is not None and ss.get("_uploaded") != up.file_id:
    try:
        data = S.parse(up.getvalue())
        ss.store["portfolios"] += data["portfolios"]
        ss.profile.update(data.get("profile") or {})
        ss._uploaded = up.file_id
        persist()
        ss.msg = f"Carregat: {len(data['portfolios'])} carteres."
        st.rerun()
    except Exception as e:  # noqa: BLE001
        st.error(f"No s'ha pogut llegir el fitxer: {e}")

saved = ss.store["portfolios"]
if not saved:
    st.info("Encara no has desat cap cartera. Crea-la al pas 2 i desa-la al pas 4 (Conclusions).")
    nav(4)
    st.stop()


def load_saved(i: int) -> None:
    p = saved[i]
    ss.custom.update(p.get("custom") or {})
    for k in list(ss.port):
        ss.pop(f"w_{k}", None)
    ss.port = _distribute(list(p["weights"]), 100, p["weights"])
    ss.profile.update(broker=p.get("broker", ss.profile["broker"]), initial=p.get("initial", ss.profile["initial"]),
                      rebalance=p.get("rebalance", ss.profile["rebalance"]))
    ss.variant = {}
    _sync_widgets()
    go_step(1)
    ss.msg = f"Carregat: {p['name']}."


def delete_saved(i: int) -> None:
    saved.pop(i)
    persist()


live_rows, live_series = [], {}
for i, p in enumerate(saved):
    for k, v in (p.get("custom") or {}).items():
        ss.custom.setdefault(k, v)
    keys = [k for k in p["weights"] if k in all_products()]
    if not keys:
        continue
    with st.container(border=True):
        h1, h2, h3 = st.columns([4, 1, 1], vertical_alignment="center")
        b = C.BROKERS.get(p.get("broker", "none"), C.NONE)
        h1.markdown(f"**{p['name']}** · creada el {pd.Timestamp(p['created']):%d/%m/%Y} · {b.name} · "
                    f"{money(p.get('initial', 10000))}")
        h2.button("Obrir", key=f"open_{i}", on_click=load_saved, args=(i,), width="stretch",
                  help="Carrega-la al pas 2 per analitzar-la o canviar-la.")
        h3.button("Esborrar", key=f"del_{i}", on_click=delete_saved, args=(i,), width="stretch")
        st.caption(" · ".join(f"{short(k)} {v:.0%}" for k, v in sorted(p["weights"].items(), key=lambda x: -x[1])))
        md = load(keys, f"saved{i}")
        if md is None:
            continue
        start = pd.Timestamp(p["start"])
        px = md.prices.loc[md.prices.index >= start]
        a = p.get("analysis")
        if a:
            st.caption(f"Quan la vas analitzar ({pd.Timestamp(a['from']):%m/%Y}–{pd.Timestamp(a['to']):%m/%Y}): "
                       f"{pct(a['cagr'])} l'any, caiguda màxima {pct(a['max_dd'])}, rànquing {a['rank']}.")
        if len(px) < 2:
            st.info(f"En viu des del {start:%d/%m/%Y}. Encara no hi ha cap tancament nou: el primer resultat "
                    f"sortirà quan hi hagi preus posteriors (últim preu disponible: {md.prices.index[-1]:%d/%m/%Y}).")
            continue
        s, c = P.simulate(px, p["weights"], REB.get(p.get("rebalance", "Anual")), float(p.get("initial", 10000)), b,
                          all_products(), float(ss.profile["crypto_pct"]) / 100)
        live_series[p["name"]] = s
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Valor avui", money(s.iloc[-1]), pct(s.iloc[-1] / float(p.get("initial", 10000)) - 1), border=True)
        m2.metric("Des del", f"{s.index[0]:%d/%m/%Y}", f"{(s.index[-1] - s.index[0]).days} dies", delta_color="off",
                  delta_arrow="off", border=True)
        m3.metric("Pitjor caiguda", pct(P.drawdown(s).min()), delta_color="off", border=True)
        m4.metric("Comissions pagades", money2(sum(c.values())), border=True)
        fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines", line=dict(color=BLUE, width=2.5),
                                   fill="tozeroy", fillcolor="rgba(41,98,255,0.12)", hovertemplate="%{y:,.0f} €"))
        fig.add_hline(y=float(p.get("initial", 10000)), line_dash="dot", line_color="#888")
        fig.update_layout(height=220, margin=dict(t=10, b=10), showlegend=False)
        fig.update_yaxes(range=[s.min() * 0.97, s.max() * 1.03], ticksuffix=" €", tickformat=",.0f")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

if len(live_series) > 1:
    st.markdown("#### Totes juntes (base 100 al seu inici)")
    fig = go.Figure()
    for i, (n, s) in enumerate(live_series.items()):
        fig.add_scatter(x=s.index, y=s / s.iloc[0] * 100, name=n, mode="lines",
                        line=dict(color=PALETTE[i % len(PALETTE)], width=2.5))
    fig.update_layout(height=380, legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom"))
    st.plotly_chart(fig, width="stretch")
nav(4)

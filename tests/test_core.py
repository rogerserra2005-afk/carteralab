"""Proves del motor de càlcul. Usen sèries inventades NOMÉS per comprovar
que les fórmules són correctes (l'app sempre fa servir dades reals)."""
import numpy as np
import pandas as pd
import pytest

from core import data, portfolio as pf

IDX = pd.bdate_range("2020-01-01", "2024-12-31")


def geo(rate, idx=IDX):
    t = np.arange(len(idx))
    return pd.Series((1 + rate) ** t, index=idx)


def test_buy_and_hold_matches_manual():
    px = pd.DataFrame({"A": geo(0.001), "B": geo(-0.0005)})
    v = pf.backtest(px, {"A": 60, "B": 40}, None, 1000)
    manual = 1000 * (0.6 * px.A / px.A.iloc[0] + 0.4 * px.B / px.B.iloc[0])
    assert np.allclose(v.values, manual.values)


def test_rebalance_keeps_weights_and_value_continuity():
    rng = np.random.default_rng(0)
    px = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.02, (len(IDX), 2)), axis=0)),
                      index=IDX, columns=["A", "B"])
    v = pf.backtest(px, {"A": .5, "B": .5}, "M", 1000)
    assert len(v) == len(px) and v.index.equals(px.index)
    # rendiment diari = mitjana ponderada amb pesos que es reinicien cada mes
    r = v.pct_change().dropna()
    assert np.isfinite(r).all() and v.iloc[0] == pytest.approx(1000)
    # el primer dia de cada mes els pesos tornen a ser 50/50
    first_day = px.index[px.index.to_period("M") != px.index.shift(1, freq="B").to_period("M")][5]  # últim dia del mes
    nxt = px.index[px.index.get_loc(first_day) + 1]
    exp = 0.5 * (px.A[nxt] / px.A[first_day]) + 0.5 * (px.B[nxt] / px.B[first_day])
    assert v[nxt] / v[first_day] == pytest.approx(exp)


def test_metrics_constant_growth():
    s = pd.Series(np.linspace(0, 1, len(IDX)), index=IDX)
    s = 100 * 2 ** s  # es duplica en tot el període
    m = pf.metrics(s)
    years = (IDX[-1] - IDX[0]).days / 365.25
    assert m["Rendibilitat total"] == pytest.approx(1.0)
    assert m["Rendibilitat anual (CAGR)"] == pytest.approx(2 ** (1 / years) - 1)
    assert m["Caiguda màxima"] == pytest.approx(0.0)


def test_drawdown():
    s = pd.Series([100, 120, 60, 90, 130.0], index=IDX[:5])
    assert pf.drawdown(s).min() == pytest.approx(-0.5)


def test_variants():
    rng = np.random.default_rng(1)
    cols = ["SP500", "IBEX", "BTC", "ETH", "GOLD"]
    px = pd.DataFrame(np.exp(np.cumsum(rng.normal(0.0003, 0.015, (len(IDX), 5)), axis=0)),
                      index=IDX, columns=cols)
    user = {"SP500": 50, "IBEX": 30, "BTC": 10, "GOLD": 10}
    vs = pf.build_variants(user, px, crypto=["BTC", "ETH"])
    names = [v.name for v in vs]
    assert names[0] == "La teva cartera"
    assert "Sense cripto" in names and "20% en cripto" in names and "10% en cripto" not in names
    for v in vs:
        assert sum(v.weights.values()) == pytest.approx(1)
    v20 = next(v for v in vs if v.name == "20% en cripto")
    assert v20.weights["BTC"] == pytest.approx(0.20)  # l'usuari només tenia BTC
    assert v20.weights["SP500"] / v20.weights["IBEX"] == pytest.approx(50 / 30)


def test_compare_sources():
    idx = pd.bdate_range("2018-01-01", "2023-12-31")
    a = geo(0.0004, idx)
    assert data.compare_sources(a, a * 1.002)["status"] == "coincideix"
    assert data.compare_sources(a, a * 1.2)["status"] == "revisar"


def test_load_market_data_offline(monkeypatch):
    idx = pd.bdate_range("2017-11-09", "2024-06-28")
    cal7 = pd.date_range("2014-09-17", "2024-06-30")
    series = {"^GSPC": geo(0.0004, idx), "^IBEX": geo(0.0001, idx), "BTC-USD": geo(0.001, cal7),
              "ETH-USD": geo(0.001, pd.date_range("2017-11-09", "2024-06-30")), "GC=F": geo(0.0003, idx)}
    fx = pd.Series(1.1, index=pd.bdate_range("2000-01-03", "2024-06-28"))
    monkeypatch.setattr(data, "fetch_yahoo", lambda t, start="": fx if t == "EURUSD=X" else series[t])
    monkeypatch.setattr(data, "fetch_fred", lambda sid: fx if sid == "DEXUSEU" else series["BTC-USD"])
    monkeypatch.setattr(data, "fetch_bde", lambda s: (_ for _ in ()).throw(RuntimeError("down")))
    monkeypatch.setattr(data, "fetch_worldbank_gold", lambda: series["GC=F"])
    md = data.load_market_data(data.DEFAULT_ASSETS + ["CASH"])
    assert list(md.prices.columns) == data.DEFAULT_ASSETS + ["CASH"]
    assert md.prices.index[0] == pd.Timestamp("2017-11-09")
    assert md.prices.notna().all().all()
    # conversió a EUR: S&P en EUR = USD / 1.1
    assert md.prices["SP500"].iloc[0] == pytest.approx(series["^GSPC"]["2017-11-09"] / 1.1)
    st = {c["Actiu"]: c["status"] for c in md.checks}
    assert st["IBEX 35"] == "font no disponible"


# --------------------------------------------------------------------------- #
# Comissions i simulació amb costos
# --------------------------------------------------------------------------- #
from core import costs as C, products as PR  # noqa: E402


def test_fee_rules():
    xetra_etf = {"market": "XETRA", "kind": "ETF", "ccy": "EUR"}
    bme_etf = {"market": "BME", "kind": "ETF", "ccy": "EUR"}
    usd_etc = {"market": "LSE", "kind": "ETC", "ccy": "USD"}
    fund = {"market": "FUND", "kind": "Fons indexat", "ccy": "EUR"}
    assert C.trade_cost(C.DEGIRO, 5000, xetra_etf) == pytest.approx(3.0)
    assert C.trade_cost(C.DEGIRO, 1000, usd_etc) == pytest.approx(3.0 + 2.5)          # + 0,25 % de divisa
    assert C.trade_cost(C.MYINVESTOR, 100, xetra_etf) == pytest.approx(1.0)           # mínim 1 €
    assert C.trade_cost(C.MYINVESTOR, 10_000, xetra_etf) == pytest.approx(12.0)       # 0,12 %
    assert C.trade_cost(C.MYINVESTOR, 50_000, xetra_etf) == pytest.approx(25.0)       # màxim 25 €
    assert C.trade_cost(C.MYINVESTOR, 5000, fund) == 0
    assert C.trade_cost(C.CAIXABANK, 1000, bme_etf) == pytest.approx(10.0)            # mínim 10 €
    assert C.trade_cost(C.CAIXABANK, 10_000, bme_etf) == pytest.approx(65.0)          # 0,65 %
    assert C.trade_cost(C.CAIXABANK, 10_000, xetra_etf) == pytest.approx(36.0)        # internacional < 15.000 €
    assert C.trade_cost(C.CAIXABANK, 20_000, xetra_etf) == pytest.approx(50.0)        # 0,25 %
    assert C.CAIXABANK.custody(1000, bme_etf) == pytest.approx(6.0)                   # mínim semestral
    assert C.CAIXABANK.custody(10_000, xetra_etf) == pytest.approx(40.0)
    assert C.DEGIRO.connectivity_year(10_000, {"XETRA", "BME", "LSE"}) == pytest.approx(5.0)


def test_simulate_costs_reduce_value_and_match_without_broker():
    rng = np.random.default_rng(1)
    px = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.01, (len(IDX), 2)), axis=0)), index=IDX, columns=["A", "B"])
    prods = {"A": {"market": "XETRA", "kind": "ETF", "ccy": "EUR"}, "B": {"market": "BME", "kind": "ETF", "ccy": "EUR"}}
    free, c0 = pf.simulate(px, {"A": .6, "B": .4}, "Y", 10_000, C.NONE, prods)
    assert np.allclose(free.values, pf.backtest(px, {"A": .6, "B": .4}, "Y", 10_000).values)
    assert sum(c0.values()) == 0
    paid, c1 = pf.simulate(px, {"A": .6, "B": .4}, "Y", 10_000, C.DEGIRO, prods)
    assert c1["Compra inicial"] == pytest.approx(6.0)
    assert c1["Connectivitat"] > 0 and c1["Rebalanceigs"] > 0
    assert paid.iloc[-1] < free.iloc[-1]
    # sense rebalanceig, la diferència és exactament la compra inicial + connectivitat (aprox.)
    bh, c2 = pf.simulate(px, {"A": .6, "B": .4}, None, 10_000, C.MYINVESTOR, prods)
    assert c2["Rebalanceigs"] == 0 and c2["Compra inicial"] == pytest.approx(7.2 + 4.8)


def test_products_catalog_is_complete():
    for k, p in PR.PRODUCTS.items():
        for f in ("name", "manager", "isin", "yahoo", "market", "cat", "zone", "kind", "ccy"):
            assert f in p, (k, f)
        if p["kind"] in ("ETF", "ETC", "Fons indexat"):
            assert len(p["isin"]) == 12 and p["ter"] is not None and p["ter_src"]
    for zone, pid in PR.DEFAULT_BY_ZONE.items():
        assert PR.PRODUCTS[pid]["zone"] == zone

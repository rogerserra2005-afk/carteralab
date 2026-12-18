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

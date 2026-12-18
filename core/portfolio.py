"""Motor de càlcul: simulació històrica (backtest), indicadors de risc i rendibilitat
i generació de carteres alternatives.

Totes les funcions treballen amb un DataFrame de preus (una columna per actiu,
índex de dates, mateixa moneda per a tots) i un diccionari de pesos {actiu: pes}
que suma 1.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

REBALANCE_RULES = {
    "Mai (comprar i mantenir)": None,
    "Mensual": "M",
    "Trimestral": "Q",
    "Anual": "Y",
}


# --------------------------------------------------------------------------- #
# Utilitats de pesos
# --------------------------------------------------------------------------- #
def normalize(weights: dict[str, float]) -> dict[str, float]:
    """Elimina pesos nuls/negatius i fa que sumin 1."""
    w = {k: float(v) for k, v in weights.items() if v and v > 0}
    total = sum(w.values())
    if total <= 0:
        raise ValueError("La cartera ha de tenir almenys un actiu amb pes positiu.")
    return {k: v / total for k, v in w.items()}


def describe_weights(weights: dict[str, float], names: dict[str, str] | None = None) -> str:
    names = names or {}
    parts = [f"{names.get(k, k)} {v:.0%}" for k, v in sorted(weights.items(), key=lambda x: -x[1]) if v >= 0.005]
    return " · ".join(parts)


# --------------------------------------------------------------------------- #
# Backtest
# --------------------------------------------------------------------------- #
def backtest(prices: pd.DataFrame, weights: dict[str, float], rebalance: str | None = None,
             initial: float = 10_000.0) -> pd.Series:
    """Valor diari d'una cartera.

    rebalance: None (comprar i mantenir), 'M', 'Q' o 'Y'. Quan es rebalanceja, al
    tancament de l'últim dia de cada període es tornen a fixar els pesos objectiu.
    No inclou comissions ni impostos.
    """
    weights = normalize(weights)
    cols = list(weights)
    px = prices[cols].dropna()
    w = np.array([weights[c] for c in cols])

    if rebalance is None:
        rel = px / px.iloc[0]
        return (rel @ w * initial).rename("valor")

    period = px.index.to_period(rebalance)
    values = []
    v0 = initial
    base = px.iloc[0]
    for _, block in px.groupby(period, sort=True):
        seg = (block / base) @ w * v0
        values.append(seg)
        v0 = seg.iloc[-1]
        base = block.iloc[-1]
    out = pd.concat(values)
    return out.rename("valor")


# --------------------------------------------------------------------------- #
# Indicadors
# --------------------------------------------------------------------------- #
def periods_per_year(index: pd.DatetimeIndex) -> float:
    years = (index[-1] - index[0]).days / 365.25
    return (len(index) - 1) / years if years > 0 else 252.0


def drawdown(values: pd.Series) -> pd.Series:
    return values / values.cummax() - 1


def metrics(values: pd.Series, rf: float = 0.0) -> dict[str, float]:
    """Indicadors anualitzats d'una sèrie de valors. rf = tipus sense risc anual."""
    r = values.pct_change().dropna()
    ppy = periods_per_year(values.index)
    years = (values.index[-1] - values.index[0]).days / 365.25
    total = values.iloc[-1] / values.iloc[0] - 1
    cagr = (1 + total) ** (1 / years) - 1 if years > 0 else np.nan
    vol = r.std() * np.sqrt(ppy)
    rf_p = (1 + rf) ** (1 / ppy) - 1
    excess = r - rf_p
    sharpe = excess.mean() / r.std() * np.sqrt(ppy) if r.std() > 0 else np.nan
    downside = np.sqrt((np.minimum(excess, 0) ** 2).mean()) * np.sqrt(ppy)
    sortino = excess.mean() * ppy / downside if downside > 0 else np.nan
    dd = drawdown(values)
    max_dd = dd.min()
    calmar = cagr / abs(max_dd) if max_dd < 0 else np.nan
    var95 = -np.percentile(r, 5)
    cvar95 = -r[r <= np.percentile(r, 5)].mean()
    yearly = values.resample("YE").last()
    yearly = pd.concat([values.iloc[:1], yearly]).pct_change().dropna()
    yearly = yearly[yearly.index.year >= values.index[0].year]
    return {
        "Valor final": values.iloc[-1],
        "Rendibilitat total": total,
        "Rendibilitat anual (CAGR)": cagr,
        "Volatilitat anual": vol,
        "Caiguda màxima": max_dd,
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Calmar": calmar,
        "VaR 95% diari": var95,
        "CVaR 95% diari": cvar95,
        "Millor any": yearly.max() if len(yearly) else np.nan,
        "Pitjor any": yearly.min() if len(yearly) else np.nan,
    }


def rolling_win_rate(variant: pd.Series, base: pd.Series, window_days: int = 365) -> float:
    """% de finestres mòbils de `window_days` en què la variant supera la cartera base."""
    idx = variant.index
    n = int(round(window_days / 365.25 * periods_per_year(idx)))
    if n < 2 or n >= len(idx):
        return np.nan
    rv = variant.pct_change(n).dropna()
    rb = base.reindex(variant.index).pct_change(n).dropna()
    common = rv.index.intersection(rb.index)
    if len(common) == 0:
        return np.nan
    return float((rv[common] > rb[common]).mean())


# --------------------------------------------------------------------------- #
# Carteres alternatives
# --------------------------------------------------------------------------- #
@dataclass
class Variant:
    name: str
    weights: dict[str, float]
    note: str = ""
    hindsight: bool = False  # True si s'ha optimitzat amb dades del mateix període
    meta: dict = field(default_factory=dict)


def _set_crypto_share(w: dict[str, float], crypto: list[str], share: float,
                      default_split: dict[str, float]) -> dict[str, float]:
    held_crypto = {k: v for k, v in w.items() if k in crypto}
    rest = {k: v for k, v in w.items() if k not in crypto}
    split = normalize(held_crypto) if held_crypto else normalize(default_split)
    rest = normalize(rest) if rest else {}
    out = {k: v * (1 - share) for k, v in rest.items()}
    for k, v in split.items():
        out[k] = out.get(k, 0) + v * share
    return normalize(out)


def random_portfolios(returns: pd.DataFrame, n: int = 15_000, rf: float = 0.0,
                      seed: int = 42) -> pd.DataFrame:
    """Carteres aleatòries (Dirichlet) per dibuixar la frontera eficient i
    trobar les carteres de mínima volatilitat i màxim Sharpe (sense apalancament
    ni vendes en descobert)."""
    rng = np.random.default_rng(seed)
    k = returns.shape[1]
    ppy = periods_per_year(returns.index)
    mu = returns.mean().values * ppy
    cov = returns.cov().values * ppy
    W = rng.dirichlet(np.ones(k) * 0.6, size=n)
    W = np.vstack([W, np.eye(k)])  # inclou carteres d'un sol actiu
    ret = W @ mu
    vol = np.sqrt(np.einsum("ij,jk,ik->i", W, cov, W))
    with np.errstate(divide="ignore", invalid="ignore"):
        sharpe = np.where(vol > 0, (ret - rf) / vol, np.nan)
    df = pd.DataFrame(W, columns=returns.columns)
    df["ret"], df["vol"], df["sharpe"] = ret, vol, sharpe
    return df


def build_variants(user_w: dict[str, float], prices: pd.DataFrame, crypto: list[str],
                   rf: float = 0.0, optimize_universe: list[str] | None = None) -> list[Variant]:
    user_w = normalize(user_w)
    held = list(user_w)
    variants = [Variant("La teva cartera", user_w, "La cartera que has introduït.")]
    crypto_now = sum(v for k, v in user_w.items() if k in crypto)
    avail_crypto = [c for c in crypto if c in prices.columns]
    default_split = {c: 1 for c in avail_crypto} or {}

    # Sense cripto
    if 0 < crypto_now < 1:
        no_c = normalize({k: v for k, v in user_w.items() if k not in crypto})
        variants.append(Variant("Sense cripto", no_c,
                                "El pes en cripto es reparteix proporcionalment entre la resta d'actius."))
    # 10 % i 20 % cripto (proposta del tutor)
    if avail_crypto and crypto_now < 1:
        for share in (0.10, 0.20):
            if abs(crypto_now - share) > 0.005:
                variants.append(Variant(
                    f"{share:.0%} en cripto", _set_crypto_share(user_w, avail_crypto, share, default_split),
                    f"La cripto passa a ser el {share:.0%} de la cartera; la resta manté les proporcions."))
    # Equiponderada
    if len(held) > 1:
        variants.append(Variant("Equiponderada", {k: 1 / len(held) for k in held},
                                "El mateix pes per a cada actiu que ja tens."))
    # Paritat de risc
    rets = prices[held].pct_change().dropna()
    if len(held) > 1:
        sd = rets.std()
        inv = 1 / sd[sd > 0]  # un actiu sense risc (efectiu) no té paritat de risc definida
    if len(held) > 1 and len(inv) > 0:
        variants.append(Variant("Paritat de risc", normalize(inv.to_dict()),
                                "Pes inversament proporcional a la volatilitat de cada actiu.",
                                hindsight=True))
    # Optimitzades
    universe = optimize_universe or held
    universe = [u for u in universe if u in prices.columns]
    if len(universe) > 1:
        r_u = prices[universe].pct_change().dropna()
        rp = random_portfolios(r_u, rf=rf)
        for label, row, note in (
            ("Mínima volatilitat", rp.loc[rp["vol"].idxmin()], "La combinació menys volàtil del període."),
            ("Màxim Sharpe", rp.loc[rp["sharpe"].fillna(-np.inf).idxmax()], "La millor relació rendibilitat/risc del període."),
        ):
            w = normalize({c: row[c] for c in universe})
            w = normalize({k: v for k, v in w.items() if v >= 0.005})
            variants.append(Variant(label, w, note + " Calculada amb dades del mateix període (a posteriori).",
                                    hindsight=True))
    return variants


def correlation(prices: pd.DataFrame, freq: str = "W") -> pd.DataFrame:
    """Correlació de rendiments setmanals (evita el soroll dels diferents horaris de mercat)."""
    return prices.resample(freq).last().pct_change().dropna().corr()

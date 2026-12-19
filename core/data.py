"""Descàrrega de dades reals i contrast amb una segona font independent.

Font principal: Yahoo Finance (llibreria yfinance), preus de tancament diaris. Segona font de preus: Financial
Times (markets.ft.com), per als valors que no són a Yahoo i per als fons (històric més llarg).
Fonts de contrast (independents de Yahoo):
  * FRED (Reserva Federal de St. Louis): S&P 500, Nasdaq 100, Bitcoin i Ether
    (Coinbase) i tipus de canvi EUR/USD oficial (Fed H.10).
  * Banc Mundial (Pink Sheet) via datasets/gold-prices: or, mitjana mensual.
  * Banc d'Espanya (Butlletí Estadístic, taula TI_1_6): IBEX 35 diari (font:
    Bolsa de Madrid i CNMV).
  * Banc Central Europeu (Statistical Data Warehouse, sèrie FM DJES50I):
    Euro Stoxx 50, mitjana mensual.
Nota: Stooq ja no serveix CSV a clients automàtics (demana verificació de
navegador), per això s'ha substituït per BdE i BCE.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import requests

# FRED talla (timeout) les peticions amb segons quins User-Agent personalitzats;
# amb el User-Agent per defecte de requests respon bé. No en forcem cap.
HEADERS: dict[str, str] = {}
TIMEOUT = 60
RETRIES = 2

# tipus: renda variable | cripto | or | bons | efectiu
CATALOG: dict[str, dict] = {
    "SP500":  {"name": "S&P 500", "yahoo": "^GSPC", "ccy": "USD", "type": "renda variable",
               "check": ("fred", "SP500", "last"), "desc": "Índex de preus (sense dividends)"},
    "IBEX":   {"name": "IBEX 35", "yahoo": "^IBEX", "ccy": "EUR", "type": "renda variable",
               "check": ("bde", "ti_1_6:DBLEESI100000000IBDI.B", "last"), "desc": "Índex de preus (sense dividends)"},
    "BTC":    {"name": "Bitcoin", "yahoo": "BTC-USD", "ccy": "USD", "type": "cripto",
               "check": ("fred", "CBBTCUSD", "last"), "desc": "Preu BTC/USD"},
    "ETH":    {"name": "Ethereum", "yahoo": "ETH-USD", "ccy": "USD", "type": "cripto",
               "check": ("fred", "CBETHUSD", "last"), "desc": "Preu ETH/USD"},
    "GOLD":   {"name": "Or", "yahoo": "GC=F", "ccy": "USD", "type": "or",
               "check": ("worldbank_gold", None, "mean"), "desc": "Futurs COMEX, USD per unça"},
    "NDX":    {"name": "Nasdaq 100", "yahoo": "^NDX", "ccy": "USD", "type": "renda variable",
               "check": ("fred", "NASDAQ100", "last"), "desc": "Índex de preus (sense dividends)"},
    "SX5E":   {"name": "Euro Stoxx 50", "yahoo": "^STOXX50E", "ccy": "EUR", "type": "renda variable",
               "check": ("ecb", "FM/M.U2.EUR.DS.EI.DJES50I.HSTA", "mean"), "desc": "Índex de preus (sense dividends)"},
    "WORLD":  {"name": "MSCI World (ETF URTH)", "yahoo": "URTH", "ccy": "USD", "type": "renda variable",
               "check": None, "desc": "ETF, amb dividends reinvertits"},
    "BONDS":  {"name": "Bons EUA 7-10 anys (ETF IEF)", "yahoo": "IEF", "ccy": "USD", "type": "bons",
               "check": None, "desc": "ETF, amb cupons reinvertits"},
    "CASH":   {"name": "Efectiu (0 %)", "yahoo": None, "ccy": "EUR", "type": "efectiu",
               "check": None, "desc": "Diners sense remunerar, en euros"},
}
DEFAULT_ASSETS = ["SP500", "IBEX", "BTC", "ETH", "GOLD"]


# --------------------------------------------------------------------------- #
# Fonts
# --------------------------------------------------------------------------- #
def _clean(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce").dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None) if getattr(s.index, "tz", None) else pd.to_datetime(s.index)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s[s > 0]


def fetch_yahoo(ticker: str, start: str = "2000-01-01") -> pd.Series:
    import yfinance as yf

    df = yf.download(ticker, start=start, auto_adjust=True, progress=False, threads=False)
    if df is None or df.empty:
        raise RuntimeError(f"Yahoo Finance no ha retornat dades per a {ticker}")
    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return _clean(close)


def yahoo_currency(ticker: str) -> str | None:
    try:
        import yfinance as yf
        return yf.Ticker(ticker).fast_info.get("currency")
    except Exception:
        return None


def _get_text(url: str) -> str:
    last = None
    for _ in range(RETRIES + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            last = e
    raise RuntimeError(f"No s'ha pogut descarregar {url}: {last}")


def _get_csv(url: str) -> pd.DataFrame:
    text = _get_text(url)
    if "," not in text.splitlines()[0]:
        raise RuntimeError(f"Resposta inesperada de {url}")
    return pd.read_csv(io.StringIO(text))


def fetch_fred(series_id: str) -> pd.Series:
    df = _get_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = df.columns[0]  # 'DATE' o 'observation_date'
    return _clean(df.set_index(date_col)[series_id])


def fetch_stooq(symbol: str) -> pd.Series:
    df = _get_csv(f"https://stooq.com/q/d/l/?s={symbol}&i=d")
    if "Close" not in df.columns:
        raise RuntimeError("Stooq no ha retornat preus")
    return _clean(df.set_index("Date")["Close"])


_ES_MONTHS = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6,
              "JUL": 7, "AGO": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12}


def fetch_bde(ident: str) -> pd.Series:
    """Sèrie del Butlletí Estadístic del Banc d'Espanya. ident = 'taula:codi_sèrie'."""
    table, code = ident.split(":", 1)
    r = requests.get(f"https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{table}.csv",
                     headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    text = r.content.decode("latin-1")
    df = pd.read_csv(io.StringIO(text), header=None, dtype=str)
    header = df.iloc[0].str.strip().tolist()
    if code not in header:
        raise RuntimeError(f"El Banc d'Espanya no inclou la sèrie {code} a {table}")
    col = header.index(code)
    body = df.iloc[6:]
    parts = body[0].str.strip().str.split(" ", expand=True)
    ok = parts.shape[1] == 3
    if not ok:
        raise RuntimeError("Format de dates inesperat al CSV del Banc d'Espanya")
    month = parts[1].map(_ES_MONTHS)
    valid = month.notna() & parts[0].str.isdigit() & parts[2].str.isdigit()
    dates = pd.to_datetime(dict(year=parts[2][valid].astype(int), month=month[valid].astype(int),
                                day=parts[0][valid].astype(int)))
    return _clean(pd.Series(body[col][valid].values, index=dates.values))


def fetch_ecb(key: str) -> pd.Series:
    """Sèrie mensual de l'API de dades del BCE (data-api.ecb.europa.eu). key = 'flux/clau'."""
    df = _get_csv(f"https://data-api.ecb.europa.eu/service/data/{key}?format=csvdata")
    s = df.set_index("TIME_PERIOD")["OBS_VALUE"]
    s.index = pd.PeriodIndex(s.index, freq="M").to_timestamp(how="end").normalize()
    return _clean(s)


def fetch_worldbank_gold() -> pd.Series:
    df = _get_csv("https://raw.githubusercontent.com/datasets/gold-prices/main/data/monthly.csv")
    s = df.set_index("Date")["Price"]
    s.index = pd.PeriodIndex(s.index, freq="M").to_timestamp(how="end").normalize()
    return _clean(s)


def fetch_secondary(kind: str, ident: str | None) -> pd.Series:
    if kind == "fred":
        return fetch_fred(ident)
    if kind == "stooq":
        return fetch_stooq(ident)
    if kind == "bde":
        return fetch_bde(ident)
    if kind == "ecb":
        return fetch_ecb(ident)
    if kind == "worldbank_gold":
        return fetch_worldbank_gold()
    raise ValueError(kind)


SOURCE_LABEL = {"fred": "FRED (Fed St. Louis)", "stooq": "Stooq",
                "bde": "Banc d'Espanya (Bolsa de Madrid)", "ecb": "BCE (Data Portal)",
                "worldbank_gold": "Banc Mundial (Pink Sheet)"}


# --------------------------------------------------------------------------- #
# Contrast
# --------------------------------------------------------------------------- #
def compare_sources(primary: pd.Series, secondary: pd.Series, how: str = "last") -> dict:
    """Compara les dues fonts mes a mes (tancament o mitjana mensual)."""
    agg = (lambda s: s.resample("ME").last()) if how == "last" else (lambda s: s.resample("ME").mean())
    a, b = agg(primary), agg(secondary)
    # descartem el mes en curs (incomplet en alguna de les fonts)
    common = a.index.intersection(b.index)
    cutoff = pd.Timestamp.today().normalize().replace(day=1)
    common = common[common < cutoff]
    if how == "mean":
        # el primer mes d'una sèrie pot ser parcial i la seva mitjana no és comparable
        first = max(primary.index[0], secondary.index[0])
        if first.day > 1:
            common = common[common > first + pd.offsets.MonthEnd(0)]
    if len(common) < 6:
        return {"status": "sense dades", "n": len(common)}
    diff = (a[common] / b[common] - 1).abs()
    med, mx = float(diff.median()), float(diff.max())
    status = "coincideix" if med < 0.01 and mx < 0.05 else ("diferències petites" if med < 0.03 else "revisar")
    return {"status": status, "n": len(common), "median": med, "max": mx,
            "max_month": diff.idxmax().strftime("%Y-%m"), "from": common[0].strftime("%Y-%m"),
            "to": common[-1].strftime("%Y-%m")}


def anomalies(s: pd.Series, asset_type: str) -> int:
    """Nombre de salts diaris sospitosos (possibles errors de dades)."""
    limit = 0.5 if asset_type == "cripto" else 0.2
    return int((s.pct_change().abs() > limit).sum())


# --------------------------------------------------------------------------- #
# Càrrega completa
# --------------------------------------------------------------------------- #
@dataclass
class MarketData:
    prices: pd.DataFrame                      # en la moneda base, calendari de dies feiners
    names: dict[str, str]
    types: dict[str, str]
    sources: pd.DataFrame                     # taula de fonts per actiu
    checks: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    raw: dict[str, pd.Series] = field(default_factory=dict)


def load_fx(job=None) -> tuple[pd.Series, str, dict | None]:
    """USD per 1 EUR. Principal: FRED DEXUSEU (oficial). Contrast: Yahoo EURUSD=X."""
    try:
        fx = job.result() if job is not None else fetch_fred("DEXUSEU")
        src = "FRED DEXUSEU (Fed H.10)"
        try:
            check = compare_sources(fx, fetch_yahoo("EURUSD=X", "2003-12-01"))
        except Exception:
            check = None
        return fx, src, check
    except Exception:
        return fetch_yahoo("EURUSD=X", "2003-12-01"), "Yahoo EURUSD=X", None


def load_market_data(asset_keys: list[str], base_ccy: str = "EUR",
                     custom: dict[str, dict] | None = None, verify: bool = True) -> MarketData:
    catalog = {**CATALOG, **(custom or {})}
    raw, names, types, rows, checks, warns = {}, {}, {}, [], [], []

    need_fx = any(catalog[k]["ccy"] != base_ccy for k in asset_keys if has_prices(catalog[k]))
    fx = None

    # Les fonts de contrast (FRED, BdE, BCE...) poden trigar ~10 s cadascuna: les baixem en paral·lel
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(max_workers=6)
    sec_jobs = {}
    if verify:
        for k in asset_keys:
            chk = catalog[k].get("check")
            if has_prices(catalog[k]) and chk and chk[:2] not in sec_jobs:
                sec_jobs[chk[:2]] = pool.submit(fetch_secondary, chk[0], chk[1])
    fx_job = pool.submit(fetch_fred, "DEXUSEU") if need_fx else None
    pool.shutdown(wait=False)

    if need_fx:
        fx, fx_src, fx_check = load_fx(fx_job)
        if fx_check:
            checks.append({"Actiu": "Tipus de canvi EUR/USD", "Font principal": fx_src,
                           "Font de contrast": "Yahoo EURUSD=X", **fx_check})

    for k in asset_keys:
        meta = catalog[k]
        names[k], types[k] = meta["name"], meta["type"]
        if not has_prices(meta):
            continue
        try:
            s, src = fetch_prices(meta)
        except Exception as e:
            warns.append(f"No s'han pogut descarregar dades de {meta['name']}: {e}")
            continue
        raw[k] = s
        rows.append({"Actiu": meta["name"], "Font": src,
                     "Descripció": meta.get("desc", ""), "Moneda original": meta["ccy"],
                     "Primera dada": s.index[0].date(), "Última dada": s.index[-1].date(),
                     "Observacions": len(s), "Salts sospitosos": anomalies(s, meta["type"])})
        chk = meta.get("check")
        if verify and chk:
            kind, ident, how = chk
            try:
                sec = sec_jobs[(kind, ident)].result()
                res = compare_sources(s, sec, how)
            except Exception as e:
                res = {"status": "font no disponible", "error": str(e)[:120]}
            checks.append({"Actiu": meta["name"], "Font principal": src,
                           "Font de contrast": f"{SOURCE_LABEL[kind]}{' ' + ident if ident else ''}"
                                               f"{' (mitjana mensual)' if how == 'mean' else ''}", **res})
        elif verify:
            checks.append({"Actiu": meta["name"], "Font principal": src,
                           "Font de contrast": "—", "status": "sense segona font gratuïta"})

    if not raw and "CASH" not in asset_keys:
        raise RuntimeError("No s'ha pogut descarregar cap sèrie de preus.")

    # Calendari comú de dies feiners; la cripto (que cotitza 7 dies) agafa el tancament del divendres
    starts = [s.index[0] for s in raw.values()]
    start = max(starts) if starts else pd.Timestamp("2015-01-01")
    end = max(s.index[-1] for s in raw.values()) if raw else pd.Timestamp.today().normalize()
    cal = pd.bdate_range(start, end)
    cols = {}
    for k in asset_keys:
        meta = catalog[k]
        if not has_prices(meta):
            cols[k] = pd.Series(1.0, index=cal)
            continue
        if k not in raw:
            continue
        s = raw[k].reindex(raw[k].index.union(cal)).ffill().reindex(cal)
        if meta["ccy"] != base_ccy:
            f = fx.reindex(fx.index.union(cal)).ffill().reindex(cal)
            s = s / f if base_ccy == "EUR" else s * f
        cols[k] = s
    prices = pd.DataFrame(cols).dropna()
    # no allarguem dades velles: tallem a l'última data on tots els actius tenen dada real
    last_common = min(s.index[-1] for s in raw.values()) if raw else prices.index[-1]
    prices = prices.loc[:last_common]
    if len(raw) > 1:
        latest = max(raw, key=lambda k: raw[k].index[0])
        warns.append(f"Període comú: des del {prices.index[0].date()} (primera data amb dades de "
                     f"{names[latest]}) fins al {prices.index[-1].date()}.")
    return MarketData(prices=prices, names=names, types=types, sources=pd.DataFrame(rows),
                      checks=checks, warnings=warns, raw=raw)


# --------------------------------------------------------------------------- #
# Cercador d'accions, ETF i fons (Yahoo Finance)
# --------------------------------------------------------------------------- #
_EXCHANGE_MARKET = {"MCE": "BME", "GER": "XETRA", "FRA": "XETRA", "AMS": "AMS", "LSE": "LSE",
                    "NYQ": "US", "NMS": "US", "NGM": "US", "NCM": "US", "ASE": "US", "PCX": "US", "BTS": "US"}
_KIND = {"EQUITY": "Acció", "ETF": "ETF", "MUTUALFUND": "Fons"}


def search_yahoo(query: str, max_results: int = 8) -> list[dict]:
    """Busca accions, ETF i fons a Yahoo Finance pel nom o el codi."""
    import yfinance as yf

    out = []
    for q in yf.Search(query, max_results=max_results).quotes:
        kind = _KIND.get(q.get("quoteType"))
        sym = q.get("symbol")
        if not kind or not sym:
            continue
        market = _EXCHANGE_MARKET.get(q.get("exchange"), "OTHER")
        if kind == "Fons":
            market = "FUND"
        out.append({"symbol": sym, "name": q.get("longname") or q.get("shortname") or sym,
                    "exchange": q.get("exchDisp") or q.get("exchange", ""), "kind": kind, "market": market,
                    "ccy": yahoo_currency(sym)})
    return out


# --------------------------------------------------------------------------- #
# Segona font de preus: Financial Times (markets.ft.com)
# --------------------------------------------------------------------------- #
# El Financial Times publica cotitzacions històriques d'accions, ETF i fons de tot el món (també fons que no són
# a Yahoo, i es poden buscar per ISIN). Fem servir els mateixos serveis que la seva web pública: el cercador
# (searchapi) i la taula de preus històrics de cada valor, identificat pel seu codi intern (xid).
FT = "https://markets.ft.com/data"


def has_prices(meta: dict) -> bool:
    return bool(meta.get("yahoo") or meta.get("ft"))


def fetch_prices(meta: dict) -> tuple[pd.Series, str]:
    """Preus d'un actiu: Yahoo Finance i, si no hi és o falla, Financial Times."""
    errors = []
    order = ["ft", "yahoo"] if meta.get("prefer") == "ft" else ["yahoo", "ft"]
    for src in order:
        if not meta.get(src):
            continue
        try:
            if src == "yahoo":
                return fetch_yahoo(meta["yahoo"]), f"Yahoo Finance ({meta['yahoo']})"
            return fetch_ft(meta["ft"]), f"Financial Times ({meta.get('ft_symbol') or meta['ft']})"
        except Exception as e:  # noqa: BLE001
            errors.append(f"{src}: {e}")
    raise RuntimeError("; ".join(errors) or "sense font de preus")


def cross_check(meta: dict) -> dict | None:
    """Per als actius que són a Yahoo i al Financial Times: compara les dues fonts dia a dia (mes a mes)."""
    if not (meta.get("yahoo") and meta.get("ft")):
        return None
    try:
        res = compare_sources(fetch_ft(meta["ft"]), fetch_yahoo(meta["yahoo"]), "last")
    except Exception as e:  # noqa: BLE001
        res = {"status": "font no disponible", "error": str(e)[:120]}
    return {"Actiu": meta["name"], "Font principal": f"Financial Times ({meta.get('ft_symbol')})",
            "Font de contrast": f"Yahoo Finance ({meta['yahoo']})", **res}


def ft_search(query: str, max_results: int = 8) -> list[dict]:
    """Cerca al Financial Times per nom, codi o ISIN."""
    r = requests.get(f"{FT}/searchapi/searchsecurities", params={"query": query}, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for q in (r.json().get("data") or {}).get("security", [])[:max_results]:
        sym, cls = q.get("symbol", ""), q.get("assetClass", "")
        if cls not in ("Equities", "Funds", "ETFs") or not q.get("xid"):
            continue
        kind = {"Equities": "Acció", "Funds": "Fons", "ETFs": "ETF"}[cls]
        exch = sym.split(":")[-1] if ":" in sym else ""
        out.append({"symbol": sym, "name": q.get("name") or sym, "xid": str(q["xid"]), "kind": kind,
                    "exchange": exch, "source": "Financial Times",
                    "market": "FUND" if kind == "Fons" else _FT_MARKET.get(exch, "OTHER")})
    return out


_FT_MARKET = {"MCE": "BME", "GER": "XETRA", "FRA": "XETRA", "AEX": "AMS", "LSE": "LSE", "NYQ": "US", "NSQ": "US",
              "NAS": "US", "NYS": "US", "ASQ": "US"}


def ft_currency(symbol: str, kind: str) -> str | None:
    """Moneda de cotització segons la fitxa del FT."""
    if kind == "Fons" and ":" in symbol:
        return symbol.split(":")[-1]
    path = {"Acció": "equities", "ETF": "etfs", "Fons": "funds"}[kind]
    html = _get_text(f"{FT}/{path}/tearsheet/summary?s={symbol}")
    import re
    m = re.search(r"&quot;currency&quot;:&quot;([A-Z]{3})&quot;", html) or re.search(r"Price \(([A-Z]{3})\)", html)
    return m.group(1) if m else None


def _ft_chunk(xid: str, a: pd.Timestamp, b: pd.Timestamp) -> pd.Series:
    import re
    r = requests.get(f"{FT}/equities/ajax/get-historical-prices", headers=HEADERS, timeout=TIMEOUT,
                     params={"startDate": a.strftime("%Y/%m/%d"), "endDate": b.strftime("%Y/%m/%d"), "symbol": xid})
    r.raise_for_status()
    html = r.json().get("html", "")
    dates, closes = [], []
    for row in html.split("<tr>")[1:]:
        d = re.search(r'hide-small-below">([^<]+)</span>', row)
        tds = re.findall(r"<td>([^<]*)</td>", row)   # obertura, màxim, mínim, tancament, (volum)
        if d and len(tds) >= 4:
            try:
                closes.append(float(tds[3].replace(",", "")))
                dates.append(pd.to_datetime(d.group(1), format="%A, %B %d, %Y"))
            except ValueError:
                continue
    return pd.Series(closes, index=pd.DatetimeIndex(dates), dtype=float)


def fetch_ft(xid: str, start: str = "2000-01-01") -> pd.Series:
    """Preus de tancament diaris del Financial Times, baixats any a any (el servei no en dona més d'un cop)."""
    from concurrent.futures import ThreadPoolExecutor
    end = pd.Timestamp.today().normalize()
    years = list(range(pd.Timestamp(start).year, end.year + 1))
    spans = [(pd.Timestamp(f"{y}-01-01"), min(pd.Timestamp(f"{y}-12-31"), end)) for y in years]
    with ThreadPoolExecutor(max_workers=6) as pool:
        parts = [p for p in pool.map(lambda ab: _ft_chunk(xid, *ab), spans) if len(p)]
    if not parts:
        raise RuntimeError(f"El Financial Times no té preus per al valor {xid}")
    return _clean(pd.concat(parts))

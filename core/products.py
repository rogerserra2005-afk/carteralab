"""Catàleg de productes reals (ETF, ETC, fons indexats, cripto) agrupats per categoria i zona.

Cada producte té el seu ISIN, la gestora, el codi de Yahoo Finance d'on es baixen els preus, la borsa on
cotitza i el cost anual (TER / despeses corrents) amb la font on s'ha comprovat. Els preus de Yahoo dels ETF i
fons ja descompten el TER (són el valor liquidatiu o la cotització del producte), per això el TER es mostra
com a informació i NO es torna a restar a la simulació.

Comprovat el 19/12/2026:
  * Correspondència ISIN ↔ codi de Yahoo: nom del producte retornat per Yahoo Finance (camp longName).
  * Fons: codi intern (xid) del Financial Times trobat buscant l'ISIN a markets.ft.com; els seus valors
    liquidatius coincideixen amb els de Yahoo (diferència mediana del 0,007 %) i arriben fins al 2000.
  * TER dels ETF/ETC: fitxa de justETF de cada ISIN (https://www.justetf.com/es/etf-profile.html?isin=ISIN).
  * Despeses corrents dels fons de Vanguard: document de costos de Vanguard
    (https://fund-docs.vanguard.com/vanguard-funds-cost-and-charges-eu-ex-ch.pdf) i KIID; fons de Fidelity:
    fitxa pública del fons (font secundària, cal confirmar-ho al KID).
"""
from __future__ import annotations

JUSTETF = "https://www.justetf.com/es/etf-profile.html?isin={isin}"
VANGUARD_COSTS = "https://fund-docs.vanguard.com/vanguard-funds-cost-and-charges-eu-ex-ch.pdf"

# Borses: BME (Madrid), XETRA (Frankfurt), AMS (Euronext Amsterdam), LSE (Londres), US (EUA), FUND (fons, sense
# borsa), CRYPTO, CASH
MARKET_NAME = {"BME": "Bolsa de Madrid", "XETRA": "Xetra (Frankfurt)", "AMS": "Euronext Amsterdam",
               "LSE": "Borsa de Londres", "US": "Borsa dels EUA", "FUND": "Fons d'inversió (sense borsa)",
               "CRYPTO": "Mercat cripto", "CASH": "—", "INDEX": "Índex (no invertible)", "OTHER": "Altres borses"}

# Categories i zones. L'ordre és el que es mostra a l'app.
CATEGORIES: dict[str, list[str]] = {
    "📈 Renda variable": ["🌍 Món", "🇺🇸 EUA (S&P 500)", "💻 EUA tecnologia (Nasdaq 100)", "🇪🇺 Europa",
                          "🇪🇺 Zona euro (Euro Stoxx 50)", "🇪🇸 Espanya (IBEX 35)", "🌏 Emergents"],
    "🏛️ Renda fixa": ["🇪🇺 Bons de govern zona euro", "🌐 Bons globals (cobertura en euros)"],
    "🪙 Or": ["🪙 Or"],
    "₿ Cripto": ["₿ Bitcoin", "Ξ Ethereum"],
    "💶 Efectiu": ["💶 Efectiu"],
}
# tipus de risc que fa servir el motor (per a les variants «sense cripto», etc.)
CAT_TYPE = {"📈 Renda variable": "renda variable", "🏛️ Renda fixa": "bons", "🪙 Or": "or",
            "₿ Cripto": "cripto", "💶 Efectiu": "efectiu"}


def _etf(name, manager, isin, yahoo, market, ter, cat, zone, policy, ref=None, ccy="EUR", kind="ETF"):
    return dict(name=name, manager=manager, isin=isin, yahoo=yahoo, market=market, ter=ter, cat=cat, zone=zone,
                kind=kind, ccy=ccy, policy=policy, ref=ref, ter_src=JUSTETF.format(isin=isin))


def _fund(name, manager, isin, yahoo, ter, cat, zone, src, ref=None, ft=None):
    # Fons: el Financial Times té l'històric de valors liquidatius des de molt abans que Yahoo (que comença el
    # 2018), per això és la font principal; Yahoo queda com a font de reserva i de contrast.
    return dict(name=name, manager=manager, isin=isin, yahoo=yahoo, market="FUND", ter=ter, cat=cat, zone=zone,
                kind="Fons indexat", ccy="EUR", policy="Acumulació", ref=ref, ter_src=src,
                ft=ft, ft_symbol=f"{isin}:EUR", prefer="ft")


def _index(name, yahoo, ccy, cat, zone, check, desc):
    return dict(name=name, manager="—", isin="—", yahoo=yahoo, market="INDEX", ter=None, cat=cat, zone=zone,
                kind="Índex de referència", ccy=ccy, policy="Sense dividends", ref=None, ter_src=None,
                check=check, desc=desc)


RV, RF = "📈 Renda variable", "🏛️ Renda fixa"
PRODUCTS: dict[str, dict] = {
    # --- Món -------------------------------------------------------------------------------------------------
    "EUNL": _etf("iShares Core MSCI World UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B4L5Y983", "EUNL.DE",
                 "XETRA", 0.20, RV, "🌍 Món", "Acumulació"),
    "VWRL": _etf("Vanguard FTSE All-World UCITS ETF (Dist)", "Vanguard", "IE00B3RBWM25", "VWRL.AS",
                 "AMS", 0.14, RV, "🌍 Món", "Distribució (preu ajustat amb dividends)"),
    "VWCE": _etf("Vanguard FTSE All-World UCITS ETF (Acc)", "Vanguard", "IE00BK5BQT80", "VWCE.DE",
                 "XETRA", 0.14, RV, "🌍 Món", "Acumulació"),
    "F_VGLOBAL": _fund("Vanguard Global Stock Index Fund EUR Acc", "Vanguard", "IE00B03HD191", "0P00000WLG.F",
                       0.18, RV, "🌍 Món", "https://www.finect.com/fondos-inversion/IE00B03HD191-Vanguard_glb_stk_idx__acc", ft="4423882"),
    "F_FWORLD": _fund("Fidelity MSCI World Index Fund EUR P Acc", "Fidelity", "IE00BYX5NX33", "0P0001CLDK.F",
                      0.12, RV, "🌍 Món", "https://divvydiary.com/en/fidelity-msci-world-index-fund-eur-p-acc-fund-IE00BYX5NX33", ft="667887206"),
    # --- EUA -------------------------------------------------------------------------------------------------
    "SXR8": _etf("iShares Core S&P 500 UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B5BMR087", "SXR8.DE",
                 "XETRA", 0.07, RV, "🇺🇸 EUA (S&P 500)", "Acumulació", ref="SP500"),
    "VUSA": _etf("Vanguard S&P 500 UCITS ETF (Dist)", "Vanguard", "IE00B3XXRP09", "VUSA.AS",
                 "AMS", 0.07, RV, "🇺🇸 EUA (S&P 500)", "Distribució (preu ajustat amb dividends)", ref="SP500"),
    "F_VUS500": _fund("Vanguard U.S. 500 Stock Index Fund EUR Acc", "Vanguard", "IE0032126645", "0P00000SUJ.F",
                      0.10, RV, "🇺🇸 EUA (S&P 500)",
                      "https://www.finect.com/fondos-inversion/IE0032126645-Vanguard_us_500_stk_idx__acc", ref="SP500", ft="158219"),
    "SP500": _index("Índex S&P 500", "^GSPC", "USD", RV, "🇺🇸 EUA (S&P 500)", ("fred", "SP500", "last"),
                    "Índex de preus, sense dividends ni costos"),
    # --- Nasdaq ----------------------------------------------------------------------------------------------
    "SXRV": _etf("iShares NASDAQ 100 UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B53SZB19", "SXRV.DE",
                 "XETRA", 0.30, RV, "💻 EUA tecnologia (Nasdaq 100)", "Acumulació", ref="NDX"),
    "EQQQ": _etf("Invesco EQQQ NASDAQ-100 UCITS ETF (Dist)", "Invesco", "IE0032077012", "EQQQ.DE",
                 "XETRA", 0.30, RV, "💻 EUA tecnologia (Nasdaq 100)", "Distribució (preu ajustat amb dividends)",
                 ref="NDX"),
    "NDX": _index("Índex Nasdaq 100", "^NDX", "USD", RV, "💻 EUA tecnologia (Nasdaq 100)",
                  ("fred", "NASDAQ100", "last"), "Índex de preus, sense dividends ni costos"),
    # --- Europa ----------------------------------------------------------------------------------------------
    "IMAE": _etf("iShares Core MSCI Europe UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B4K48X80", "IMAE.AS",
                 "AMS", 0.12, RV, "🇪🇺 Europa", "Acumulació"),
    "VEUR": _etf("Vanguard FTSE Developed Europe UCITS ETF (Dist)", "Vanguard", "IE00B945VV12", "VEUR.AS",
                 "AMS", 0.10, RV, "🇪🇺 Europa", "Distribució (preu ajustat amb dividends)"),
    "F_VEUROPE": _fund("Vanguard European Stock Index Fund EUR Acc", "Vanguard", "IE0007987708", "0P00000RN9.F",
                       0.12, RV, "🇪🇺 Europa", VANGUARD_COSTS, ft="155424"),
    # --- Zona euro -------------------------------------------------------------------------------------------
    "EUN2": _etf("iShares Core EURO STOXX 50 UCITS ETF (Dist)", "iShares (BlackRock)", "IE0008471009", "EUN2.DE",
                 "XETRA", 0.10, RV, "🇪🇺 Zona euro (Euro Stoxx 50)", "Distribució (preu ajustat amb dividends)",
                 ref="SX5E"),
    "SX5E": _index("Índex Euro Stoxx 50", "^STOXX50E", "EUR", RV, "🇪🇺 Zona euro (Euro Stoxx 50)",
                   ("ecb", "FM/M.U2.EUR.DS.EI.DJES50I.HSTA", "mean"), "Índex de preus, sense dividends ni costos"),
    # --- Espanya ---------------------------------------------------------------------------------------------
    "LYXIB": _etf("Amundi IBEX 35 UCITS ETF (Dist)", "Amundi", "FR0010251744", "LYXIB.MC",
                  "BME", 0.30, RV, "🇪🇸 Espanya (IBEX 35)", "Distribució (preu ajustat amb dividends)", ref="IBEX"),
    "IBEX": _index("Índex IBEX 35", "^IBEX", "EUR", RV, "🇪🇸 Espanya (IBEX 35)",
                   ("bde", "ti_1_6:DBLEESI100000000IBDI.B", "last"), "Índex de preus, sense dividends ni costos"),
    # --- Emergents -------------------------------------------------------------------------------------------
    "IS3N": _etf("iShares Core MSCI EM IMI UCITS ETF (Acc)", "iShares (BlackRock)", "IE00BKM4GZ66", "IS3N.DE",
                 "XETRA", 0.18, RV, "🌏 Emergents", "Acumulació"),
    "F_VEM": _fund("Vanguard Emerging Markets Stock Index Fund EUR Acc", "Vanguard", "IE0031786696", "0P00012I6A.F",
                   0.23, RV, "🌏 Emergents", VANGUARD_COSTS, ft="72731963"),
    # --- Renda fixa ------------------------------------------------------------------------------------------
    "IEGA": _etf("iShares Core € Govt Bond UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B4WXJJ64", "IEGA.AS",
                 "AMS", 0.07, RF, "🇪🇺 Bons de govern zona euro", "Distribució (preu ajustat amb cupons)"),
    "F_VEGOV": _fund("Vanguard Euro Government Bond Index Fund EUR Acc", "Vanguard", "IE0007472990", "0P00000RQE.F",
                     0.12, RF, "🇪🇺 Bons de govern zona euro", VANGUARD_COSTS, ft="40019740"),
    "AGGH": _etf("iShares Core Global Aggregate Bond UCITS ETF EUR Hedged (Acc)", "iShares (BlackRock)",
                 "IE00BDBRDM35", "AGGH.AS", "AMS", 0.10, RF, "🌐 Bons globals (cobertura en euros)", "Acumulació"),
    # --- Or --------------------------------------------------------------------------------------------------
    "IGLN": _etf("iShares Physical Gold ETC", "iShares (BlackRock)", "IE00B4ND3602", "IGLN.L", "LSE", 0.12,
                 "🪙 Or", "🪙 Or", "Sense dividends (or físic)", ref="GOLD", ccy="USD", kind="ETC"),
    "GOLD": _index("Or (futurs COMEX)", "GC=F", "USD", "🪙 Or", "🪙 Or", ("worldbank_gold", None, "mean"),
                   "Preu de l'or en USD per unça, sense costos"),
    # --- Cripto ----------------------------------------------------------------------------------------------
    "BTC": dict(name="Bitcoin (compra directa)", manager="—", isin="—", yahoo="BTC-USD", market="CRYPTO", ter=None,
                cat="₿ Cripto", zone="₿ Bitcoin", kind="Criptomoneda", ccy="USD", policy="—", ref=None,
                ter_src=None, check=("fred", "CBBTCUSD", "last"), desc="Preu BTC/USD (Coinbase / Yahoo)"),
    "ETH": dict(name="Ethereum (compra directa)", manager="—", isin="—", yahoo="ETH-USD", market="CRYPTO", ter=None,
                cat="₿ Cripto", zone="Ξ Ethereum", kind="Criptomoneda", ccy="USD", policy="—", ref=None,
                ter_src=None, check=("fred", "CBETHUSD", "last"), desc="Preu ETH/USD (Coinbase / Yahoo)"),
    # --- Efectiu ---------------------------------------------------------------------------------------------
    "CASH": dict(name="Efectiu (0 %)", manager="—", isin="—", yahoo=None, market="CASH", ter=None, cat="💶 Efectiu",
                 zone="💶 Efectiu", kind="Efectiu", ccy="EUR", policy="—", ref=None, ter_src=None,
                 desc="Diners sense remunerar"),
}

# Producte per defecte de cada zona (el que fan servir les carteres optimitzades amb «tots els actius»)
DEFAULT_BY_ZONE = {"🌍 Món": "EUNL", "🇺🇸 EUA (S&P 500)": "SXR8", "💻 EUA tecnologia (Nasdaq 100)": "SXRV",
                   "🇪🇺 Europa": "IMAE", "🇪🇺 Zona euro (Euro Stoxx 50)": "EUN2", "🇪🇸 Espanya (IBEX 35)": "LYXIB",
                   "🌏 Emergents": "IS3N", "🇪🇺 Bons de govern zona euro": "IEGA",
                   "🌐 Bons globals (cobertura en euros)": "AGGH", "🪙 Or": "IGLN", "₿ Bitcoin": "BTC",
                   "Ξ Ethereum": "ETH", "💶 Efectiu": "CASH"}

ICON = {"🌍 Món": "🌍", "🇺🇸 EUA (S&P 500)": "🇺🇸", "💻 EUA tecnologia (Nasdaq 100)": "💻", "🇪🇺 Europa": "🇪🇺",
        "🇪🇺 Zona euro (Euro Stoxx 50)": "🇪🇺", "🇪🇸 Espanya (IBEX 35)": "🇪🇸", "🌏 Emergents": "🌏",
        "🇪🇺 Bons de govern zona euro": "🏛️", "🌐 Bons globals (cobertura en euros)": "🏛️", "🪙 Or": "🪙",
        "₿ Bitcoin": "₿", "Ξ Ethereum": "Ξ", "💶 Efectiu": "💶"}


def catalog_entry(pid: str, p: dict) -> dict:
    """Format que fa servir core.data.load_market_data."""
    typ = CAT_TYPE.get(p["cat"], "renda variable")
    return {"name": p["name"], "yahoo": p["yahoo"], "ft": p.get("ft"), "ft_symbol": p.get("ft_symbol"),
            "prefer": p.get("prefer"), "ccy": p["ccy"], "type": typ, "check": p.get("check"),
            "desc": p.get("desc") or f"{p['kind']} · {p['manager']} · ISIN {p['isin']}"}


def products_in_zone(zone: str, products: dict | None = None) -> list[str]:
    products = products or PRODUCTS
    return [k for k, p in products.items() if p["zone"] == zone]


def weighted_ter(weights: dict[str, float], products: dict) -> float:
    """TER mitjà ponderat (només dels productes que en tenen)."""
    tot = sum(weights.values()) or 1
    return sum(w / tot * (products[k].get("ter") or 0) / 100 for k, w in weights.items())

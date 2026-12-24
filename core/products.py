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
               "PAR": "Euronext París", "MIL": "Borsa de Milà", "BRU": "Euronext Brussel·les",
               "LSE": "Borsa de Londres", "US": "Borsa dels EUA", "FUND": "Fons d'inversió (sense borsa)",
               "CRYPTO": "Mercat cripto", "CASH": "—", "INDEX": "Índex (no invertible)", "OTHER": "Altres borses"}

# Categories i zones. L'ordre és el que es mostra a l'app.
CATEGORIES: dict[str, list[str]] = {
    "Renda variable": ["Món", "EUA (S&P 500)", "EUA tecnologia (Nasdaq 100)", "Europa",
                          "Zona euro (Euro Stoxx 50)", "Espanya (IBEX 35)", "Emergents", "Japó",
                          "Índia", "Xina", "Empreses petites (small caps)", "Dividends",
                          "Immobiliari (REIT)", "Sectors i temàtics"],
    "Accions": ["Accions espanyoles", "Accions dels EUA", "Accions europees"],
    "Renda fixa": ["Bons de govern zona euro", "Bons globals (cobertura en euros)",
                      "Monetari i curt termini (euros)", "Bons d'empresa en euros",
                      "Bons del Tresor dels EUA", "Bons lligats a la inflació"],
    "Or": ["Or"],
    "Plata": ["Plata"],
    "Cripto": ["Bitcoin", "Ethereum", "Altres criptomonedes"],
    "Efectiu": ["Efectiu"],
}
# tipus de risc que fa servir el motor (per a les variants «sense cripto», etc.)
CAT_TYPE = {"Renda variable": "renda variable", "Accions": "renda variable", "Renda fixa": "bons",
            "Or": "or", "Plata": "or",
            "Cripto": "cripto", "Efectiu": "efectiu"}


def _etf(name, manager, isin, yahoo, market, ter, cat, zone, policy, ref=None, ccy="EUR", kind="ETF"):
    return dict(name=name, manager=manager, isin=isin, yahoo=yahoo, market=market, ter=ter, cat=cat, zone=zone,
                kind=kind, ccy=ccy, policy=policy, ref=ref, ter_src=JUSTETF.format(isin=isin))


def _fund(name, manager, isin, yahoo, ter, cat, zone, src, ref=None, ft=None):
    # Fons: el Financial Times té l'històric de valors liquidatius des de molt abans que Yahoo (que comença el
    # 2018), per això és la font principal; Yahoo queda com a font de reserva i de contrast.
    return dict(name=name, manager=manager, isin=isin, yahoo=yahoo, market="FUND", ter=ter, cat=cat, zone=zone,
                kind="Fons indexat", ccy="EUR", policy="Acumulació", ref=ref, ter_src=src,
                ft=ft, ft_symbol=f"{isin}:EUR", prefer="ft")


def _stock(name, yahoo, market, zone, ccy="EUR"):
    return dict(name=name, manager="—", isin="—", yahoo=yahoo, market=market, ter=None, cat="Accions",
                zone=zone, kind="Acció", ccy=ccy, policy="Preus amb dividends reinvertits", ref=None, ter_src=None,
                desc=f"Acció · {name} · {yahoo} (Yahoo Finance)")


def _crypto(name, yahoo):
    return dict(name=f"{name} (compra directa)", manager="—", isin="—", yahoo=yahoo, market="CRYPTO", ter=None,
                cat="Cripto", zone="Altres criptomonedes", kind="Criptomoneda", ccy="USD", policy="—",
                ref=None, ter_src=None, desc=f"Preu {yahoo.replace('-', '/')} (Yahoo)")


def _index(name, yahoo, ccy, cat, zone, check, desc):
    return dict(name=name, manager="—", isin="—", yahoo=yahoo, market="INDEX", ter=None, cat=cat, zone=zone,
                kind="Índex de referència", ccy=ccy, policy="Sense dividends", ref=None, ter_src=None,
                check=check, desc=desc)


RV, RF = "Renda variable", "Renda fixa"
PRODUCTS: dict[str, dict] = {
    # --- Món -------------------------------------------------------------------------------------------------
    "EUNL": _etf("iShares Core MSCI World UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B4L5Y983", "EUNL.DE",
                 "XETRA", 0.20, RV, "Món", "Acumulació"),
    "VWRL": _etf("Vanguard FTSE All-World UCITS ETF (Dist)", "Vanguard", "IE00B3RBWM25", "VWRL.AS",
                 "AMS", 0.14, RV, "Món", "Distribució (preu ajustat amb dividends)"),
    "VWCE": _etf("Vanguard FTSE All-World UCITS ETF (Acc)", "Vanguard", "IE00BK5BQT80", "VWCE.DE",
                 "XETRA", 0.14, RV, "Món", "Acumulació"),
    "F_VGLOBAL": _fund("Vanguard Global Stock Index Fund EUR Acc", "Vanguard", "IE00B03HD191", "0P00000WLG.F",
                       0.18, RV, "Món", "https://www.finect.com/fondos-inversion/IE00B03HD191-Vanguard_glb_stk_idx__acc", ft="4423882"),
    "F_FWORLD": _fund("Fidelity MSCI World Index Fund EUR P Acc", "Fidelity", "IE00BYX5NX33", "0P0001CLDK.F",
                      0.12, RV, "Món", "https://divvydiary.com/en/fidelity-msci-world-index-fund-eur-p-acc-fund-IE00BYX5NX33", ft="667887206"),
    # --- EUA -------------------------------------------------------------------------------------------------
    "SXR8": _etf("iShares Core S&P 500 UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B5BMR087", "SXR8.DE",
                 "XETRA", 0.07, RV, "EUA (S&P 500)", "Acumulació", ref="SP500"),
    "VUSA": _etf("Vanguard S&P 500 UCITS ETF (Dist)", "Vanguard", "IE00B3XXRP09", "VUSA.AS",
                 "AMS", 0.07, RV, "EUA (S&P 500)", "Distribució (preu ajustat amb dividends)", ref="SP500"),
    "F_VUS500": _fund("Vanguard U.S. 500 Stock Index Fund EUR Acc", "Vanguard", "IE0032126645", "0P00000SUJ.F",
                      0.10, RV, "EUA (S&P 500)",
                      "https://www.finect.com/fondos-inversion/IE0032126645-Vanguard_us_500_stk_idx__acc", ref="SP500", ft="158219"),
    "SP500": _index("Índex S&P 500", "^GSPC", "USD", RV, "EUA (S&P 500)", ("fred", "SP500", "last"),
                    "Índex de preus, sense dividends ni costos"),
    # --- Nasdaq ----------------------------------------------------------------------------------------------
    "SXRV": _etf("iShares NASDAQ 100 UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B53SZB19", "SXRV.DE",
                 "XETRA", 0.30, RV, "EUA tecnologia (Nasdaq 100)", "Acumulació", ref="NDX"),
    "EQQQ": _etf("Invesco EQQQ NASDAQ-100 UCITS ETF (Dist)", "Invesco", "IE0032077012", "EQQQ.DE",
                 "XETRA", 0.30, RV, "EUA tecnologia (Nasdaq 100)", "Distribució (preu ajustat amb dividends)",
                 ref="NDX"),
    "NDX": _index("Índex Nasdaq 100", "^NDX", "USD", RV, "EUA tecnologia (Nasdaq 100)",
                  ("fred", "NASDAQ100", "last"), "Índex de preus, sense dividends ni costos"),
    # --- Europa ----------------------------------------------------------------------------------------------
    "IMAE": _etf("iShares Core MSCI Europe UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B4K48X80", "IMAE.AS",
                 "AMS", 0.12, RV, "Europa", "Acumulació"),
    "VEUR": _etf("Vanguard FTSE Developed Europe UCITS ETF (Dist)", "Vanguard", "IE00B945VV12", "VEUR.AS",
                 "AMS", 0.10, RV, "Europa", "Distribució (preu ajustat amb dividends)"),
    "F_VEUROPE": _fund("Vanguard European Stock Index Fund EUR Acc", "Vanguard", "IE0007987708", "0P00000RN9.F",
                       0.12, RV, "Europa", VANGUARD_COSTS, ft="155424"),
    # --- Zona euro -------------------------------------------------------------------------------------------
    "EUN2": _etf("iShares Core EURO STOXX 50 UCITS ETF (Dist)", "iShares (BlackRock)", "IE0008471009", "EUN2.DE",
                 "XETRA", 0.10, RV, "Zona euro (Euro Stoxx 50)", "Distribució (preu ajustat amb dividends)",
                 ref="SX5E"),
    "SX5E": _index("Índex Euro Stoxx 50", "^STOXX50E", "EUR", RV, "Zona euro (Euro Stoxx 50)",
                   ("ecb", "FM/M.U2.EUR.DS.EI.DJES50I.HSTA", "mean"), "Índex de preus, sense dividends ni costos"),
    # --- Espanya ---------------------------------------------------------------------------------------------
    "LYXIB": _etf("Amundi IBEX 35 UCITS ETF (Dist)", "Amundi", "FR0010251744", "LYXIB.MC",
                  "BME", 0.30, RV, "Espanya (IBEX 35)", "Distribució (preu ajustat amb dividends)", ref="IBEX"),
    "IBEX": _index("Índex IBEX 35", "^IBEX", "EUR", RV, "Espanya (IBEX 35)",
                   ("bde", "ti_1_6:DBLEESI100000000IBDI.B", "last"), "Índex de preus, sense dividends ni costos"),
    # --- Emergents -------------------------------------------------------------------------------------------
    "IS3N": _etf("iShares Core MSCI EM IMI UCITS ETF (Acc)", "iShares (BlackRock)", "IE00BKM4GZ66", "IS3N.DE",
                 "XETRA", 0.18, RV, "Emergents", "Acumulació"),
    "F_VEM": _fund("Vanguard Emerging Markets Stock Index Fund EUR Acc", "Vanguard", "IE0031786696", "0P00012I6A.F",
                   0.23, RV, "Emergents", VANGUARD_COSTS, ft="72731963"),
    # --- Renda fixa ------------------------------------------------------------------------------------------
    "IEGA": _etf("iShares Core € Govt Bond UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B4WXJJ64", "IEGA.AS",
                 "AMS", 0.07, RF, "Bons de govern zona euro", "Distribució (preu ajustat amb cupons)"),
    "F_VEGOV": _fund("Vanguard Euro Government Bond Index Fund EUR Acc", "Vanguard", "IE0007472990", "0P00000RQE.F",
                     0.12, RF, "Bons de govern zona euro", VANGUARD_COSTS, ft="40019740"),
    "AGGH": _etf("iShares Core Global Aggregate Bond UCITS ETF EUR Hedged (Acc)", "iShares (BlackRock)",
                 "IE00BDBRDM35", "AGGH.AS", "AMS", 0.10, RF, "Bons globals (cobertura en euros)", "Acumulació"),
    # --- Or --------------------------------------------------------------------------------------------------
    "IGLN": _etf("iShares Physical Gold ETC", "iShares (BlackRock)", "IE00B4ND3602", "IGLN.L", "LSE", 0.12,
                 "Or", "Or", "Sense dividends (or físic)", ref="GOLD", ccy="USD", kind="ETC"),
    "GOLD": _index("Or (futurs COMEX)", "GC=F", "USD", "Or", "Or", ("worldbank_gold", None, "mean"),
                   "Preu de l'or en USD per unça, sense costos"),
    # --- Cripto ----------------------------------------------------------------------------------------------
    "BTC": dict(name="Bitcoin (compra directa)", manager="—", isin="—", yahoo="BTC-USD", market="CRYPTO", ter=None,
                cat="Cripto", zone="Bitcoin", kind="Criptomoneda", ccy="USD", policy="—", ref=None,
                ter_src=None, check=("fred", "CBBTCUSD", "last"), desc="Preu BTC/USD (Coinbase / Yahoo)"),
    "ETH": dict(name="Ethereum (compra directa)", manager="—", isin="—", yahoo="ETH-USD", market="CRYPTO", ter=None,
                cat="Cripto", zone="Ethereum", kind="Criptomoneda", ccy="USD", policy="—", ref=None,
                ter_src=None, check=("fred", "CBETHUSD", "last"), desc="Preu ETH/USD (Coinbase / Yahoo)"),
    # --- Efectiu ---------------------------------------------------------------------------------------------
    "CASH": dict(name="Efectiu (0 %)", manager="—", isin="—", yahoo=None, market="CASH", ter=None, cat="Efectiu",
                 zone="Efectiu", kind="Efectiu", ccy="EUR", policy="—", ref=None, ter_src=None,
                 desc="Diners sense remunerar"),
}

# --------------------------------------------------------------------------------------------------------------- #
# Ampliació del catàleg (21/12/2026). ETF: TER i nom de justETF; codi de Yahoo comprovat (nom, moneda EUR i
# històric). Accions i cripto: codi de Yahoo comprovat (nom, moneda i històric des de la data de sortida a borsa).
# --------------------------------------------------------------------------------------------------------------- #
A, D = "Acumulació", "Distribució"
_ETFS = {
    # Món, S&P 500 i Europa (alternatives)
    "XDWD": ("Xtrackers MSCI World UCITS ETF 1C", "Xtrackers (DWS)", "IE00BJ0KDQ92", "XDWD.DE", 0.12, "Món", A),
    "SPYI": ("SPDR MSCI ACWI IMI UCITS ETF (Acc)", "SPDR (State Street)", "IE00B3YLTY66", "SPYI.DE", 0.17,
             "Món", A),
    "IUSQ": ("iShares MSCI ACWI UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B6R52259", "IUSQ.DE", 0.20, "Món", A),
    "IUSA": ("iShares Core S&P 500 UCITS ETF (Dist)", "iShares (BlackRock)", "IE0031442068", "IUSA.DE", 0.07,
             "EUA (S&P 500)", D),
    "XDEW": ("Xtrackers S&P 500 Equal Weight UCITS ETF 1C", "Xtrackers (DWS)", "IE00BLNMYC90", "XDEW.DE", 0.15,
             "EUA (S&P 500)", A),
    "EXSA": ("iShares STOXX Europe 600 UCITS ETF (DE)", "iShares (BlackRock)", "DE0002635307", "EXSA.DE", 0.20,
             "Europa", D),
    "XSX6": ("Xtrackers STOXX Europe 600 UCITS ETF 1C", "Xtrackers (DWS)", "LU0328475792", "XSX6.DE", 0.20,
             "Europa", A),
    # Països i regions
    "EUNN": ("iShares Core MSCI Japan IMI UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B4L5YX21", "EUNN.DE", 0.12,
             "Japó", A),
    "QDV5": ("iShares MSCI India UCITS ETF (Acc)", "iShares (BlackRock)", "IE00BZCQB185", "QDV5.DE", 0.65,
             "Índia", A),
    "XCS6": ("Xtrackers MSCI China UCITS ETF 1C", "Xtrackers (DWS)", "LU0514695690", "XCS6.DE", 0.65, "Xina", A),
    # Estils
    "IUSN": ("iShares MSCI World Small Cap UCITS ETF (Acc)", "iShares (BlackRock)", "IE00BF4RFH31", "IUSN.DE", 0.35,
             "Empreses petites (small caps)", A),
    "ZPRR": ("SPDR Russell 2000 U.S. Small Cap UCITS ETF (Acc)", "SPDR (State Street)", "IE00BJ38QD84", "ZPRR.DE",
             0.30, "Empreses petites (small caps)", A),
    "VGWD": ("Vanguard FTSE All-World High Dividend Yield UCITS ETF (Dist)", "Vanguard", "IE00B8GKDB10", "VGWD.DE",
             0.29, "Dividends", D),
    "SPYD": ("SPDR S&P U.S. Dividend Aristocrats UCITS ETF (Dist)", "SPDR (State Street)", "IE00B6YX5D40",
             "SPYD.DE", 0.35, "Dividends", D),
    "IQQ6": ("iShares Developed Markets Property Yield UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B1FZS350",
             "IQQ6.DE", 0.59, "Immobiliari (REIT)", D),
    # Sectors i temàtics
    "QDVE": ("iShares S&P 500 Information Technology Sector UCITS ETF (Acc)", "iShares (BlackRock)",
             "IE00B3WJKG14", "QDVE.DE", 0.15, "Sectors i temàtics", A),
    "QDVG": ("iShares S&P 500 Health Care Sector UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B43HR379",
             "QDVG.DE", 0.15, "Sectors i temàtics", A),
    "VVSM": ("VanEck Semiconductor UCITS ETF", "VanEck", "IE00BMC38736", "VVSM.DE", 0.35, "Sectors i temàtics", A),
    "IQQH": ("iShares Global Clean Energy Transition UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B1XNHC34",
             "IQQH.DE", 0.65, "Sectors i temàtics", D),
    "DFEN": ("VanEck Defense UCITS ETF A", "VanEck", "IE000YYE6WK5", "DFEN.DE", 0.55, "Sectors i temàtics", A),
    # Renda fixa
    "XEON": ("Xtrackers II EUR Overnight Rate Swap UCITS ETF 1C", "Xtrackers (DWS)", "LU0290358497", "XEON.DE", 0.10,
             "Monetari i curt termini (euros)", A),
    "IBGS": ("iShares € Govt Bond 1-3yr UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B14X4Q57", "IBGS.AS", 0.10,
             "Monetari i curt termini (euros)", D),
    "EUN5": ("iShares Core € Corp Bond UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B3F81R35", "EUN5.DE", 0.09,
             "Bons d'empresa en euros", D),
    "EUNW": ("iShares € High Yield Corp Bond UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B66F4759", "EUNW.DE",
             0.50, "Bons d'empresa en euros", D),
    "IUSM": ("iShares $ Treasury Bond 7-10yr UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B1FZS798", "IUSM.DE",
             0.07, "Bons del Tresor dels EUA", D),
    "IUSU": ("iShares $ Treasury Bond 1-3yr UCITS ETF (Dist)", "iShares (BlackRock)", "IE00B14X4S71", "IUSU.DE",
             0.07, "Bons del Tresor dels EUA", D),
    "IBCI": ("iShares € Inflation Linked Govt Bond UCITS ETF (Acc)", "iShares (BlackRock)", "IE00B0M62X26",
             "IBCI.AS", 0.09, "Bons lligats a la inflació", A),
    # Ampliació del 24/12/2026 (nom comprovat a Yahoo Finance i TER a la fitxa de justETF de cada ISIN)
    "SPPW": ('SPDR MSCI World UCITS ETF (Acc)', 'SPDR (State Street)', 'IE00BFY0GT14', 'SPPW.DE', 0.12, 'Món', A),
    "VUAA": ('Vanguard S&P 500 UCITS ETF (Acc)', 'Vanguard', 'IE00BFMXXD54', 'VUAA.DE', 0.07, 'EUA (S&P 500)', A),
    "EXXT": ('iShares NASDAQ-100 UCITS ETF (DE)', 'iShares (BlackRock)', 'DE000A0F5UF5', 'EXXT.DE', 0.3, 'EUA tecnologia (Nasdaq 100)', D),
    "XMEU": ('Xtrackers MSCI Europe UCITS ETF 1C', 'Xtrackers (DWS)', 'LU0274209237', 'XMEU.DE', 0.12, 'Europa', A),
    "EXS1": ('iShares Core DAX UCITS ETF (DE)', 'iShares (BlackRock)', 'DE0005933931', 'EXS1.DE', 0.16, 'Europa', A),
    "VFEM": ('Vanguard FTSE Emerging Markets UCITS ETF (Dist)', 'Vanguard', 'IE00B3VVMM84', 'VFEM.DE', 0.17, 'Emergents', D),
    "XMME": ('Xtrackers MSCI Emerging Markets UCITS ETF 1C', 'Xtrackers (DWS)', 'IE00BTJRMP35', 'XMME.DE', 0.18, 'Emergents', A),
    "IS3Q": ('iShares Edge MSCI World Quality Factor UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00BP3QZ601', 'IS3Q.DE', 0.25, 'Sectors i temàtics', A),
    "IS3S": ('iShares Edge MSCI World Value Factor UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00BP3QZB59', 'IS3S.DE', 0.25, 'Sectors i temàtics', A),
    "IS3R": ('iShares Edge MSCI World Momentum Factor UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00BP3QZ825', 'IS3R.DE', 0.25, 'Sectors i temàtics', A),
    "XDWT": ('Xtrackers MSCI World Information Technology UCITS ETF 1C', 'Xtrackers (DWS)', 'IE00BM67HT60', 'XDWT.DE', 0.25, 'Sectors i temàtics', A),
    "2B76": ('iShares Automation & Robotics UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00BYZK4552', '2B76.DE', 0.4, 'Sectors i temàtics', A),
    "XAIX": ('Xtrackers Artificial Intelligence & Big Data UCITS ETF 1C', 'Xtrackers (DWS)', 'IE00BGV5VN51', 'XAIX.DE', 0.35, 'Sectors i temàtics', A),
    "VAGF": ('Vanguard Global Aggregate Bond UCITS ETF EUR Hedged (Acc)', 'Vanguard', 'IE00BG47KH54', 'VAGF.DE', 0.08, 'Bons globals (cobertura en euros)', A),
    "SXRT": ('iShares Core EURO STOXX 50 UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00B53L3W79', 'SXRT.DE', 0.1, 'Zona euro (Euro Stoxx 50)', A),
    "IQQ0": ('iShares Edge MSCI World Minimum Volatility UCITS ETF (Acc)', 'iShares (BlackRock)', 'IE00B8FHGS14', 'IQQ0.DE', 0.3, 'Sectors i temàtics', A),
    "EXV1": ('iShares STOXX Europe 600 Banks UCITS ETF (DE)', 'iShares (BlackRock)', 'DE000A0F5UJ7', 'EXV1.DE', 0.47, 'Sectors i temàtics', D),
    "ZPRV": ('SPDR MSCI USA Small Cap Value Weighted UCITS ETF', 'SPDR (State Street)', 'IE00BSPLC413', 'ZPRV.DE', 0.3, 'Empreses petites (small caps)', A),
    "TDIV": ('VanEck Morningstar Developed Markets Dividend Leaders UCITS ETF', 'VanEck', 'NL0011683594', 'TDIV.AS', 0.38, 'Dividends', D),
}
_RF_ZONES = {"Monetari i curt termini (euros)", "Bons globals (cobertura en euros)", "Bons de govern zona euro", "Bons d'empresa en euros", "Bons del Tresor dels EUA",
             "Bons lligats a la inflació"}
_MKT = {".DE": "XETRA", ".AS": "AMS"}
for _k, (_n, _m, _i, _y, _t, _z, _p) in _ETFS.items():
    PRODUCTS[_k] = _etf(_n, _m, _i, _y, _MKT[_y[-3:]], _t, RF if _z in _RF_ZONES else RV, _z, _p)

PRODUCTS["4GLD"] = _etf("Xetra-Gold", "Deutsche Börse Commodities", "DE000A0S9GB0", "4GLD.DE", "XETRA", 0.0, "Or",
                        "Or", "Sense dividends (or físic)", kind="ETC")
PRODUCTS["ISLN"] = _etf("iShares Physical Silver ETC", "iShares (BlackRock)", "IE00B4NCWG09", "ISLN.L", "LSE", 0.20,
                        "Plata", "Plata", "Sense dividends (plata física)", ccy="USD", kind="ETC")

for _y, _n in {"SOL-USD": "Solana", "XRP-USD": "XRP", "BNB-USD": "BNB", "ADA-USD": "Cardano",
               "DOGE-USD": "Dogecoin", "AVAX-USD": "Avalanche", "DOT-USD": "Polkadot", "LINK-USD": "Chainlink", "LTC-USD": "Litecoin", "TRX-USD": "Tron"}.items():
    PRODUCTS[_y.split("-")[0]] = _crypto(_n, _y)

_ES, _US, _EU = "Accions espanyoles", "Accions dels EUA", "Accions europees"
STOCKS = {
    _ES: {"SAN.MC": "Banco Santander", "BBVA.MC": "BBVA", "ITX.MC": "Inditex", "IBE.MC": "Iberdrola",
          "TEF.MC": "Telefónica", "REP.MC": "Repsol", "CABK.MC": "CaixaBank", "AMS.MC": "Amadeus",
          "FER.MC": "Ferrovial", "AENA.MC": "Aena", "CLNX.MC": "Cellnex", "ELE.MC": "Endesa", "NTGY.MC": "Naturgy",
          "ENG.MC": "Enagás", "RED.MC": "Redeia (Red Eléctrica)", "GRF.MC": "Grifols", "ACS.MC": "ACS",
          "ANA.MC": "Acciona", "ANE.MC": "Acciona Energía", "ACX.MC": "Acerinox", "BKT.MC": "Bankinter",
          "SAB.MC": "Banco Sabadell", "UNI.MC": "Unicaja", "MAP.MC": "Mapfre", "MRL.MC": "Merlin Properties",
          "COL.MC": "Colonial", "IAG.MC": "IAG (Iberia)", "IDR.MC": "Indra", "LOG.MC": "Logista",
          "MTS.MC": "ArcelorMittal", "PUIG.MC": "Puig", "ROVI.MC": "Laboratorios Rovi", "SCYR.MC": "Sacyr",
          "SLR.MC": "Solaria", "FDR.MC": "Fluidra",
          "VIS.MC": "Viscofan", "EBRO.MC": "Ebro Foods", "CIE.MC": "CIE Automotive", "MEL.MC": "Meliá Hotels", "TRE.MC": "Técnicas Reunidas", "PHM.MC": "PharmaMar", "FAE.MC": "Faes Farma", "ALM.MC": "Almirall", "CAF.MC": "CAF", "A3M.MC": "Atresmedia", "ENC.MC": "Ence", "VID.MC": "Vidrala", "LDA.MC": "Línea Directa", "EDR.MC": "eDreams Odigeo", "APAM.MC": "Aperam", "GEST.MC": "Gestamp"},
    _US: {"AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet (Google)",
          "META": "Meta (Facebook)", "TSLA": "Tesla", "BRK-B": "Berkshire Hathaway", "AVGO": "Broadcom",
          "LLY": "Eli Lilly", "JPM": "JPMorgan Chase", "V": "Visa", "MA": "Mastercard", "UNH": "UnitedHealth",
          "JNJ": "Johnson & Johnson", "PG": "Procter & Gamble", "KO": "Coca-Cola", "PEP": "PepsiCo",
          "WMT": "Walmart", "COST": "Costco", "XOM": "ExxonMobil", "HD": "Home Depot", "MCD": "McDonald's",
          "NKE": "Nike", "DIS": "Disney", "NFLX": "Netflix", "AMD": "AMD", "INTC": "Intel", "ORCL": "Oracle",
          "ADBE": "Adobe", "NVO": "Novo Nordisk (ADR)",
          "CRM": "Salesforce", "CSCO": "Cisco", "ABBV": "AbbVie", "MRK": "Merck & Co.", "PFE": "Pfizer", "TMO": "Thermo Fisher", "ABT": "Abbott", "BAC": "Bank of America", "WFC": "Wells Fargo", "GS": "Goldman Sachs", "MS": "Morgan Stanley", "C": "Citigroup", "AXP": "American Express", "BLK": "BlackRock", "CVX": "Chevron", "COP": "ConocoPhillips", "LIN": "Linde", "CAT": "Caterpillar", "GE": "GE Aerospace", "HON": "Honeywell", "BA": "Boeing", "LMT": "Lockheed Martin", "RTX": "RTX", "UPS": "UPS", "UNP": "Union Pacific", "IBM": "IBM", "QCOM": "Qualcomm", "TXN": "Texas Instruments", "AMAT": "Applied Materials", "MU": "Micron", "INTU": "Intuit", "NOW": "ServiceNow", "UBER": "Uber", "PYPL": "PayPal", "SBUX": "Starbucks", "T": "AT&T", "VZ": "Verizon", "CMCSA": "Comcast", "PM": "Philip Morris", "MDLZ": "Mondelez", "CL": "Colgate-Palmolive", "TGT": "Target", "LOW": "Lowe's", "BKNG": "Booking", "SPGI": "S&P Global", "ISRG": "Intuitive Surgical", "AMGN": "Amgen", "GILD": "Gilead", "DE": "Deere", "PLTR": "Palantir", "TSM": "TSMC (ADR)", "BABA": "Alibaba (ADR)", "TM": "Toyota (ADR)", "SONY": "Sony (ADR)", "SHOP": "Shopify", "ANET": "Arista Networks", "PANW": "Palo Alto Networks"},
    _EU: {"ASML.AS": "ASML", "MC.PA": "LVMH", "OR.PA": "L'Oréal", "RMS.PA": "Hermès", "KER.PA": "Kering",
          "SAP.DE": "SAP", "SIE.DE": "Siemens", "ALV.DE": "Allianz", "MUV2.DE": "Munich Re", "DTE.DE": "Deutsche Telekom",
          "MBG.DE": "Mercedes-Benz", "BMW.DE": "BMW", "VOW3.DE": "Volkswagen", "ADS.DE": "Adidas", "BAS.DE": "BASF",
          "BAYN.DE": "Bayer", "IFX.DE": "Infineon", "DB1.DE": "Deutsche Börse", "TTE.PA": "TotalEnergies",
          "SAN.PA": "Sanofi", "AIR.PA": "Airbus", "BNP.PA": "BNP Paribas", "CS.PA": "AXA", "SU.PA": "Schneider Electric",
          "EL.PA": "EssilorLuxottica", "DG.PA": "Vinci", "ENEL.MI": "Enel", "ISP.MI": "Intesa Sanpaolo",
          "UCG.MI": "UniCredit", "RACE.MI": "Ferrari", "INGA.AS": "ING", "AD.AS": "Ahold Delhaize",
          "PRX.AS": "Prosus", "ABI.BR": "AB InBev",
          "AI.PA": "Air Liquide", "SAF.PA": "Safran", "RI.PA": "Pernod Ricard", "BN.PA": "Danone", "ORA.PA": "Orange", "STLAM.MI": "Stellantis", "ENI.MI": "Eni", "G.MI": "Generali", "PHIA.AS": "Philips", "HEIA.AS": "Heineken", "ADYEN.AS": "Adyen", "WKL.AS": "Wolters Kluwer", "ASM.AS": "ASM International", "RHM.DE": "Rheinmetall", "DHL.DE": "DHL Group", "EOAN.DE": "E.ON", "RWE.DE": "RWE", "HEN3.DE": "Henkel", "DBK.DE": "Deutsche Bank", "CBK.DE": "Commerzbank", "MTX.DE": "MTU Aero Engines", "KBC.BR": "KBC", "UCB.BR": "UCB", "NOKIA.HE": "Nokia", "KNEBV.HE": "Kone", "NDA-FI.HE": "Nordea", "CAP.PA": "Capgemini", "SGO.PA": "Saint-Gobain", "ACA.PA": "Crédit Agricole", "PRY.MI": "Prysmian"},
}
_SMKT = {".MC": "BME", ".DE": "XETRA", ".AS": "AMS", ".PA": "PAR", ".MI": "MIL", ".BR": "BRU", ".HE": "OTHER"}
for _z, _lst in STOCKS.items():
    for _y, _n in _lst.items():
        _sfx = "." + _y.split(".")[-1] if "." in _y else ""
        PRODUCTS[f"S:{_y}"] = _stock(_n, _y, _SMKT.get(_sfx, "US"), _z, "USD" if _z == _US else "EUR")


# Producte per defecte de cada zona (el que fan servir les carteres optimitzades amb «tots els actius»)
DEFAULT_BY_ZONE = {"Món": "EUNL", "EUA (S&P 500)": "SXR8", "EUA tecnologia (Nasdaq 100)": "SXRV",
                   "Europa": "IMAE", "Zona euro (Euro Stoxx 50)": "EUN2", "Espanya (IBEX 35)": "LYXIB",
                   "Emergents": "IS3N", "Bons de govern zona euro": "IEGA",
                   "Bons globals (cobertura en euros)": "AGGH", "Or": "IGLN", "Bitcoin": "BTC",
                   "Ethereum": "ETH", "Efectiu": "CASH"}

ICON = {"Món": "", "EUA (S&P 500)": "", "EUA tecnologia (Nasdaq 100)": "", "Europa": "",
        "Zona euro (Euro Stoxx 50)": "", "Espanya (IBEX 35)": "", "Emergents": "",
        "Bons de govern zona euro": "", "Bons globals (cobertura en euros)": "", "Or": "",
        "Bitcoin": "", "Ethereum": "Ξ", "Efectiu": "", "Japó": "", "Índia": "",
        "Xina": "", "Empreses petites (small caps)": "", "Dividends": "", "Immobiliari (REIT)": "",
        "Sectors i temàtics": "", "Accions espanyoles": "", "Accions dels EUA": "",
        "Accions europees": "", "Monetari i curt termini (euros)": "", "Bons d'empresa en euros": "",
        "Bons del Tresor dels EUA": "", "Bons lligats a la inflació": "", "Plata": "",
        "Altres criptomonedes": ""}


# Fiabilitat de la mostra (calculat el 24/12/2026 amb la capitalització de Yahoo Finance de cada acció)
WORLD_MCAP_USD_T = 157.8          # capitalització borsària mundial, bilions de $ (SIFMA Capital Markets Fact Book 2026, dada del 2025)
WORLD_MCAP_SRC = "https://www.sifma.org/news/blog/2026-capital-markets-fact-book-key-findings"
STOCKS_MCAP_USD_T = 57.0          # suma de les accions individuals del catàleg
WORLD_ETF_COVERAGE = "90-95 %"    # el FTSE All-World (VWCE/VWRL) cobreix aquest % de la capitalització invertible
WORLD_ETF_SRC = "https://www.lseg.com/en/ftse-russell/indices/ftseall-world"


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

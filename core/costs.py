"""Comissions dels brókers (clients minoristes a Espanya).

Fonts consultades el 19/12/2026 (Trade Republic, Interactive Brokers, ING i Openbank el 24/12/2026):
  * DEGIRO: https://www.degiro.es/tarifas (pàgina oficial; «tarifas actualizadas el 01.10.2025»).
  * CaixaBank: https://www.caixabank.es/particular/bolsa-mercados/tarifas.html (tarifa oficial sense pack,
    IVA inclòs) i https://www.caixabank.es/particular/bolsa-mercados/etfs.html («els ETF tenen les mateixes
    comissions que les accions»).
  * MyInvestor: la web oficial (myinvestor.es/tarifas) no deixa llegir-la a programes automàtics. Les xifres
    són les que publica la taula comparativa oficial de DEGIRO (degiro.es/tarifas) i coincideixen amb les de
    diverses webs de comparació (Rankia, Finect). Cal confirmar-les a myinvestor.es/tarifas.

Què NO s'ha pogut verificar i com es tracta (es mostra a l'app):
  * Comissió de compra de fons indexats a DEGIRO i CaixaBank: no publicada a les pàgines llegides → 0 €.
  * Canvi de divisa a CaixaBank: no publicat a la pàgina de tarifes → 0 %.
  * Accions d'altres borses europees a DEGIRO: no surt a la pàgina oficial → 3,90 € + 1 € (webs comparatives).
  * Cap dels tres brókers ven criptomonedes directament en aquest model: la cripto es compra en un
    exchange i es calcula amb la comissió que triï l'usuari (per defecte 0 %).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

FOREIGN_MARKETS = {"XETRA", "AMS", "PAR", "MIL", "BRU", "LSE", "US", "OTHER"}


@dataclass(frozen=True)
class Fee:
    """Comissió d'una operació: fix + % amb mínim i màxim. `tier` = (llindar, %): per sota del llindar
    s'aplica el fix, per sobre el % (cas de CaixaBank mercat internacional)."""
    fixed: float = 0.0
    pct: float = 0.0
    min: float = 0.0
    max: float = math.inf
    tier: tuple[float, float] | None = None

    def __call__(self, amount: float) -> float:
        if amount <= 0:
            return 0.0
        if self.tier:
            thr, pct = self.tier
            return self.fixed if amount < thr else amount * pct
        return self.fixed + min(max(amount * self.pct, self.min), self.max)


@dataclass(frozen=True)
class Broker:
    key: str
    name: str
    url: str
    etf_home: Fee            # ETF que cotitza a la Bolsa de Madrid
    etf_foreign: Fee         # ETF/ETC d'altres borses
    stock_home: Fee
    stock_foreign: Fee
    fund: Fee                # fons d'inversió
    fx_pct: float = 0.0      # canvi de divisa (productes que no cotitzen en euros)
    custody_home: tuple[float, float] | None = None      # (% semestral, mínim € per valor i semestre)
    custody_foreign: tuple[float, float] | None = None
    connectivity: tuple[float, float] | None = None      # (% del compte, màxim € per borsa estrangera i any)
    verified: str = ""
    unverified: list[str] = field(default_factory=list)

    def trade_cost(self, amount: float, product: dict, crypto_pct: float = 0.0) -> float:
        """Comissió (més canvi de divisa) d'una compra o venda de `amount` euros."""
        if amount <= 0:
            return 0.0
        m, kind = product.get("market"), product.get("kind", "")
        if m in ("CASH", "INDEX"):
            return 0.0
        if m == "CRYPTO":
            return amount * crypto_pct
        if m == "FUND":
            fee = self.fund(amount)
        elif kind in ("ETF", "ETC"):
            fee = (self.etf_home if m == "BME" else self.etf_foreign)(amount)
        else:
            fee = (self.stock_home if m == "BME" else self.stock_foreign)(amount)
        if product.get("ccy", "EUR") != "EUR":
            fee += amount * self.fx_pct
        return fee

    def custody(self, value: float, product: dict) -> float:
        """Custòdia d'un semestre d'una posició."""
        m = product.get("market")
        if value <= 0 or m in ("CASH", "INDEX", "CRYPTO", "FUND"):
            return 0.0
        rule = self.custody_home if m == "BME" else self.custody_foreign
        if not rule:
            return 0.0
        pct, mn = rule
        return max(value * pct, mn)

    def connectivity_year(self, account_value: float, markets: set[str]) -> float:
        if not self.connectivity:
            return 0.0
        pct, mx = self.connectivity
        n = len(markets & FOREIGN_MARKETS)
        return n * min(account_value * pct, mx)


NONE = Broker("none", "Sense comissions (comparació teòrica)", "", Fee(), Fee(), Fee(), Fee(), Fee(),
              verified="Sense costos de bròker: serveix per veure l'efecte de les comissions.")

DEGIRO = Broker(
    "degiro", "DEGIRO", "https://www.degiro.es/tarifas",
    etf_home=Fee(fixed=3.0), etf_foreign=Fee(fixed=3.0),            # «ETFs Globales»: 2 € + 1 € de tramitació
    stock_home=Fee(fixed=2.0),                                     # Bolsa de Madrid: 1 € + 1 €
    stock_foreign=Fee(fixed=4.90),                                 # altres borses europees: 3,90 € + 1 € (no oficial)
    fund=Fee(),
    fx_pct=0.0025,                                                 # AutoFX 0,25 %
    connectivity=(0.0025, 2.50),                                   # 0,25 % del compte, màx. 2,50 €/any i borsa
    verified="Oficial (degiro.es/tarifas): ETF globals 2 € + 1 € de tramitació; si l'ETF és de la «Selecció "
             "principal» costa 1 €. Accions de Madrid i EUA 1 € + 1 €. Custòdia 0 €. Canvi de divisa 0,25 %. "
             "Connectivitat 0,25 % del valor del compte amb un màxim de 2,50 € l'any per cada borsa estrangera "
             "(no s'aplica a la Bolsa de Madrid).",
    unverified=["Comissió dels fons d'inversió: no publicada a la pàgina de tarifes → es calcula a 0 €.",
                "Accions d'altres borses europees: 3,90 € + 1 € segons webs comparatives (no oficial)."],
)
# Les accions dels EUA a DEGIRO també són 1 € + 1 €
DEGIRO_US = Fee(fixed=2.0)

MYINVESTOR = Broker(
    "myinvestor", "MyInvestor", "https://myinvestor.es/tarifas/",
    etf_home=Fee(pct=0.0012, min=1.0, max=25.0), etf_foreign=Fee(pct=0.0012, min=1.0, max=25.0),
    stock_home=Fee(pct=0.0012, min=3.0, max=25.0), stock_foreign=Fee(pct=0.0012, min=3.0, max=25.0),
    fund=Fee(),                                                    # fons indexats: 0 € de compra, venda i traspàs
    fx_pct=0.0030,
    verified="ETF 0,12 % (mín. 1 €, màx. 25 €); accions 0,12 % (mín. 3 €, màx. 25 €); fons indexats sense "
             "comissió de compra, venda ni custòdia; canvi de divisa 0,30 %.",
    unverified=["Xifres de la taula comparativa oficial que publica degiro.es/tarifas i de webs de comparació "
                "(Rankia, Finect): confirma-les a myinvestor.es/tarifas."],
)

CAIXABANK = Broker(
    "caixabank", "CaixaBank (sense pack)", "https://www.caixabank.es/particular/bolsa-mercados/tarifas.html",
    etf_home=Fee(pct=0.0065, min=10.0), etf_foreign=Fee(fixed=36.0, tier=(15_000, 0.0025)),
    stock_home=Fee(pct=0.0065, min=10.0), stock_foreign=Fee(fixed=36.0, tier=(15_000, 0.0025)),
    fund=Fee(),
    fx_pct=0.0,
    custody_home=(0.0010, 6.0), custody_foreign=(0.0040, 15.0),
    verified="Oficial (caixabank.es, tarifa sense pack, IVA inclòs): mercat nacional 0,65 % (mín. 10 €); "
             "internacional 36 € per operació fins a 15.000 € i 0,25 % a partir de 15.000 €. Custòdia semestral "
             "0,10 % (mín. 6 €) nacional i 0,40 % (mín. 15 €) internacional, per valor. Els ETF paguen el mateix "
             "que les accions.",
    unverified=["Comissió de subscripció de fons: no publicada (consultar el folleto del fons) → 0 €.",
                "Canvi de divisa: no publicat a la pàgina de tarifes → 0 %.",
                "Amb un pack de compravenda (de 7,26 € a 36,30 €/mes) les tarifes nacionals baixen; no es modelitza."],
)

TRADE_REPUBLIC = Broker(
    "traderepublic", "Trade Republic", "https://traderepublic.com/es-es",
    etf_home=Fee(fixed=1.0), etf_foreign=Fee(fixed=1.0), stock_home=Fee(fixed=1.0), stock_foreign=Fee(fixed=1.0),
    fund=Fee(fixed=1.0),
    fx_pct=0.0,                                                    # opera en euros a la seva borsa (LS Exchange)
    verified="1 € per ordre a qualsevol producte i import (les inversions periòdiques són gratuïtes). Sense "
             "custòdia ni manteniment. Tots els productes es compren en euros.",
    unverified=["Xifres de webs de comparació (justETF, Rankia, HelpMyCash): confirma-les a la llista de preus "
                "oficial de traderepublic.com.",
                "No ven fons d'inversió tradicionals: un fons es calcula com un ETF (1 €)."],
)

INTERACTIVE_BROKERS = Broker(
    "ibkr", "Interactive Brokers", "https://www.interactivebrokers.ie/en/pricing/commissions-stocks-europe.php",
    etf_home=Fee(pct=0.0005, min=1.25, max=29.0), etf_foreign=Fee(pct=0.0005, min=1.25, max=29.0),
    stock_home=Fee(pct=0.0005, min=1.25, max=29.0), stock_foreign=Fee(pct=0.0005, min=1.25, max=29.0),
    fund=Fee(pct=0.0005, min=1.25, max=29.0),
    fx_pct=0.0002,                                                 # canvi de divisa ≈ 0,002 % (+ mínim 2 $)
    verified="Oficial (interactivebrokers.ie, tarifa «tiered» europea): 0,05 % de l'import, mínim 1,25 € i màxim "
             "29 € per ordre. Sense custòdia. Canvi de divisa gairebé gratuït.",
    unverified=["Les accions dels EUA es cobren per acció (0,0035 $, mín. 0,35 $); aquí s'aproximen amb la "
                "tarifa europea.", "Canvi de divisa: s'aproxima a 0,02 % (no inclou el mínim de 2 $)."],
)

ING = Broker(
    "ing", "ING (Broker Naranja)", "https://www.ing.es/broker-naranja",
    etf_home=Fee(fixed=3.0, pct=0.001), etf_foreign=Fee(fixed=3.0, pct=0.001),
    stock_home=Fee(fixed=3.0, pct=0.001), stock_foreign=Fee(fixed=3.0, pct=0.001),
    fund=Fee(),
    fx_pct=0.005,
    verified="3 € + 0,10 % per operació, al mercat nacional i a l'internacional (amb 15 operacions o més al "
             "trimestre baixa a 1,5 € + 0,05 %). Sense custòdia. Canvi de divisa 0,50 %.",
    unverified=["Xifres de webs de comparació (Rankia, Finect, Funds Society): confirma-les al PDF de tarifes "
                "d'ing.es.", "No inclou el cànon de borsa ni els 4,84 € per trimestre sense operar."],
)

OPENBANK = Broker(
    "openbank", "Openbank", "https://www.openbank.es/inversiones/invertir-etfs",
    etf_home=Fee(fixed=1.0), etf_foreign=Fee(fixed=1.0), stock_home=Fee(fixed=1.0), stock_foreign=Fee(fixed=1.0),
    fund=Fee(),
    fx_pct=0.01,
    verified="Des de l'octubre de 2026: 1 € per operació d'accions i ETF a qualsevol mercat i import, i sense "
             "custòdia. Canvi de divisa 1 %.",
    unverified=["Xifres de la nota de premsa d'Openbank i de webs de comparació (Finect, Finantres): confirma-les "
                "a «Tarifas Tú Inviertes» d'openbank.es.", "Les simulacions anteriors a l'octubre de 2026 fan "
                "servir igualment la tarifa nova."],
)

BROKERS: dict[str, Broker] = {b.key: b for b in (DEGIRO, MYINVESTOR, CAIXABANK, TRADE_REPUBLIC, INTERACTIVE_BROKERS,
                                                 ING, OPENBANK, NONE)}


def trade_cost(broker: Broker, amount: float, product: dict, crypto_pct: float = 0.0) -> float:
    # cas especial: accions dels EUA a DEGIRO (1 € + 1 €)
    if broker.key == "degiro" and product.get("market") == "US" and product.get("kind") == "Acció":
        return DEGIRO_US(amount) + amount * broker.fx_pct
    return broker.trade_cost(amount, product, crypto_pct)

# CarteraLab · comparador de carteres amb dades reals

Aplicació web (part pràctica del TFG *Anàlisi comparativa de la rendibilitat i el risc de la inversió en
renda variable i criptomonedes*). L'usuari introdueix el % de la seva cartera en cada actiu i l'app mostra,
amb preus històrics reals, com hauria anat i com haurien anat diverses alternatives.

## Què fa
- **Cartera de l'usuari**: S&P 500, IBEX 35, Bitcoin, Ethereum, or, Nasdaq 100, Euro Stoxx 50, MSCI World,
  bons EUA, efectiu… i qualsevol altre ticker de Yahoo Finance en EUR o USD.
- **Alternatives automàtiques**: sense cripto, 10 % i 20 % en cripto, equiponderada, paritat de risc,
  mínima volatilitat i màxim Sharpe. També una variant manual amb lliscadors.
- **Gràfics**: evolució del valor, caigudes (drawdown), rendiment per any, correlacions i frontera eficient.
- **Indicadors**: CAGR, volatilitat, caiguda màxima, Sharpe, Sortino, Calmar, VaR i CVaR 95 %, millor i pitjor
  any, i el % de finestres d'un any en què cada alternativa supera la cartera de l'usuari.
- **Dades contrastades**: cada sèrie es descarrega de Yahoo Finance i es compara mes a mes amb una font
  independent (FRED de la Reserva Federal, Banc Mundial, Banc d'Espanya, BCE). El resultat es mostra a la pestanya
  «Fonts i verificació». També es poden descarregar en CSV els preus utilitzats.

| Actiu | Font principal | Font de contrast |
|---|---|---|
| S&P 500 | Yahoo `^GSPC` | FRED `SP500` |
| IBEX 35 | Yahoo `^IBEX` | Banc d'Espanya, taula TI_1_6 (Bolsa de Madrid / CNMV), diari |
| Euro Stoxx 50 | Yahoo `^STOXX50E` | BCE, sèrie `FM.M.U2.EUR.DS.EI.DJES50I.HSTA`, mitjana mensual |
| Bitcoin | Yahoo `BTC-USD` | FRED `CBBTCUSD` (Coinbase) |
| Ethereum | Yahoo `ETH-USD` | FRED `CBETHUSD` (Coinbase) |
| Or | Yahoo `GC=F` | Banc Mundial (Pink Sheet), mitjana mensual |
| Nasdaq 100 | Yahoo `^NDX` | FRED `NASDAQ100` |
| EUR/USD | FRED `DEXUSEU` (oficial) | Yahoo `EURUSD=X` |

## Executar-la al teu ordinador
```bash
cd comparador-carteres
python -m venv .venv && source .venv/bin/activate   # a Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
S'obre a `http://localhost:8501`. La primera càrrega triga uns segons, perquè descarrega les dades.

## Publicar-la perquè la pugui fer servir tothom (gratis)
1. Puja aquesta carpeta a un repositori de GitHub.
2. Ves a <https://share.streamlit.io>, inicia sessió amb GitHub i tria *Create app*.
3. Selecciona el repositori, branca `main` i fitxer `app.py`. Obtindràs un enllaç públic.

## Proves
```bash
pip install pytest && python -m pytest tests
```
Les proves comproven les fórmules amb sèries inventades. L'app, en canvi, sempre fa servir dades reals.

## Limitacions (per a la memòria del TFG)
- Els índexs (S&P 500, IBEX 35, Nasdaq, Euro Stoxx) són **de preus**: no inclouen dividends.
- No es tenen en compte comissions, impostos ni el diferencial de compra-venda.
- Les carteres optimitzades (mínima volatilitat, màxim Sharpe, paritat de risc) es calculen amb les dades
  del mateix període: tenen **biaix a posteriori** i no són una predicció.
- Amb Ethereum a la cartera, el període comença el novembre de 2017 (primera dada a Yahoo).
- Rendiments passats no garanteixen rendiments futurs. Eina educativa, no és assessorament financer.

## Estructura
```
app.py              interfície web (Streamlit + Plotly)
core/data.py        descàrrega de dades i contrast amb segona font
core/portfolio.py   simulació, indicadors i carteres alternatives
tests/              proves automàtiques
```

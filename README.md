# CarteraLab · crea i compara carteres amb productes i dades reals

Aplicació web (part pràctica del TFG *Anàlisi comparativa de la rendibilitat i el risc de la inversió en
renda variable i criptomonedes*). L'usuari introdueix el % de la seva cartera en cada actiu i l'app mostra,
amb preus històrics reals, com hauria anat i com haurien anat diverses alternatives.

## Què fa (pas a pas)
1. **👤 Perfil**: quatre preguntes (horitzó, reacció a una caiguda, objectiu, experiència) donen un perfil
   conservador, moderat o agressiu i proposen una cartera de partida. Aquí es tria el **bròker** (DEGIRO,
   MyInvestor, CaixaBank o «sense comissions»), l'import i el rebalanceig.
2. **🧺 Cartera**: plantilles o cartera **des de zero**. Per afegir un actiu tries la categoria (renda variable,
   renda fixa, or, cripto, efectiu), la **zona o índex** (Món, EUA, Nasdaq, Europa, zona euro, Espanya,
   emergents…) i el **producte concret** (ETF o fons indexat amb gestora, ISIN i TER). També es pot buscar
   qualsevol acció, ETF o fons de Yahoo Finance o del Financial Times pel nom, el codi o l'ISIN. Els % **s'ajusten sols al 100 %**.
3. **📊 Resultats**: rànquing complet contra alternatives (sense cripto, 10 % i 20 % cripto, equiponderada,
   paritat de risc, mínima volatilitat, màxim Sharpe i la variant que creïs tu), amb els **productes concrets** de
   cada alternativa, les **comissions** del bròker (i la mateixa cartera a cada bròker), gràfics d'evolució,
   caigudes, any a any, risc/rendiment i correlacions, i el contrast de les dades amb fonts independents.
4. **💡 Conclusions**: per què ha anat així (aportació de cada producte, composició de les guanyadores,
   diversificació), el pes de les comissions, una **prova de futur** (optimitzar amb la primera meitat del període i
   mirar la segona) i lliçons per invertir en el futur.
5. **📁 Les meves carteres**: desar carteres, tornar-les a obrir i **seguir-les en viu** amb preus reals des del
   dia que les desis. Al teu ordinador es desen a `dades_usuari/`; a la versió web es descarreguen i es tornen a
   pujar en un fitxer.

## Productes i dades
- **Dues fonts de preus.** Yahoo Finance és la principal per a ETF, accions, índexs i cripto. El **Financial Times**
  (markets.ft.com) és la segona: s'hi busquen els valors que no són a Yahoo (sobretot fons d'inversió, per ISIN) i
  és la font dels fons indexats del catàleg, perquè té l'històric des del 2000 i no només des del 2018. Comprovat:
  per al Vanguard Global Stock (IE00B03HD191) la diferència mediana entre FT i Yahoo és del 0,007 % (2.266 dies).
- Preus diaris de **Yahoo Finance** (ajustats per dividends). Cada producte té el seu ISIN; el codi de Yahoo s'ha
  comprovat amb el nom que retorna Yahoo. TER: fitxa de justETF de cada ISIN i documents de costos de Vanguard
  (consultats el 19/12/2026). Llista completa a `core/products.py`.
- Els índexs (S&P 500, IBEX 35, Euro Stoxx 50, Nasdaq 100, or) i la cripto es contrasten amb una segona font, i
  cada ETF es compara amb el seu índex (correlació mensual):

| Índex | Font principal | Font de contrast |
|---|---|---|
| S&P 500 | Yahoo `^GSPC` | FRED `SP500` |
| IBEX 35 | Yahoo `^IBEX` | Banc d'Espanya, taula TI_1_6 |
| Euro Stoxx 50 | Yahoo `^STOXX50E` | BCE `FM.M.U2.EUR.DS.EI.DJES50I.HSTA` (mitjana mensual) |
| Bitcoin / Ethereum | Yahoo `BTC-USD` / `ETH-USD` | FRED `CBBTCUSD` / `CBETHUSD` (Coinbase) |
| Or | Yahoo `GC=F` | Banc Mundial (Pink Sheet), mitjana mensual |
| Nasdaq 100 | Yahoo `^NDX` | FRED `NASDAQ100` |
| EUR/USD | FRED `DEXUSEU` (oficial) | Yahoo `EURUSD=X` |

## Aspecte i watchlist
Tema fosc inspirat en plataformes de gràfics (fons negre, verd/vermell per a pujades i baixades). A la dreta hi ha
una **watchlist** amb els principals índexs (S&P 500, Nasdaq 100, Dow Jones, IBEX 35, Euro Stoxx 50, DAX), cripto,
or, EUR/USD i accions (Apple, Nvidia, Microsoft, Santander, Inditex, Iberdrola): últim preu, variació del dia,
mini-gràfic d'un mes i gràfic de 1 dia a 5 anys. Es refresca sola cada minut i s'hi poden afegir codis propis.

## Correus de subscriptors
Al pas 1 (Perfil) l'usuari pot deixar el seu correu per rebre novetats, sempre amb una casella de consentiment
explícit (RGPD/LSSI). A l'ordinador es desen a `dades_usuari/subscriptors.csv`. Al núvol es desen en un full de
Google Sheets del propietari mitjançant l'script `extres/subscriptors_apps_script.js` (instruccions a dins); fins
que no es posa la seva adreça als Secrets de l'app (`SUBSCRIBE_URL`), la casella no apareix a la versió publicada.

## Comissions (core/costs.py)
| Bròker | Font | Model |
|---|---|---|
| DEGIRO | degiro.es/tarifas (oficial) | ETF 2 € + 1 € (l'app aplica sempre aquests 3 €; els ETF de la Selecció principal en costen 1), accions Madrid/EUA 1 € + 1 €, custòdia 0, divisa 0,25 %, connectivitat 0,25 % del compte (màx. 2,50 €/any per borsa estrangera) |
| MyInvestor | comparativa oficial de degiro.es i webs de comparació | ETF 0,12 % (mín. 1 €, màx. 25 €), accions 0,12 % (mín. 3 €), fons indexats 0 €, custòdia 0, divisa 0,30 % |
| CaixaBank (sense pack) | caixabank.es/particular/bolsa-mercados/tarifas.html (oficial) | nacional 0,65 % (mín. 10 €), internacional 36 € (< 15.000 €) o 0,25 %, custòdia semestral 0,10 % (mín. 6 €) nacional i 0,40 % (mín. 15 €) internacional |

Es resten a la compra inicial, a cada rebalanceig, a la custòdia (juny i desembre) i a la connectivitat (desembre).
El TER ja és dins del preu dels productes i no es torna a restar. El que no s'ha pogut verificar (fons a DEGIRO i
CaixaBank, divisa a CaixaBank) es calcula a 0 i l'app ho avisa.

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
- Els índexs de referència (S&P 500, IBEX 35, Nasdaq, Euro Stoxx) són **de preus**: no inclouen dividends ni
  costos. Els ETF i fons sí que inclouen dividends i TER.
- Es tenen en compte les comissions del bròker però no els impostos (IRPF) ni el diferencial de compra-venda.
- Les tarifes són les publicades el desembre de 2026 i poden canviar.
- Les dades d'alguns ETF comencen el 2014 (els fons, gràcies al Financial Times, arriben fins al 2000).
- La watchlist mostra preus de Yahoo amb uns minuts de retard (no és un feed en temps real de borsa).
- Les carteres optimitzades (mínima volatilitat, màxim Sharpe, paritat de risc) es calculen amb les dades
  del mateix període: tenen **biaix a posteriori** i no són una predicció.
- Amb Ethereum a la cartera, el període comença el novembre de 2017 (primera dada a Yahoo).
- Rendiments passats no garanteixen rendiments futurs. Eina educativa, no és assessorament financer.

## Estructura
```
app.py              interfície web (Streamlit + Plotly)
core/data.py        descàrrega de dades, cercador i contrast amb segona font
core/products.py    catàleg de productes reals (ISIN, gestora, TER, font)
core/costs.py       comissions de DEGIRO, MyInvestor i CaixaBank
core/portfolio.py   simulació (amb comissions), indicadors, alternatives i prova de futur
core/storage.py     desar el perfil i les carteres
tests/              proves automàtiques
```

# Financial Myth Hunter (Cazador de mitos financieros)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Tests: 243 passing](https://img.shields.io/badge/tests-243%20passing-brightgreen.svg)](mitos/)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey.svg)](LICENSE)

🇪🇸 [Versión en español](README.es.md)

> **Educational project. Not financial advice.**

Reproducible backtests of popular investing claims. Each myth ends in one verdict: **True**, **Myth** or **It depends** (and "It depends" says on what).

It reuses the engine of [inversion-lab](https://github.com/MiguelDiezV/inversion-lab) (data, contribution simulator, XIRR, walk-forward).

## Results

| # | Myth | Verdict | Key figure |
|---|---|---|---|
| 01 | ["Investing a lump sum beats investing monthly"](mitos/01_aportacion_unica/informe.md) | **True** | Investing a lump sum beats spreading it over 12 months in 73% of MSCI World windows and 72% of S&P 500 windows since 1871 (Shiller data). Median advantage: +5.1% and +4.6% |
| 02 | ["Miss the 10 best days and you lose half your return"](mitos/02_mejores_dias/informe.md) | **It depends** | Without the 10 best days, the S&P 500's annual return over 20 years falls by 43.8% (median; "True" required 45%). Without the 10 best and the 10 worst days, it barely changes |
| 03 | ["Buy the dip"](mitos/03_comprar_caidas/informe.md) | **Myth** | Waiting for a 10% drop beats investing every month in 26.7% of 10-year windows in the US and 16.3% in MSCI World (median −1.7% and −2.5% of final money). In Japan since 1990, though, waiting wins (exploratory) |
| 04 | ["Get out when the market falls below its 200-day moving average"](mitos/04_media_200/informe.md) | **It depends** | It protects, but it costs money. Over 10-year windows, the typical maximum drawdown in the US falls from 34% to 20%, but the rule ends with more money than staying invested in only 33% of them (World: 38%), with a median of −11% (World: −36%). In World the protection is not firm |

- **Lump sum:** invest all the money on day one.
- **DCA** (dollar-cost averaging): invest equal amounts every month instead of all at once.
- **10-year window:** one simulated decade starting in a given month. There is one window per start month, so windows overlap.

![Myth 04: protection and money in each 10-year window](mitos/04_media_200/figuras/dinero_y_proteccion.png)

*Myth 04. Each dot is one 10-year window: US on the left (Kenneth French data, USD), MSCI World on the right (EUR). Horizontal axis: protection, in percentage points. It is the maximum drawdown of a fixed stock/cash mix minus that of the 200-day rule. The mix always keeps the same percentage in stocks, equal to the fraction of time the rule is invested. Right of zero, the rule fell less. Vertical axis: money, the rule's final wealth divided by staying 100% invested, minus 1. Above zero, the rule ended with more. Chart labels are in Spanish: "protege" = protects, "gana" / "pierde" = gains / loses money, "ventanas" = windows.*

## How each myth is tested

- **Rules first.** The rule, the verdict thresholds and the sensitivity variants are written in the report and committed before any result is computed. Later clarifications are dated.
- **Rolling windows.** There is one window per start month, and the windows overlap. The percentages describe history, so there are no p-values.
- **Costs, cash and taxes where they matter.** Myth 04 charges 0.10% per trade and has a variant with Spanish taxes for an ETF. In Myths 03 and 04, money waiting in cash earns the short-term rate (1-month T-bill in the US, EONIA/€STR in euros).
- **Sensitivity and exploratory analyses are kept apart.** All pre-registered variants are reported. Analyses defined after seeing the main result (placebo, bootstrap, other markets…) are labelled as exploratory and do not decide the verdict.
- **Tests and a clean clone.** 243 tests. Each myth's scripts rebuild its results from scratch, and a clean clone gives byte-identical CSVs and figures.

## A data bug found in review

Myths 01, 03 and 04 convert MSCI World (and EM) prices to euros, and they used Yahoo's EUR/USD rate. An AI-assisted review of the results compared it with the Federal Reserve series (FRED `DEXUSEU`). Since August 2010, the rate Yahoo gives for a day is, in practice, the previous day's. The source is now FRED. Myths 01, 03 and 04 were recomputed and no verdict changed. But it showed that the protection in Myth 04 for World is not firm: in the 10-year windows that start from 2011, it protects in 39% of them with FRED and in 96–100% with two other versions of the data ([Myth 04 report](mitos/04_media_200/informe.md)).

## How it was built

I built this with Claude and Claude Code, which wrote most of the code and drafted the reports. I chose the claims and approved the rules and thresholds before any result was computed.

## Limitations

- **Few independent periods.** The windows overlap: the US data give about 10 non-overlapping 10-year periods, MSCI World about 2.5, and Myth 02 about 1.9 periods of 20 years.
- **MSCI World before 2017 is synthetic** (55% SPY + 45% EFA). World and EM are US-listed ETFs converted to euros, not the UCITS funds a Spanish investor would buy.
- **Costs and taxes are simplified.** Myths 01 to 03 have no costs or taxes. Myth 04 applies taxes only in its ETF variant for World, with simplifications that work against the rule.
- **Other markets give other answers.** With French data for Japan, Europe and Asia-Pacific since 1990, waiting for a dip won in Japan (Myth 03), and the 200-day rule would be "True" in Europe and Asia-Pacific and a "Myth" in Japan (Myth 04). The US is one of the markets that did best.

## Install

```bash
git clone https://github.com/MiguelDiezV/inversion-lab ../inversion-lab
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   ·   Linux/macOS: source .venv/bin/activate
pip install -e "../inversion-lab[dev]"
python -m pytest
```

## Reproduce

One manual step: the MSCI World and EM prices come from `inversion-lab/data/processed/precios_eur.csv`, which is not in git (Yahoo prices are not redistributed). Build it once:

```bash
cd ../inversion-lab
python scripts/fase1_datos.py
cd ../cazador-mitos
```

Then run each myth:

```bash
python mitos/01_aportacion_unica/analisis.py

python mitos/02_mejores_dias/analisis.py
python mitos/02_mejores_dias/revisar_datos.py

python mitos/03_comprar_caidas/revisar_datos.py
python mitos/03_comprar_caidas/analisis.py
python mitos/03_comprar_caidas/robustez.py          # exploratory analyses (~40 s)
python mitos/03_comprar_caidas/figuras.py

python mitos/04_media_200/analisis.py
python mitos/04_media_200/robustez.py               # exploratory analyses (~20 min)
python mitos/04_media_200/figuras.py
python mitos/04_media_200/contraste_divisa.py       # FX correction contrast
python mitos/04_media_200/posteriores.py            # post-hoc calculations
```

- Shiller, Kenneth French, ECB EONIA/€STR and other Yahoo data download on first use and are cached in `inversion-lab/data/raw/`.
- In Myths 02 to 04 the data end on fixed dates, so the windows are the same whenever you run them. Myth 01 uses data up to the download date. The placebo and bootstrap use fixed seeds.
- Checked on 27 Dec 2026: with a clean clone of both repos, a new venv and the inversion-lab data cache, the tests pass and the CSVs and figures come out byte-identical. A fresh Yahoo download can change some decimals.

Details and run times for each script: [README.es.md](README.es.md#reproducir).

## Structure

```
mitos/NN_nombre/
├── analisis.py   # rebuilds the whole myth from scratch
├── informe.md    # follows plantilla/informe.md
├── figuras/
└── test_*.py     # tests for the myth
```

The reports, code comments and charts are in Spanish.

## License

[MIT](LICENSE) © Miguel Diez

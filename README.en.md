# ETF UMR Research

A standalone V1 research baseline for ETF momentum and reversal. It implements a true-range-weighted UMR signal, dynamic eligibility, exposure-group deduplication, next-session execution and cost-aware reporting.

[中文 README](README.md) · [Data contract](docs/DATA_CONTRACT.md) · [Methodology](docs/METHODOLOGY.md) · [Historical results](docs/RESULTS.md)

## Research finding

In the original 2016-10-31 to 2026-09-30 research ledger, TR-UMR120 had similar annualized returns to MOM20 with lower volatility and drawdown:

| Historical baseline | CAGR | Sharpe RF=0 | Max drawdown |
|---|---:|---:|---:|
| TR-UMR120 | 7.16% | 0.459 | -35.53% |
| MOM20 | 6.97% | 0.383 | -52.06% |

These are original historical research results, not the output of the bundled artificial dataset. Window length and research settings differ across comparisons; the figures do not identify a pure causal or risk-adjusted alpha contribution.

![Historical V1 research](docs/assets/v1_historical.png)

## Quick start

Use Python 3.12 and an isolated environment. Activate it with the appropriate command for your OS, then:

```bash
python -m pip install -r requirements.txt
python -m umr_v1 demo --out runs/demo
python -m unittest discover -s tests -v
```

The demo needs no API account, downloads or sibling repositories. Output folders must be new or empty. Alternatively create the Conda environment from `environment.yml`. For use outside the source checkout, install with `python -m pip install .`. Both the example dataset and configuration are bundled in the wheel; `python -m umr_v1 demo --out runs/demo` then works from another working directory. Editable installation with `python -m pip install -e .` is also supported.

For user-provided data:

```bash
python -m umr_v1 run --data YOUR_DATA_FOLDER --out runs/my-research
```

The directory contains four CSV files:

- `calendar.csv`: `date`, unique ascending market sessions including warmup.
- `prices.csv`: `date,symbol,open,high,low,close,pre_close,adj_factor,amount,tradable`.
- `instruments.csv`: `symbol,group,list_date,delist_date`.
- `benchmark.csv`: `date,close`, covering every session.

Dates are `YYYY-MM-DD`. OHLC is unadjusted, the positive adjustment factor represents total-return adjustments, and `amount` uses one consistent currency unit. `tradable` is 0/1. Missing observations are not filled. The default evaluation starts one year after the first supplied session; use `--config` for an explicit start date.

## What is implemented

Five factors: MOM20, REV20, TR-UMR20/60/120. UMR multiplies historical ETF excess returns by trailing mean normalized TR minus current normalized TR, then applies exponential decay with half-life equal to half the return window.

The public comparison uses a common complete-factor candidate universe. Signals are generated after month-end close and executed at the next session open. Negative scores remain rankable. No proprietary regime gate or enhanced allocation is included.

The research ledger supports fractional adjusted-total-return units, one-side linear fees/slippage, frozen untradable holdings and explicit cash. It does not model lots, minimum fees, dividend receivables, forced delisting settlement or market impact. It is an independent V1 implementation, not a point-for-point replacement for the original historical execution engine.

Outputs include `report.md`, `metrics.csv`, `rank_ic.csv`, `comparison.png`, input hashes, signals and per-factor equity/trade/position ledgers. RankIC uses overlapping 20-session labels and is descriptive.

## Private research summary

The subsequent private research version recorded 139.55% cumulative return, 9.56% CAGR, 0.943 Sharpe and -23.12% max drawdown over the same historical period. Only aggregate figures are disclosed. Its universe and construction differ from V1; the public code does not reproduce those private results.

## Further research

Matched-window momentum comparisons; temporal stability; execution costs and capacity; exposure concentration; sensitivity to extreme return dates. These are open research questions, not promises of higher returns.

The methodology draws on Orient Securities' 2023-07-13 UMR2.0 report. This is an ETF adaptation of its basic true-range weighting idea, not a full replication of every component in the report.

The [Research Evaluation License](LICENSE) permits personal non-commercial research, evaluation and local modification. This is source-available software, not permissively licensed open source. Historical and synthetic results do not promise future returns.

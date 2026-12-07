# ETF UMR Research

**ETF momentum–reversal and cross-asset allocation research | Nearly ten years: 10.09% CAGR and 12.71% maximum drawdown after assumed costs.**

An ETF strategy research project combining UMR relative selection, macro risk budgeting and cross-asset allocation across market cycles from October 2016 to September 2026. This page presents the full strategy and historical performance first, followed by return attribution, validation and exploratory extensions. A standalone V1 baseline is provided for independent use.

[中文](README.md) · [Full report — Chinese PDF](docs/reports/UMR_ETF_Research_Report_ZH_v1.pdf) · [Article — Chinese](https://zhuanlan.zhihu.com/p/2113004828804767787) · [Quick start](#quick-start) · [Data contract](docs/DATA_CONTRACT.md)

## Current research strategy

Historical evaluation: **2016-10-31 to 2026-09-30**, after assumed transaction costs.

| Cumulative return | CAGR | Maximum drawdown | Sharpe, RF=0 | Calmar |
|---:|---:|---:|---:|---:|
| 151.04% | **10.09%** | **−12.71%** | **0.921** | **0.794** |

**Full report:** [ETF Momentum–Reversal Strategy Research: Macro Gating, Cross-Asset Allocation and Event-Aware Risk Adjustment](docs/reports/UMR_ETF_Research_Report_ZH_v1.pdf), Weilei Wu, 2026-12-06, public edition, 18 pages. **The PDF is in Chinese; this README provides the English overview.** It covers module comparisons, asset-level contributions, annual results, parameter sensitivity, random-selection tests and limitations.

The report describes subsequent research; the runnable code retains the independent V1 baseline. Enhanced implementation details remain private. See [results and comparison scope](docs/RESULTS.md).


![Current research equity and drawdown](docs/assets/research_performance.png)

*The strategy includes assumed costs. CSI 1000 and CSI 300 are price-index market references; the return gaps do not identify pure alpha.*

## Strategy framework

```mermaid
flowchart LR
    A[Asset eligibility and exposures] --> B[UMR relative selection]
    B --> D[Portfolio construction and risk budget]
    C[Macro credit conditions] --> D
    D --> E[Cross-asset allocation and cash instruments]
    E --> F[Month-end signals and next-session execution]
    F --> G[Cost ledger and performance attribution]
```

| Module | Role in the strategy |
|---|---|
| Candidate assets | Review data eligibility and organize comparable ETF exposures |
| UMR selection | Interpret historical relative returns using price-risk states |
| Macro gate | Adjust the A-share risk budget as macro conditions change |
| Cross-asset allocation | Allocate non-A-share and residual budgets, including defensive cash instruments |
| Execution and attribution | Execute month-end decisions in the next session and record costs and returns |

## Return sources and module contributions

- **Risk-budget protection comes with opportunity costs.** In the cross-asset framework, adding the macro gate increased CAGR from 8.63% to 10.09% and reduced maximum drawdown magnitude from 31.33% to 12.71%, while missing substantial gains in some rising markets.
- **Allocation and timing interact.** With the gate enabled, cross-asset allocation lowered CAGR from 10.33% to 10.09%, but reduced maximum drawdown magnitude from 14.38% to 12.71%. Module increments cannot simply be added together.
![Annual contribution of macro gating](docs/assets/gate_annual_contribution.png)

*Gated minus ungated calendar-year returns; the first and last years are partial years.*

![Cumulative return contributions by asset class](docs/assets/asset_return_contribution.png)

*Accounting contributions are not causal removal effects. Commission is separate; slippage is included in trade P&L.*

## Validation and exploratory extensions

Module comparisons evaluate allocation and risk-budget contributions; parameter perturbations examine local sensitivity; random selection evaluates conditional selection value. These checks support the strategy assessment rather than define the entire project.

- **Profitability alone does not establish selection value.** Across 1,000 random-selection paths sharing the investment framework, median CAGR was 6.73% and the 95th percentile was 9.10%, versus 10.09% for the research strategy. Only four paths matched or exceeded its 0.794 Calmar, giving an empirical upper-tail conditional p-value of approximately 0.005.
- **Event-aware risk interpretation is exploratory.** The event branch recorded 11.50% CAGR, −11.87% maximum drawdown and 0.978 Sharpe. It has not replaced the main strategy, and its improvement is not attributable to any single event category from these results alone.

![Annualized returns of random-selection paths](docs/assets/random_selection_cagr.png)

*Random paths share eligibility, macro constraints, portfolio budgets and execution assumptions. The conditional test evaluates joint directional filtering and ranking; it does not isolate ranking alpha or establish the absence of overfitting.*

![Calmar distribution of random selection](docs/assets/random_selection_calmar.png)

*Main strategy 0.794; random median 0.373 and 95th percentile 0.581.*

![Annual return increment of the event branch](docs/assets/event_annual_increment.png)

*Exploratory branch minus the main strategy; improvements are not uniform across years and the branch has not replaced the main strategy.*

### Evaluation assumptions and limitations

Signals are formed at month-end and executed in the next trading session subject to tradability. Research results assume 5 bp one-way commission, 5 bp one-way slippage and a minimum commission of CNY 5. Sharpe uses daily returns, annualized with 252 sessions and zero risk-free return; Calmar is CAGR divided by absolute maximum drawdown.

The research uses adjusted total-return valuation rather than a fully certified broker cash ledger. Historical classifications and original macro release vintages have not been fully reconstructed; capacity and market impact remain unvalidated. These are historical research results, not verified live-account performance or investment advice.

## Runnable V1 baseline

In the original historical ledger over the same period, TR-UMR120 had similar CAGR to MOM20 with lower volatility and drawdown:

| Historical baseline | CAGR | Sharpe, RF=0 | Maximum drawdown |
|---|---:|---:|---:|
| TR-UMR120 | 7.16% | 0.459 | −35.53% |
| MOM20 | 6.97% | 0.383 | −52.06% |

These are original historical summaries, distinct from the bundled synthetic demonstration. Window lengths and research settings differ; the comparison does not isolate the causal contribution of risk weighting.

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

## Further research

Matched-window momentum comparisons; temporal stability; execution costs and capacity; exposure concentration; sensitivity to extreme return dates. These are open research questions, not promises of higher returns.

The methodology draws on Orient Securities' 2023-07-13 UMR2.0 report. This is an ETF adaptation of its basic true-range weighting idea, not a full replication of every component in the report.

The [Research Evaluation License](LICENSE) permits personal non-commercial research, evaluation and local modification. This is source-available software, not permissively licensed open source. Historical and synthetic results do not promise future returns.

## Discussion and feedback

Thank you for reading this personal research project. Critical feedback on the strategy logic, backtest assumptions and interpretation is welcome through Issues. If you find an omission or error, please describe it and include a reproducible example where possible; I will review it carefully. I also welcome alternative explanations and research experience.

# Validation scope

Version 0.1.2 contains 32 unittest cases: 13 original formula/execution tests and 19 boundary/integration tests.

Local verification on 2026-11-28 used Windows and Python 3.12.13, NumPy 2.4.6, pandas 3.0.3 and matplotlib 3.10.9. All 32 cases passed. The complete bundled demonstration produced exactly the same NAV paths, numeric metrics and trade counts as version 0.1.1 for all five factors. This comparison uses synthetic data and is an accounting regression check, not an investment result.

Run from the checkout:

```sh
python -m unittest discover -s tests -v
python -m umr_v1 demo --out runs/demo
python scripts/release_check.py
```

The checks cover:

- Manual weighted-factor calculation; future-price perturbations leave past factors unchanged; missing observations invalidate complete windows.
- Next-session opening execution, linear fees, insufficient candidates remaining in cash, blocked holdings and missing marks.
- Research-unit rescaling, duplicate candidates, long-only state validation and one-dimensional NAV inputs.
- Two hundred seeded random portfolio states checking conservation of value, trade-cost reconciliation, nonnegative cash and frozen positions.
- Configuration types, coverage warmup, listing/delisting boundaries, blank groups and adjusted-price overflow.
- A source file deliberately replaced during a run: the manifest must retain the hash of the bytes actually parsed. Input files are captured sequentially; callers must provide a stable, internally consistent dataset.

CI runs the suite and demonstration on Windows and Ubuntu with Python 3.12. It also installs the package and runs it from outside the checkout to check bundled resources. A configured CI workflow is not evidence that hosted CI has already run.

These tests validate the simplified research implementation. They do not establish profitability or validate brokerage lots, minimum commissions, market impact or executable capacity; those features are outside this ledger's scope.

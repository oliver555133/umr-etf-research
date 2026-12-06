# Changelog

## Research documentation — 2026-12-06

- Add the 18-page public research report, performance chart and random-selection distribution.
- Update Chinese and English READMEs with current research findings and scope.
- Distinguish the 10.09% CAGR main strategy from the exploratory event branch.
- Keep executable V1 code, dependencies and trading rules unchanged.

## 0.1.2

- Preserve economically meaningful holdings and trades regardless of adjusted-unit scale.
- Reject duplicate rankings, invalid long-only state and malformed configuration early.
- Require a full trailing calendar year for universe coverage; validate instrument lifecycles and finite adjusted prices.
- Fingerprint the captured input bytes actually parsed, including the optional dataset marker.
- Add 19 adversarial regression tests, including 200 randomized accounting cases and a source-mutation integration test.
- Factor formulas, public selection rules and disclosed historical summaries are unchanged.

## 0.1.1

- Bundle synthetic example data and the default configuration inside the installable package.
- Locate bundled resources relative to the package, independent of the working directory.
- Add a resource regression test and an installed-package smoke check to CI.
- Keep factor definitions, trading rules, example prices and historical result summaries unchanged.

## 0.1.0

- Initial standalone V1 research baseline with CSV inputs, synthetic demonstration, historical result summaries and research documentation.

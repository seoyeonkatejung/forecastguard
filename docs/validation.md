# Verification and actual example results

Verification performed December 16–17, 2026 on macOS/Apple Silicon with Python 3.12.14. Actual package
versions are locked in `requirements.lock`; numerical runs additionally store their environment.

## Executed evidence

- **25 standard tests passed**, with two real-file integration tests intentionally skipped unless enabled.
  Tests cover optional cleaning/target separation, known SQL aggregates, invalid/ambiguous schemas,
  dataset-specific coverage, exact inventory search/ties/invalid costs, known CRPS, future-data/error
  perturbations, deterministic failed-fold selection, EWMA, common scoring dates, Monte Carlo seed
  replay, block-index calculations, and workspace integrity/recovery.
- **Both opt-in real-data integration tests passed.** They cover the requested cleaned CSV, three
  initial-training-ranked products, freezing selection before test, all support cutoffs, cache hits,
  saved-data reopening, relocation, seven UI views, cost changes without forecast refits, and invalid-cost
  rejection while retaining the last valid saved costs.
- **Separate clean directory and clean Python environment:** installed exact requirements and the
  editable package using README commands; the 25 standard tests passed there too. This was a clean
  source copy of the uncommitted implementation, not a claim that the final remote commit was cloned.
- **Actual Chrome view:** overview and inventory screens rendered with real computed data, charts,
  cutoff/interval/quantity information and negative historical cost differences. A browser file-chooser
  automation attempt stalled, so a completed browser upload rehearsal is **not** claimed. Backend
  uploads and form state are covered separately. Manually rehearse upload before recording that route.
- The CLI prepared the supplied CSV, analyzed all three examples, and saved the 100-repetition
  Monte Carlo experiment for product 85123A. Result bundles use checksums, environment/protocol/source
  identities and atomic complete-result pointers. No public deployment or narrated video was produced.

Commands:

```sh
python -m pytest -q
# macOS/Linux; Windows PowerShell: $env:FORECASTGUARD_REAL_DATA='1'; python -m pytest -q tests/test_integration.py
FORECASTGUARD_REAL_DATA=1 python -m pytest -q tests/test_integration.py
python -m forecastguard.cli prepare --source data/cleaned_data/online_retail_ii_clean.csv --workspace workspaces/default
python -m forecastguard.cli analyze --demo --workspace workspaces/default
python -m forecastguard.cli monte-carlo --product 85123A --workspace workspaces/default
```

## Dataset and frozen example protocol

Source: `data/cleaned_data/online_retail_ii_clean.csv`, 485,125 rows, all UK orders, 2010-12-01 through
2011-12-09. There are 52 complete Monday–Sunday weeks. The compact profile uses four 13-week blocks,
13 prior history weeks/7 active, at least 10 eligible validation weeks and 13 completed errors minimum.
The split is coverage-derived and frozen before scores; see [methods](methods.md). The shorter
history does **not** meet the original two-year/26-error evidence target. No first/last partial week
is scored, and the 2011-12-05 demonstration remains unscored.

## Results, without outcome-driven replacement

| Product | Validation-selected model | Selected test MAE | Seasonal-naive test MAE | Common test weeks |
|---|---|---:|---:|---:|
| 85123A | SN7 | 441.85 | 441.85 | 13 |
| 85099B | ES_A_N | 486.85 | 659.08 | 13 |
| 22693 | ES_A_N | 121.79 | 93.69 | 13 |

Units are positive product units per week. All three were ranked by initial active weeks, then
initial volume, then code. L-BFGS passed the SARIMA pilot and was retained for all three; SARIMA's
separate prespecified held-out comparison remains visible even when it loses selection. Fits
finished in approximately 4–6 seconds per product on the test machine, excluding preparation; later
cache-hit visits do not refit. These timings are observed, not a guarantee on another computer.

The unfavorable 22693 result is retained. For the default 85123A example, the historical inventory
simulation at illustrative 1/3 penalties also had a negative benchmark-minus-optimized difference
(about −168.92 GBP/week). Expected superiority under the assumed distribution is mechanical and does
not establish real savings. Interval coverage/width and CRPS remain in the app/bundles; no claim of
nominal calibration or reliable extreme tails is made from this short test set.

## Remaining external/manual tasks

Commit/push the current source and prepared public demo data; verify public repository visibility,
licenses and history hygiene; manually rehearse the desired upload/cleaning recording route; record
and check narration/captions; host the video, verify audience access and submit the two Canvas URLs.
Windows and hosted multi-user persistence are not independently verified. The CI workflow is
provided but has not been run on GitHub in this local build. The optional bootstrap is properly
unavailable for 13 test weeks; a known constant 26-week fixture checks its supported arithmetic.

## December 17 short-history update

Short-mode coverage and UI tests verify 13-week forecasts with no fabricated accuracy, 14/15-week
rolling-check counts, the eight-check cap, the 51/52-week boundary, late-product withholding,
past-only forecasts, saved/reopened results and downloads. All seven short-mode views are exercised,
including explicitly unavailable uncertainty, inventory and monitoring. The short baseline is
prespecified; the earlier three-product full-mode results above remain separate.

The updated standard suite passed **41 tests** (two opt-in real-data tests are separate).

## Workspace-first intake and built-in-only Saturday note

The updated standard suite passed **57 tests** (two opt-in real-file integration tests remain
separate). Checks cover first-session workspace confirmation, hidden upload controls until a
folder is chosen, draft/blank path handling, both demo shortcuts, saved/reopened source provenance,
and exclusion of uploaded or unknown-source datasets from the built-in Saturday note. Uploaded
files sharing the demo filename do not inherit its note. The numerical forecasting code is unchanged.

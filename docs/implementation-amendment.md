# Implementation amendment — December 16, 2026

The owner's app-build request supersedes these earlier delivery defaults in SPEC.md and its
supporting documents. It does not change the constitution's correctness or leakage requirements.

1. **Input:** use `data/cleaned_data/online_retail_ii_clean.csv` as the built-in app dataset. The older
   two-sheet workbook/notebook remains a separate historical example, not the app's current results.
2. **Uploads:** CSV/Excel intake and optional source cleaning are now in scope. Ask Yes/No before
   the uploader; Yes enables negative/cancellation/zero-price cleaning, No skips those optional source
   transformations. Mandatory positive-unit target validation remains separate and counted.
3. **Candidate set:** retain the seven original models and add fixed-order SARIMA, for eight total.
   Validation determines the recommended forecasting model; the baseline may win. SARIMA gets a
   separate prespecified test comparison if another candidate wins.
4. **SARIMA optimization:** L-BFGS is preferred. Before calibration, compare a bounded pilot of
   L-BFGS, Powell and Nelder-Mead on initial history only. Accept converged finite fits, compare
   likelihood with a frozen tolerance/preference rule, and freeze the solver before rolling fits.
   Later nonconvergence remains a failed fit. No universal best-optimizer claim, cross-retailer
   pretrained transfer, or final-test solver tuning is allowed.
5. **Shorter coverage:** the provided CSV has 52 complete weeks. Use a disclosed compact four-by-13-week
   protocol, 13 history weeks/7 active, at least 10 eligible selection weeks, and 13 completed errors
   minimum. This is exploratory and does not pass the original 104-week/26-error evidence target.
   For 104+ weeks retain standard 26-week later blocks and gates. The December 17 short-history
   update now provides point-only SN7 at 13–51 weeks; <13 weeks is history only.
   Split boundaries derive from coverage before any accuracy scores, never favorable outcome search.
6. **Locale:** UK scope/GBP are built-in defaults. Uploads may choose all countries, declare local
   business-day assumptions and a currency, and disable the UK service-code map. Fitting, error
   calibration, eligibility and evaluation belong to each dataset/product separately.
7. **Delivery:** local Streamlit, persistent DuckDB workspaces, seeded Monte Carlo, full audit and
   downloadable analysis bundles, tested run instructions, MIT license, honest AI-usage notes,
   and a recording-ready guide. The optional block bootstrap is implemented but withheld when
   its 20+ full paired-week gate is unmet. No public deployment or completed narrated video is claimed.

The exact models/solvers, equations and limits are in [methods](methods.md); validation evidence is in
[validation](validation.md). Earlier dated schedules are historical. The implementation's source
and effective protocol, not older notebook output, identify the result being demonstrated.

December 17: [short-history mode](short-history.md) adds point forecasts from 13 complete weeks without claiming full-mode validation or uncertainty.

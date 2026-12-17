# Statistical protocol and interpretation

## Target and chronology

The target is positive product units for one Monday–Sunday, with a decision before Monday and no
within-week replenishment. Use local business dates and observations strictly earlier than the origin.
Absent days are zero only after first qualifying sale and under complete-recording/offered-and-available
assumptions; neither stock availability nor true lost demand is observed. First/last partial weeks
are excluded. The final demonstration forecast remains unscored, even if its partial future is in the file.

The requested cleaned CSV has 52 complete weeks. The predetermined compact profile is:

| Block | Dates | Weeks |
|---|---|---|
| Initial fit | 2010-12-06–2011-03-06 | 13 |
| Out-of-sample calibration | 2011-03-07–2011-06-05 | 13 |
| Structure selection | 2011-06-06–2011-09-04 | 13 |
| Held-out final test | 2011-09-05–2011-12-04 | 13 |

This profile requires 13 prior history weeks, 7 active weeks in the last 13, no eight trailing zero
weeks, at least 10 eligible selection weeks, and at least 13 completed method-specific errors for
uncertainty/inventory. Its small sample gives coarse tails and does **not** meet the original two-year
acceptance target. These choices are frozen from coverage before scoring, not tuned to reported errors.
For 104+ weeks, the last three blocks are 26 weeks each and all preceding complete weeks initialize
fits; gates revert to 26 history weeks, 13 active, 20 selection weeks and 26 errors. At 13–51
weeks, use the separate point-only short-history protocol; fewer than 13 weeks is history only. Upload dates differ, but the coverage-only split rule and required disclosures remain.

## Models, numerical optimizers and selection

Eight candidates: SN7 repeats the last seven days; six additive exponential-smoothing structures
cross no/additive/damped-additive trend with no/additive period-seven seasonality; SARIMA is a bounded
`(1,0,1) × (1,0,0,7)` model with intercept. There is no outcome-driven SARIMA order search.

Exponential smoothing uses estimated initialization, no Box–Cox, L-BFGS-B, `use_brute=False`, and
1,000 iterations maximum. SARIMA is scaled by max(initial/current past-data SD,1) for numerical
stability, then forecasts are rescaled. Its optimizer pilot uses only initial-fit history and tries
L-BFGS, Powell and Nelder-Mead, each at most 200 iterations. Only converged finite-likelihood/forecast
fits qualify. Compare negative log likelihood on the same scaled observations, choosing the fixed
preference order within `1e-4 × max(1, |best objective|)` of the best. Runtime is reported, never used
as a nondeterministic tie-breaker. The solver is frozen before calibration. A later failure remains a
failure rather than silently changing solvers. This is a bounded suitability diagnostic, not proof of
an optimal solver or reliable forecasts for arbitrary data.

Fresh expanding-history models predict seven daily values, projected to zero before aggregation.
Select minimum selection-block weekly MAE, requiring complete successful fits on all eligible
selection origins; absolute ties within 1e-8 follow the fixed candidate order with SARIMA last.
Save selection/protocol/optimizer records before test. Test refits numerical parameters with past
observations, including completed earlier test weeks, but never reselects structure. SARIMA is also
a separate prespecified test comparator even if another model wins; its failures cannot narrow the
main winner-versus-seasonal-naive comparison dates.

## Uncertainty and evaluation

Errors are actual minus weekly forecast from complete previous out-of-sample weeks. Keep the latest
52 valid same-model errors, uncentered. Support is `max(0, floor(point + error + 0.5))`, equally weighted
with multiplicities. Require the profile's minimum error count. Use inverse empirical-CDF quantiles
for central 80% and 95% weekly intervals. Do not invent daily intervals or infer a distribution from
interval endpoints. This error-transfer approximation is not a SARIMA/ETS state-space distribution.

Equal-weight common-week MAE and RMSE score point forecasts. Coverage, width and CRPS use explicitly
common supported weeks. CRPS is `mean(|X-y|) - mean(|X-X'|)/2` across all support pairs. Undefined
scores include reasons; no MAPE on zeros. Reference: [Gneiting and Raftery](https://doi.org/10.1198/016214506000001437).

## Inventory, simulation and monitoring

With finite strictly positive hypothetical costs `co,cu`, minimize `co E[(q-X)+] + cu E[(X-q)+]`.
The exact smallest integer minimizer is the empirical quantile at `cu/(co+cu)`. Stable ratio arithmetic
handles very different cost scales; expectations use the complete support. The benchmark is the
half-up rounded previous-eight-complete-week mean. Historical paired replay evaluates both quantities
on the same later sales proxy, preserving negative differences. Forecast accuracy need not imply
lower policy cost. These are simulated penalties, not verified savings or measured unmet demand.

EWMA uses λ=.2, centers by pre-test mean error, and freezes the inverse-CDF 95th percentile of absolute
pre-test EWMA states as a review threshold. Test starts from the last reference state, with outcomes
available only after each week completes. No guaranteed false-alarm rate or automatic reselection.

Monte Carlo uses PCG64, root seed615, 100 spawned child streams, nested 100/1,000/10,000 prefixes and
paired policies. It reports means, sample-SD/sqrt(B) SEs, errors versus exact expectations, across-run
bias/RMSE/SD, and sample-objective optima over `{0} ∪ distinct(original support)`. Ties use a scale-aware
1e-10 tolerance. Exact-model regret scores those sampled optima; the primary quantity stays exact.

Optional paired moving-block bootstrap requires the entire predefined test window, 20+ consecutive
paired weeks and four full blocks per supported length. Use non-circular overlapping blocks of length
4 (primary),2/6 sensitivity,2,000 replicates, seed615 in a separate stream namespace. Concatenate and
truncate each draw to n. Bootstrap SE is SD of replicate means, not SD/sqrt(2,000); percentile intervals
are exploratory and conditional on approximate stability/short memory, without refitting uncertainty.

## Prespecified short-history mode (13–51 complete weeks)

Use SN7 only, with no structure/optimizer selection. The product needs 13 complete prior weeks,
7 active weeks in those 13 and no eight trailing zero weeks. Fit the next-week point from past
observations. At exactly 13 weeks there are no eligible completed accuracy checks. For 14–51 weeks,
evaluate at most the latest eight complete weeks after 13 earlier weeks are available. Preserve
ineligible/failed records; MAE/RMSE summarize successful descriptive checks with dates/counts.
This is not a held-out selection/test design. No prediction support or interval is constructed;
inventory, uncertainty scoring, Monte Carlo, bootstrap and EWMA limits remain explicitly unavailable.
See [short-history details](short-history.md). The existing 52+ week full pipeline is unchanged.

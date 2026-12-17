# Research and Design Decisions

**Date**: 2026-10-26. Research supports a design, not a tested implementation. The original workbook
has not been downloaded, profiled, or used to choose products. Two focused research reviews covered
statistical design and official stack documentation; their findings are consolidated below.

## Intended audience and generalization boundary

ForecastGuard is intended for anyone working with a compatible retail sales dataset, including
retailers outside the UK. It is especially suited to UK retail use cases because its development
and demonstration models are trained and evaluated using UK orders from UCI Online Retail II,
and its current defaults use UK civil dates and pounds sterling. This is a statement of design
focus and evidence base, not a measured claim of greater accuracy for every UK dataset.

Online Retail II (the local workbook `online_retail_II 2.xlsx`) is the development, training,
calibration, validation, and held-out testing dataset; it is not the only retail dataset the product
is intended to address. The forecasting approach fits and selects models separately for each
product using that dataset's own historical sales. It does not deploy one pretrained UK model
unchanged to other retailers, or reuse UK residuals, eligibility decisions, or fitted parameters
as evidence for another dataset.

The current checkpoint remains a built-in UK-data demonstration. General dataset uploads remain
a future capability requiring schema mapping, data-quality and history checks, a declared market,
local-date/timezone and currency configuration, and a dataset-specific chronological evaluation
protocol frozen before its test outcomes are inspected. Broader intended use does not mean that
arbitrary retail files or non-UK performance have already been validated.

## Dataset and intake

**Decision**: Use Online Retail II UK positive-unit sales for development and demonstration;
preserve cancellation/exclusion counts. The UK-only filter describes this example, not the entire
intended retail audience.
**Rationale**: Transaction data exercises validation and aggregation, while roughly two years allow
chronological calibration, selection, and testing. UCI documents missing values, wholesale customers,
and no inventory availability fields. Workbook schemas and sheet overlap require intake inspection.
**Alternatives considered**: M5 provides longer daily histories, but the user chose Online Retail II;
Online Retail I offers less history. CSV upload is deferred.
**Source**: [UCI dataset and license](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii).

## Model search and time ordering

**Decision**: Seven candidates; daily fits, weekly totals; separate calibration/selection/test.
**Rationale**: Bounded structure search includes trend and seasonality as requested. Fresh fits,
convergence recording, and common validation origins prevent easier failed-fold scoring. Parameters
can update prequentially without reselecting the structure on test performance.
**Alternatives considered**: A fixed smoothing model was explicitly rejected by the user. AIC-only
selection, random splits, annual seasonal search, and larger model families are excluded.
**Sources**: [Statsmodels constructor](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.html),
[fit](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.fit.html),
[pitfalls](https://www.statsmodels.org/stable/pitfalls.html),
[rolling-origin evaluation](https://otexts.com/fpp3/tscv.html).

## Predictive distribution and scoring

**Decision**: Use model-specific completed seven-day errors to construct an equally weighted,
nonnegative integer empirical distribution. Use its entire finite support for expectations and CRPS.
**Rationale**: Inventory costs require more information than interval endpoints. Weekly errors avoid
an unsupported independence assumption across days; their transferability remains an explicit model
assumption. Clipping/rounding must be validated after transformation. Exact finite-support arithmetic
needs no pseudo-random draws for primary results; the added Monte Carlo experiment supplies a
separate numerical comparison. Limited tail support must remain visible.
**Alternatives considered**: Parametric count models, recursive ETS innovation bootstrap, daily error
resampling, and treating prediction intervals as distributions. These add assumptions or effort;
the chosen aggregate-error approximation is not claimed equivalent to an ETS state-space model.
**Sources**: [Forecast uncertainty background](https://otexts.com/fpp3/prediction-intervals.html),
[proper scoring rules and CRPS](https://doi.org/10.1198/016214506000001437).
**Design-specific choices**: 26-error minimum, 52-error window, half-up rounding, and eligibility
cutoffs are project defaults, not guarantees supplied by those sources.

## Newsvendor and policy evaluation

**Decision**: Smallest empirical critical-ratio quantile; exact expectations; held-out historical
sales replay as the main simulation, compared with the previous eight-week mean policy.
**Rationale**: The discrete cost increment proves the quantile rule and supplies a direct numerical
oracle. Replay checks predictive errors against later outcomes rather than only the optimizer's own
objective. Observed sales still require an availability assumption to proxy demand.
**Alternatives considered**: A generic optimizer, arbitrary stock cap, shared budgets, and repeated
replenishment are unnecessary or explicitly deferred. Monte Carlo comparison using only fitted
forecast draws would not establish generalization.
**Source**: [Single-period inventory and demand-versus-sales discussion](https://rossetti.github.io/RossettiInventoryBook/07-Chapter7.html).

## Monitoring

**Decision**: Signed-error EWMA, lambda 0.2, frozen pre-test reference, empirical review threshold.
**Rationale**: One transparent monitor fits the time budget. Reference centering measures bias shifts;
reference bias itself stays visible. The review band is exploratory, without a false-alarm guarantee.
**Alternatives considered**: CUSUM, normal-theory limits without checking assumptions, and automatic
retraining. Dependence and small samples preclude casually importing idealized guarantees.
**Sources**: [NIST EWMA](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc314.htm),
[NIST on autocorrelated monitoring](https://www.nist.gov/publications/statistical-process-monitoring-autocorrelated-data).

## Minimal application stack

**Decision**: Pandas/openpyxl intake, DuckDB SQL aggregation, typed Python numerical modules,
Streamlit forms and serializable result caching, Plotly charts, pytest correctness fixtures.
**Rationale**: One local process avoids infrastructure. Data/protocol/product cache keys and a separate
cost form prevent model refits on cost changes. Daily point forecasts and weekly intervals remain
distinct in charts.
**Alternatives considered**: Separate web API, database server, optional Excel extension, additional
forecasting framework, and immediate public deployment. None is needed for the checkpoint.
**Sources**: [Pandas Excel intake](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html),
[DuckDB querying pandas](https://duckdb.org/docs/stable/guides/python/sql_on_pandas),
[Streamlit caching](https://docs.streamlit.io/develop/concepts/architecture/caching),
[forms](https://docs.streamlit.io/develop/concepts/architecture/forms),
[Plotly interval-band building blocks](https://plotly.com/python/filled-area-plots/).

## Local persistence and documentation (added 2026-11-23)

**Decision**: Named local workspace with a file-backed DuckDB database, managed source snapshot,
JSON working-state manifest, and reusable completed analysis bundles. Document clone/setup, local
database creation, save/reopen, backup/restore, and recovery. MkDocs is optional presentation.
**Rationale**: A user must be able to return after a browser or process restart without repeated
source loading. Working choices and version-compatible analysis results need durable storage;
transient UI state/cache alone is insufficient. A local workspace adds no account or database server.
**Alternatives considered**: Browser session only, requiring source selection each visit, immediate
cloud accounts/sync, and mandatory docs-site tooling. They either fail durable resume or expand scope.
**Sources**: [DuckDB file-backed storage](https://duckdb.org/docs/2.0/clients/python/overview#persistent-storage),
[Streamlit session-state lifetime](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state).
**Scope**: Built-in data first remains; future CSV import must reuse this lifecycle. The original
checkpoint schedule is not reset by this November 23 design addition. Local workflow estimates and
clean-environment validation remain to be checked during implementation.

## Monte Carlo statistical computing experiment (added 2026-11-23)

**Decision**: Sample the saved empirical seven-day distribution, using a recorded generator and
independent repetition streams; compare sizes 100/1,000/10,000 over 100 repetitions. Estimate both
fixed inventory policies with paired draws, report Monte Carlo errors against exact expectations,
and compare sampled-objective quantities using exact-model regret. Keep exact optimization primary.
**Rationale**: Existing exact finite-support results provide a numerical reference for expectation
estimation and simulation-based optimization. The experiment adds no forecasting family or new
claim about business savings. More draws address computational error, not an inadequate demand model.
**Alternatives considered**: Replacing exact expectations with noisy estimates, simulating all
products/weeks by default, choosing a favorable seed, or treating simulated within-model superiority
as evidence of generalization. Those choices add expense or misleading interpretation.
**Sources**: [NumPy Generator](https://numpy.org/doc/stable/reference/random/generator.html),
[sampling with replacement and weights](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html).
**Scope**: R=100, paired draws, nested sizes within each repetition, support-candidate enumeration,
and the 2–4 hour implementation estimate are explicit design defaults. Actual runtime and numerical
results require implementation. Historical held-out policy replay remains the principal comparison.

## Optional paired block bootstrap (added 2026-12-16)

**Decision**: Optionally resample overlapping consecutive blocks of completed held-out weekly paired
inventory cost differences for one product. Default length 4, sensitivity 2/6, R=2,000, seed 615;
report observed mean, bootstrap SE and approximate 95% percentile interval without refitting models.
**Rationale**: Monte Carlo estimates numerical expectations under a fitted demand distribution;
this extension instead explores sampling variability of the recorded mean policy difference while
retaining some temporal dependence. Pairing avoids treating the policies' common weeks independently.
**Alternatives considered**: Independent-week resampling without dependence justification, separate
resampling of the policies, full nested model-refit bootstrap, and presenting a probability of verified
savings. These break pairing, add excessive scope, or overstate the available evidence.
**Assumptions and limits**: Approximately stable short-memory differences; block-length sensitivity;
short/gapped-history gates; no full model-selection uncertainty or recovery of latent demand. With
about 26 test weeks, results are exploratory. Numeric gates/settings are project defaults, not
statistical guarantees. Omitting this optional extension does not block core acceptance.
**Source**: [CMU, Simulation for Inference: The Bootstrap](https://www.stat.cmu.edu/~cshalizi/dst/18/lectures/18/lecture-18.html).
**Scope**: One saved product report at a time, existing NumPy stack, separately estimated 2–3 hours
subject to implementation checks; independent stream/cache namespace and saved workspace references.

## Resolved uncertainties and remaining evidence

All decisions needed to plan are resolved. Exact source headers, duplicate counts, product eligibility,
package compatibility, fit convergence, runtime, and predictive performance require implementation
and intake evidence. They are not unresolved scope questions and are not represented as measured
facts. Freeze any audit-driven protocol correction before viewing final-test model performance.

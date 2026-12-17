# ForecastGuard — Coding Agent Specification

**Project**: BIOSTAT 615 graduate statistical computing final project, Track A interactive web app.
**Prepared**: 2026-10-26. **Updated**: 2026-12-16. **Checkpoint**: November 23, 2026. **Status**: Specification and technical
plan prepared after the user interview; implementation has not started.

## Intended audience and dataset role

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

## Instructions to the Coding Agent

This is the consolidated, self-contained implementation handoff requested by the project owner.
The product requirements and technical plan below include the agreed design and explicitly labeled
planning defaults. The current task authorizes documentation only; begin app implementation when
requested. Read the [project constitution](.specify/memory/constitution.md) before implementation.

Preserve these interview decisions: Online Retail II with UK-only orders for the built-in
development/demonstration, a broader compatible-retail-dataset audience, any product selectable with explicit
eligibility gates, built-in data first, Monday decisions for seven days without replenishment,
per-product seven-candidate model search including trend and weekly seasonality, empirical weekly
forecast-error uncertainty, positive user-entered £/unit costs, eight-week mean stocking benchmark,
held-out historical policy simulation, EWMA, and a local checkpoint within 5–6 hours per week.
Do not reduce the model search to one fixed smoothing model or restrict selection to demo products.

Deliver a correct, reproducible methodological demonstration even if the baseline wins or calibration
is poor. Never substitute prediction intervals for a full demand distribution, leak future outcomes,
or present simulated cost differences as verified business savings. Keep code readable and avoid
extra infrastructure. No CSV upload, CUSUM, Tableau, public deployment, joint constraints, or
multi-period replenishment at checkpoint.

The chronological dates, eligibility cutoffs, error-window settings, monitoring threshold procedure,
and illustrative cost defaults are explicit technical defaults. Verify the original workbook and
freeze the protocol before inspecting final-test performance. Do not change them to improve test
results. Profiling, dependency compatibility, runtime, and scientific performance are not yet verified.

This document consolidates [spec.md](specs/001-forecast-inventory/spec.md) and
[plan.md](specs/001-forecast-inventory/plan.md). Keep all three consistent if the owner changes the
requirements. Supporting design references are [research](specs/001-forecast-inventory/research.md),
[data model](specs/001-forecast-inventory/data-model.md),
[interface contracts](specs/001-forecast-inventory/contracts/app-workflow.md), and
[future validation guide](specs/001-forecast-inventory/quickstart.md).

Additional requirement (November 23): users must save and reopen a durable local workspace,
including prepared data, working choices and compatible completed results. Provide a verified
clone/install/local-database/run/save/resume guide; MkDocs is optional. CSV imports remain deferred.
See the added workspace story and technical design below. The original checkpoint schedule is
historical; this addition does not imply that its deliverables have been implemented.

Monte Carlo addition (November 23): include a bounded seeded experiment for one supported
product/week, comparing 100/1,000/10,000 draws over 100 repetitions, exact reference expectations,
paired-policy cost differences, numerical standard errors, and sample-average optimization with
exact-model regret. Preserve the exact primary recommendation and held-out historical evaluation.
Persist experiment configuration/results with the workspace; implementation has not started.

Optional addition (December 16): paired moving-block bootstrap of completed held-out weekly
inventory cost differences, with 2,000 replicates, primary four-week blocks, two-/six-week sensitivity,
bootstrap standard error and approximate 95% percentile interval. Keep it optional, require complete
paired histories, disclose short-sample/stability limits, and persist separate settings/results.
No model refitting or change to core acceptance is introduced. See the dedicated design below.

## Product Specification

**Feature Branch**: None created; feature directory is independent of a branch.

**Created**: 2026-10-26

**Last Updated**: 2026-12-16 — retail-wide audience and UK suitability clarification; optional paired block-bootstrap policy analysis retained.

**Status**: Interview complete; specified and technically planned; implementation not started.

**Input**: BIOSTAT 615 Track A interactive graduate project for retail inventory managers
and analysts, with a UK online-retail development and demonstration dataset.
Forecast product sales, assess reliability, and simulate independent seven-day inventory
choices. Original checkpoint: November 23, 2026, with approximately 20–24 planned development hours.
The November 23 persistence/setup addition does not reschedule that checkpoint or certify delivery.

### Intended audience and dataset role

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

### User Scenarios & Testing *(mandatory)*

#### User Story 1 - Inspect Sales and Compare Forecasts (Priority: P1)

In the current built-in demonstration, a manager selects any product from the Online Retail II
catalog, sees its UK sales history
and eligibility, and compares forecasting methods for the next complete Monday–Sunday period.

**Why this priority**: A valid forecast and understandable evaluation are prerequisites for a
credible inventory decision.

**Independent Test**: Using a documented eligible example, complete selection and view weekly
forecasts and the comparison report without entering inventory costs.

**Acceptance Scenarios**:

1. **Given** an eligible product, **When** the manager requests a forecast, **Then** the app shows
   the seven-day decision dates, a weekly point forecast, uncertainty if supported, and the selected
   method with its validation performance relative to seasonal naive.
2. **Given** an unsupported product, **When** it is selected, **Then** its history and specific
   eligibility reasons remain visible, and unsupported predictions or recommendations are withheld.
3. **Given** seven search candidates, **When** comparison completes, **Then** the report lists all
   candidates, valid scores or failure reasons, scored weeks, and the validation-based selection;
   final test results never determine the winner.

#### User Story 2 - Choose a Cost-Aware Stocking Quantity (Priority: P2)

A manager enters leftover and unmet-demand costs and compares a recommended weekly stocking
quantity with a historical-average policy. This journey can be checked against a known demand
distribution independently of the forecasting interface.

**Why this priority**: It connects forecast uncertainty to the project's inventory decision.

**Independent Test**: Supply a known discrete demand distribution and two positive costs; verify
quantity, expected cost, expected leftovers, and expected unmet demand against hand calculations.

**Acceptance Scenarios**:

1. **Given** a supported predictive distribution and valid costs, **When** optimization runs,
   **Then** it returns a nonnegative integer quantity minimizing expected linear overage and
   underage cost, plus the three requested expectations in their correct units.
2. **Given** held-out weeks, **When** policies are compared, **Then** both quantities were chosen
   from earlier information, face the same weekly sales proxy, and show paired simulated costs,
   leftovers, and unmet units, including negative cost improvements when applicable.
3. **Given** zero, negative, missing, or nonfinite costs, **When** submitted, **Then** the app
   identifies the invalid input and withholds optimization.
4. **Given** insufficient forecast-error history, **When** inventory results are requested,
   **Then** the app explains the limitation and does not substitute a prediction interval for a
   demand distribution.

#### User Story 3 - Review Forecast Reliability (Priority: P3)

A manager reviews forecast errors and monitoring alerts to identify sustained directional changes.
This journey can be exercised independently with a fixed chronological error sequence.

**Why this priority**: Forecasts need ongoing review; monitoring is narrower than automatic proof
that a forecast has become unreliable.

**Independent Test**: Replay completed weekly errors through a frozen monitoring configuration;
verify updates and alerts without running model search or inventory optimization.

**Acceptance Scenarios**:

1. **Given** an unfinished week, **When** viewing monitoring, **Then** its outcome does not update
   the error monitor or enter uncertainty calibration.
2. **Given** completed weekly errors, **When** replayed, **Then** the app shows an EWMA of signed
   errors, its historically calibrated review limits, and dated alerts.
3. **Given** a monitoring alert or weak interval coverage, **When** displayed, **Then** the app
   explains what was detected and does not claim a cause, guarantee future failure, or automatically
   change the selected model.

#### User Story 4 - Save and Resume a Local Workspace (Priority: P2)

A manager prepares the dataset once, saves their working context, and returns later without
reloading the source data or repeating completed compatible analyses. A new user can follow the
repository documentation to run the app and its local data store on their own computer.

**Why this priority**: Repeated data loading and lost settings make the application difficult to use
across work sessions; a documented setup makes the project usable beyond its author's laptop.

**Independent Test**: Prepare a workspace, select a product/week and costs, complete an analysis,
save, close the browser and stop the app, then restart and reopen the workspace with the original
input file moved elsewhere. Verify the restored settings and completed outputs.

**Acceptance Scenarios**:

1. **Given** a saved workspace, **When** the app restarts and it is reopened, **Then** prepared data,
   product, decision week, valid cost inputs, active view, and compatible completed results return
   without reselecting the source file or rerunning completed model search.
2. **Given** changed data or analysis settings, **When** a workspace is opened, **Then** incompatible
   saved results are identified as stale and recomputed before being presented as current.
3. **Given** a missing or damaged workspace component, **When** reopening, **Then** the app explains
   what can be recovered and preserves the last complete save rather than silently starting over.
4. **Given** a fresh repository clone, **When** a user follows the local setup guide, **Then** they
   can create their own local data store, run the app, save work, and resume after a process restart.

#### User Story 5 - Examine Monte Carlo Estimation and Optimization (Priority: P3)

A student or project reviewer selects a supported product/week and compares randomly simulated
inventory outcomes with exact calculations, demonstrating numerical accuracy, computational
variability, and simulation-based optimization.

**Why this priority**: This adds an explicit statistical computing experiment with a known reference
answer, using the demand distribution already needed for inventory decisions.

**Independent Test**: Use a known finite demand distribution and fixed costs; repeat seeded random
sampling at several sample sizes and check cost estimates, standard errors, and sampled-objective
optimization against hand calculations and exact expected costs.

**Acceptance Scenarios**:

1. **Given** a supported saved distribution and fixed quantities, **When** the experiment runs,
   **Then** it estimates cost, leftovers, and unmet demand for both inventory policies at sample
   sizes 100, 1,000, and 10,000, using the same demand draws for the two policies within each run.
2. **Given** independent repeated runs, **When** summarized, **Then** the report shows estimates,
   Monte Carlo standard errors, signed/absolute error against exact expectations, and variability
   across runs. It does not promise that every individual estimate improves as sample size grows.
3. **Given** a simulated average-cost objective, **When** minimized over feasible candidate integer
   quantities, **Then** its selected quantity is compared with the exact quantile solution using
   exact-model cost regret, without replacing the app's primary recommendation.
4. **Given** identical saved inputs, random-generator configuration, and locked environment,
   **When** the experiment is rerun or reopened, **Then** its random samples/results reproduce;
   changing the experiment seed does not change the fitted forecast or exact recommendation.

#### User Story 6 - Assess Policy Differences with an Optional Block Bootstrap (Priority: P3, Optional)

A student or reviewer examines how variable the average simulated inventory cost advantage is
across the recorded held-out evaluation weeks, without refitting forecasting models or changing
the recommended stocking policy.

**Why this priority**: This optional inference extension complements the Monte Carlo numerical
experiment. It uses actual held-out policy differences rather than new draws from the forecast
distribution, and remains outside the required core/checkpoint workflow.

**Independent Test**: Supply a dated, consecutive series of paired held-out costs and fixed block
indices; verify resampled mean differences, bootstrap standard error, interval endpoints, and
preservation of each week's pairing. No model fitting or demand sampling is required.

**Acceptance Scenarios**:

1. **Given** a complete supported evaluation window with fixed costs, **When** this optional analysis
   is requested, **Then** the report shows the observed mean benchmark-minus-optimized cost in
   pounds per week, an approximate 95% bootstrap interval, bootstrap standard error, and settings.
2. **Given** blocks of consecutive paired weekly outcomes, **When** resampled, **Then** both policies
   retain the same week within every pair, temporal order is retained within each block, and all
   replicates have the original evaluation length.
3. **Given** a short or gapped evaluation window, invalid settings, or incompatible saved outcomes,
   **When** requested, **Then** the analysis explains its unavailability instead of dropping weeks,
   bridging gaps, or selecting a favorable evaluation period.
4. **Given** a completed result, **When** reopened, **Then** its configuration and interval reproduce
   in the locked environment. Reports identify dependence/stability assumptions, block-length
   sensitivity, and the absence of model-refitting or model-selection uncertainty.

#### Edge Cases

- Missing required fields; unparseable dates; noninteger quantities; cancellation invoices;
  returns; non-merchandise product codes; missing customer IDs or descriptions; duplicate-looking
  transaction lines; incomplete edge weeks; and inconsistent records across source sheets.
- New products, all-zero histories, prolonged inactivity, sparse sales, insufficient calibration
  errors, constant errors, failed fits, and nonfinite or negative model outputs.
- Cost ratios implying extreme quantiles, tied optimal quantities, zero-demand distributions,
  empirical tail limits, and forecasts whose uncertainty samples require truncation at zero.
- No scored weeks or incomplete candidate coverage: report unavailability and reasons, never a
  fabricated zero score or a silently reduced evaluation set.

- Browser refresh, stopped app process, interrupted save, missing source file after preparation,
  moved workspace, incompatible saved-result versions, and two workspaces with different inputs.

- Monte Carlo repetitions with rare support values not sampled, zero estimated standard error,
  tied sample-optimal quantities, invalid sample settings, and reproducibility after workspace reload.

- Optional bootstrap: too few complete weeks, gaps or duplicate dates, unpaired outcomes, changed
  costs/window, all-constant differences, insufficient blocks, and unsupported saved-result versions.

### Requirements *(mandatory)*

#### Functional Requirements

- **FR-001**: The product's intended audience MUST include users of compatible retail datasets,
  including non-UK retailers, while identifying UK retail as the current design focus. The built-in
  development/demonstration MUST use UCI Online Retail II restricted to UK orders. That dataset
  supplies training, calibration, validation, and test observations; it MUST NOT be described as a
  universally transferable pretrained model. Other datasets require their own fitting, eligibility,
  uncertainty calibration, and chronological evaluation before recommendations are supported.
- **FR-002**: Users MUST be able to select any catalog product; eligibility MUST be assessed using
  only information available by the selected historical decision date.
- **FR-003**: Sales targets MUST be daily positive product-unit sales. Cancellations and returns
  MUST be excluded from this target and summarized separately; they MUST NOT become negative demand.
- **FR-004**: Data validation MUST report exclusions and aggregation checks. Absent transaction
  dates after a product's first recorded sale MAY become zero only within an assumed complete
  recording period, with the offered-and-available assumption prominently disclosed.
- **FR-005**: Inventory decisions MUST occur before Monday for that Monday–Sunday, with no
  within-period replenishment; incomplete weeks MUST NOT be evaluated as complete weeks.
- **FR-006**: The system MUST compare seven candidates per eligible product: seasonal naive and
  six exponential-smoothing structures formed by no/additive/damped-additive trend crossed with
  no/additive weekly seasonality. Parameters MUST be estimated using past observations only.
- **FR-007**: Candidate selection MUST minimize rolling-origin MAE of seven-day totals on a
  predefined validation period. Candidate failures and deterministic tie handling MUST be recorded.
- **FR-008**: Final performance MUST use a separate chronological test period. Model structure
  selection MUST be frozen before this period; permitted parameter refitting and completed-error
  updates MUST follow a recorded walk-forward policy. Selected-model decisions MUST start only
  after selection completes; earlier candidate comparisons MUST be labeled retrospective.
- **FR-009**: Predictive distributions MUST use model-specific historical errors of seven-day
  total forecasts, observed before each origin. The transformation to nonnegative integer demand
  and any residual-window rules MUST be explicit and reproducible.
- **FR-010**: The app MUST show weekly 80% and 95% prediction intervals and validate the resulting
  distribution using interval coverage, interval width, and CRPS. It MUST show calibration size
  and limitations; insufficient support MUST prevent inventory recommendations.
- **FR-011**: The app MUST report MAE as primary and RMSE as secondary forecast accuracy measures,
  in weekly units, with dates and observation counts. Model comparisons MUST use common weeks;
  undefined values MUST have reasons. No performance improvement is required for project success.
- **FR-012**: Monitoring MUST use EWMA of completed signed weekly forecast errors with limits
  determined from earlier data. Alerts MUST be labeled review signals for bias changes, rather
  than a comprehensive reliability test or an automatic retraining trigger.
- **FR-013**: Costs MUST be finite, strictly positive pounds per leftover unit and pounds per unmet
  unit. They represent net decision penalties, not quantities inferred from selling prices.
- **FR-014**: For each product independently, the app MUST choose integer q >= 0 minimizing
  E[overage_cost * max(q - demand, 0) + underage_cost * max(demand - q, 0)]. It MUST show q,
  expected cost in pounds, expected leftover units, and expected unmet units from the full
  predictive distribution. Ties MUST select the smallest minimizing quantity.
- **FR-015**: The benchmark MUST stock the rounded mean of the preceding eight complete weekly
  sales totals, ignoring cost inputs. Rounding MUST be explicit and consistent.
- **FR-016**: Main policy evaluation MUST be a retrospective simulation against held-out weekly
  sales as a demand proxy. Both policies MUST face the same observations and costs. Before-decision
  expected costs and retrospective simulated costs MUST be clearly distinguished.
- **FR-017**: The system MUST disclose missing stockout information, the unidentifiability of lost
  demand, and the sales-as-demand assumption. Inventory comparisons MUST NOT be presented as
  verified savings or evidence of actual unmet demand.
- **FR-018**: Reports MUST preserve provenance, data version, exclusions, model choices, splits,
  predictions, predictive support, costs, seeds where applicable, and metric definitions so the
  analysis can be reproduced and audited.
- **FR-019**: The checkpoint MUST demonstrate a local end-to-end workflow by November 23, 2026,
  including model search, evaluation, uncertainty, EWMA, and minimal inventory comparison.
- **FR-020**: CSV uploads, public hosting, Tableau, CUSUM, annual seasonality, holiday/price
  predictors, shared budgets, capacity constraints, and multi-period replenishment MUST be deferred
  for the original checkpoint. This delivery boundary does not restrict the intended audience to UK
  retailers or imply that broader dataset support has already been implemented.
- **FR-021**: Statistical and optimization correctness MUST be checked against known examples,
  temporal boundary checks, future-data perturbations, and exhaustive small-distribution inventory
  searches before results are presented as valid.

- **FR-022**: Users MUST be able to save and reopen a named local workspace across browser and app
  restarts. The workspace MUST retain prepared data, source provenance, protocol, selected product,
  decision week, valid costs, active view, and references to completed analyses. Reopening MUST NOT
  require reselecting the original source file when the managed workspace is intact.
- **FR-023**: Saved results MUST be checked for compatible dataset, protocol, analysis version, and
  forecast origin before reuse. Reopening MUST preserve temporal cutoffs, withhold stale outputs,
  report missing/corrupt components, and preserve the last complete save on an interrupted write.
  Restoring completed work does not require resuming a partially executed model fit.
- **FR-024**: Repository documentation MUST cover cloning, the supported environment and dependency
  installation, first-time data preparation, local database creation/location, app launch, workspace
  save/reopen, backup/restore, safe reset, and common errors. The documented fresh-install and
  restart workflow MUST be checked on a clean environment before being described as working.

- **FR-025**: The system MUST provide an on-demand Monte Carlo experiment for one supported product
  and seven-day decision period. It MUST sample independently with replacement from that origin's
  saved predictive distribution, estimate both fixed policies' expected cost/leftover/unmet units,
  and use identical demand draws for paired policy comparisons. The default experiment MUST compare
  sample sizes 100, 1,000, and 10,000 across 100 independently seeded repetitions.
- **FR-026**: The experiment MUST report exact reference expectations, Monte Carlo estimates and
  standard errors, paired cost-difference estimates, repeated-run variability, and a convergence
  display. It MUST also minimize a sampled average-cost objective over a bounded finite set of
  nonnegative integer quantities and assess the resulting quantity under the exact distribution.
  Exact quantile optimization MUST remain the primary stocking recommendation.
- **FR-027**: Monte Carlo configuration, random-generator identity, seeds/streams, support version,
  costs, quantities, and results MUST be reproducible and saved with the workspace. Computation
  MUST respect forecast cutoffs and MUST NOT refit or select forecasting models. Reports MUST
  distinguish Monte Carlo numerical error from demand/forecast uncertainty and MUST NOT present
  within-model simulation gains as evidence of better held-out outcomes or verified savings.

- **FR-028 (Optional Extension)**: The system MAY provide a per-product moving-block bootstrap of
  paired held-out weekly inventory cost differences. If implemented, it MUST use the same fixed
  costs and predefined evaluation window for both policies, preserve pairs and within-block order,
  and resample recorded outcomes rather than refitting models or generating predictive demand.
- **FR-029 (Conditional)**: When the optional extension is enabled, it MUST report the observed mean
  benchmark-minus-optimized cost, bootstrap standard error, approximate 95% percentile interval,
  evaluation dates/count, replicate count, seed, block length, and prespecified block-length
  sensitivity. Short/gapped windows MUST receive an explained unavailable status; no outcome-driven
  window or block-length selection is permitted.
- **FR-030 (Conditional)**: Optional bootstrap settings, outcome identity, random-stream provenance,
  and complete results MUST persist in the workspace. Reports MUST distinguish this uncertainty
  analysis from Monte Carlo numerical error and forecast intervals, disclose dependence/stability
  and small-sample limitations, and state that model refitting/selection uncertainty and verified
  business savings are not established. Omitting the optional extension MUST NOT fail core readiness.

#### Key Entities *(include if feature involves data)*

- **Workspace**: Named local collection of prepared data, saved choices, protocol, and compatible
  completed results, with version and last-successful-save information.
- **Dataset snapshot**: Source, checksum, coverage, exclusions, and completeness assumptions.
- **Product sales history**: Product identity, date, positive units, and eligibility status.
- **Forecast origin**: Monday decision time, information cutoff, and seven-day target period.
- **Candidate result**: Model structure, fit status, daily predictions, weekly total, and score.
- **Predictive demand distribution**: Model-specific completed error history and integer demand
  support, with calibration size, intervals, and validation scores.
- **Inventory decision**: Product, origin, costs, recommended and benchmark quantities, and expected
  outcomes.
- **Policy evaluation**: Matched historical week, observed-sales proxy, and both simulated outcomes.
- **Monitoring record**: Completed error, EWMA state, frozen limits, and review alert.
- **Monte Carlo experiment**: Saved predictive support, fixed policies/costs, sample-size and seed
  configuration, repeated estimates, standard errors, sampled optima, and exact-model regret.
- **Block-bootstrap analysis (optional)**: Paired held-out outcomes, fixed costs/window, block
  lengths, bootstrap settings/streams, replicate means, standard error, intervals, and limitations.
- **Experiment record**: Dataset and source versions, protocol, configuration, outputs, and limitations.

### Success Criteria *(mandatory)*

#### Measurable Outcomes

- **SC-001**: By November 23, a manager can complete selection, forecast review, cost entry, and
  policy comparison for each of three eligible demonstration products in at most five minutes
  after their analyses are prepared, without editing program files.
- **SC-002**: Every supported demonstration product has all seven candidate outcomes recorded,
  with validation scores or explicit failure reasons, and a separate final-test report.
- **SC-003**: Each final-test report contains scored dates and counts, MAE, RMSE, 80%/95% coverage
  and mean width, and CRPS; every unsupported or undefined result has an explicit reason.
- **SC-004**: Every demonstrated inventory decision exposes a nonnegative integer quantity and
  all three expectations; known finite-distribution checks match exhaustive optima and expected
  costs within an absolute numerical tolerance of 0.00000001.
- **SC-005**: Every scored policy comparison uses identical held-out weeks and cost inputs and
  displays the benchmark quantity, recommended quantity, costs, leftovers, and unmet units.
- **SC-006**: Future-outcome changes leave earlier decisions unchanged in all temporal checks;
  no completed-week outcome enters its own forecast, uncertainty estimate, or inventory choice.
- **SC-007**: A clean-environment rerun reproduces selected methods and integer decisions exactly
  and numerical summaries within the recorded tolerances on the recorded reference environment.
- **SC-008**: Demonstration scenarios cover one eligible product, one unsupported product,
  invalid costs, and an error-monitor sequence with a sustained shift; assumptions and simulation
  labels are visible in every inventory report.

- **SC-009**: A browser refresh followed by a full app stop/start restores all saved working choices
  and completed compatible outputs without another source-file selection or model search; the
  reopened workspace remains usable when the original external source path is unavailable.
- **SC-010**: One clean-clone walkthrough completes setup, local database preparation, analysis,
  save, restart, and reopen using only the repository instructions. Two distinct workspaces restore
  their own data/settings, and stale-result and interrupted-save scenarios pass their checks.

- **SC-011**: At least one supported product/week has an experiment covering all three sample sizes
  and 100 repetitions, with exact references, Monte Carlo errors, standard errors, paired cost
  differences, and a convergence display. No monotone improvement or policy victory is required.
- **SC-012**: Fixed-draw numerical fixtures reproduce means and standard errors; small-distribution
  sampled optima match exhaustive integer search. Their exact expected-cost regret is nonnegative
  within absolute tolerance 0.00000001. Identical saved random configuration reproduces the
  experiment in the locked environment, and a new seed leaves primary exact results unchanged.

- **SC-013 (Conditional)**: If the optional bootstrap is implemented, one eligible product report
  includes the observed mean paired cost difference, bootstrap standard error, approximate 95%
  interval, and every prespecified sensitivity result or reason unavailable. Constant-difference
  fixtures give their exact mean, zero bootstrap standard error, and a degenerate interval.
- **SC-014 (Conditional)**: Fixed-index fixtures preserve pairs and within-block order, produce the
  intended number of weeks, and match direct mean/interval calculations. Same-input saved analyses
  reproduce; gapped/short windows are withheld; bootstrap changes leave forecasts, inventory
  quantities, and Monte Carlo results unchanged. These criteria apply only when implemented.

### Assumptions

- The intended user analyzes retail sales or manages retail inventory; the initial demonstration
  represents UK online orders for independent products. No existing stock,
  lead-time pipeline, cross-product coupling, or replenishment is represented in this first version.
  The quantity is stock available at the start of the seven-day decision period.
- Observed positive sales proxy demand only under adequate availability and complete recording.
  Product offering periods, stockouts, and publication delays cannot be established from these
  transaction fields. This is a methodological demonstration, not an operational recommendation.
- Built-in Online Retail II transaction timestamps are treated as UK local civil dates, available by the following
  Monday. Missing or revised reporting cannot be reconstructed and remains a disclosed limitation.
- Public dataset access and attribution are required. No private customer data, accounts,
  authentication, or live business integrations are needed; customer identifiers are not retained
  in analysis outputs.
- Approximately 5–6 hours per week are available. Three training-selected examples support thorough
  demonstration, while all products remain selectable and eligible products can run on demand.
- Numeric eligibility thresholds, split boundaries, tie rules, and computational settings in the
  technical plan are explicit design defaults, not claims that the raw data have already been
  inspected. They MUST be frozen before final-test results are inspected.
- Persistence is local to a user's own machine/workspace. Accounts, cross-device synchronization,
  shared multi-user workspaces, and hosted storage are outside this addition. CSV uploads remain
  deferred; future validated imports must use the same managed-workspace lifecycle.
- Monte Carlo is a bounded statistical computing experiment using the existing empirical weekly
  distribution. It adds no demand observations or tail support. More draws reduce numerical
  sampling error, not uncertainty caused by an incorrect demand model. Historical held-out sales
  replay remains the principal check of policy performance. No new forecasting model is introduced.
- The block bootstrap is an optional post-evaluation extension, not a prerequisite for the core
  app, Monte Carlo experiment, or original checkpoint. It assumes approximately stable paired loss
  differences with short-range dependence over the evaluation window; resampling does not repair
  structural breaks, stockout censoring, or insufficient history. No model is refitted or reselected.
- There are no additional course-rubric constraints. The checkpoint is a working local project;
  public deployment and optional visual dashboards follow only if time remains afterward.

## Technical Plan

**Branch**: No git branch created; resolver feature identifier: `001-forecast-inventory`
| **Date**: 2026-10-26 | **Updated**: 2026-12-16 | **Spec**: [spec.md](specs/001-forecast-inventory/spec.md)

**Input**: `specs/001-forecast-inventory/spec.md`, interview decisions, and constitution v1.0.0.
**Status**: Design only. No application code, data profiling, dependency installation, or execution
of statistical models has occurred. Numerical defaults below are planning decisions to freeze before
final testing, rather than additional user-confirmed interview answers.

### Summary

Build a retail forecasting and inventory app, initially demonstrated locally in Streamlit with
UK product-unit sales from Online Retail II. Use DuckDB
SQL to validate and aggregate transactions, compare seven forecasting structures per selected
product, construct an empirical distribution of seven-day sales, monitor signed errors, and solve
an independent single-period newsvendor problem. Retrospective inventory evaluation uses held-out
sales under an explicit demand-proxy assumption. Neither better forecasts nor inventory savings
are guaranteed. Keep the implementation within approximately 20–24 hours through on-demand product
analysis, cached outputs, one simple interface, and no deployment at the checkpoint.

### Intended audience and dataset-specific fitting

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

Implementation boundary: the fixed 2009–2011 dates, UK-country filter, source aliases, merchandise
mapping, and GBP display below belong to the built-in Online Retail II protocol. Do not apply them
silently to a different retail dataset. A future import must create a separate immutable snapshot,
validate/map its schema and transaction semantics, document country scope, local-day boundaries and
cost currency, and freeze coverage-appropriate chronological splits before model selection/testing.
Retain the same seven-candidate comparison, past-only fit policy, support gates, and exact inventory
objective when their assumptions are appropriate. Never pool another retailer's model errors into
the new dataset's calibration bank. Non-UK applicability requires evidence on that dataset; being
retail data alone is insufficient to guarantee supported forecasts or inventory recommendations.

### Technical Context

**Language/Version**: Python 3.12 proposed baseline; confirm compatible packages at implementation
start, then record the exact patch version and lock dependency versions. No tested environment is
claimed by this plan.

**Primary Dependencies**: Streamlit, DuckDB, Plotly, statsmodels, pandas, NumPy, openpyxl, pytest.
Use the standard library for configuration, hashing, logging, and command parsing. No extra
forecasting framework, solver, API server, or monitoring package is required.

**Storage**: Per-workspace file-backed DuckDB database for prepared product/date tables, a managed
source snapshot, versioned JSON working state, and immutable CSV/JSON analysis bundles. Do not commit customer identifiers,
raw workbook, environments, or caches; include download instructions, attribution, and checksums.

**Testing**: pytest with small known-answer fixtures and one complete integration example; manual
local-app checks. Numerical tests matter more than broad interface snapshot testing.

**Target Platform**: Student laptop; GitHub source repository when initialized by the implementer.
Local execution first. Streamlit Community Cloud (`streamlit.app`) is a later proposed target.

**Project Type**: Single Python package and thin Streamlit web interface, with a small analysis CLI.

**Performance Goals**: Reuse prepared results so the manager can complete the demonstrated workflow
within five minutes. Measure uncached one-product runtime and cache-hit latency on the actual laptop;
there is no promised all-catalog runtime. Fit only selected products and three prepared examples.

**Constraints**: Checkpoint November 23, 2026; 5–6 hours per week. Do not replace model search with
one fixed model to save time. Defer optional presentation work before reducing correctness checks.

**Scale/Scope**: One public workbook (UCI reports approximately 1.07 million transaction rows), UK
only, any product selectable, supported products analyzed individually. One weekly horizon, seven
candidates, one uncertainty method, one monitor, and two inventory policies. Source details are
from [UCI](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii); the workbook is not yet audited.

### Constitution Check

*Gate evaluated before research and again after design: PASS at design level; implementation must
supply the evidence described below.*

| Principle | Design evidence and implementation gate |
| --- | --- |
| Statistical correctness | Fixed weekly target, baseline, explicit assumptions; known-answer checks and failure accounting. |
| Reproducibility | Source checksum, locked environment, protocol hash, saved support and predictions; clean rerun required. |
| No future leakage | Four chronological blocks, past-only fitting and eligibility, completed-error bank; mutation tests required. |
| Explicit metrics | Formulas, units, equal week weights, common comparison weeks, failure counts; no success threshold favoring a method. |
| Readable Python | Small typed pure functions, SQL separation, thin UI; focused numerical tests. |
| Course scope | Original 20-hour core plus buffer; new persistence/docs at 3–5 hours and Monte Carlo at 2–4 hours, estimated separately; on-demand search and explicit deferrals. |

No constitution exceptions are requested. Poor coverage or unfavorable policy results are findings;
incorrect calculations, leakage, or omitted failures block valid reporting.

### Project Structure

#### Documentation (this feature)

```text
SPEC.md                                 # Self-contained coding-agent handoff at repository root
specs/001-forecast-inventory/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── checklists/requirements.md
└── contracts/app-workflow.md
```

`tasks.md` is intentionally left to a later task-generation command.

#### Source Code (repository root)

Proposed paths only; this planning operation does not create them:

```text
app.py
pyproject.toml
requirements.lock
config/protocol.json
src/forecastguard/
├── data.py
├── forecasting.py
├── evaluation.py
├── uncertainty.py
├── inventory.py
├── monte_carlo.py                     # Bounded estimation/optimization experiment
├── bootstrap.py                       # Optional paired weekly block bootstrap
├── monitoring.py
├── workspace.py                       # Save/open, compatibility checks, managed paths
└── cli.py
sql/aggregate_sales.sql
tests/
data/raw/                             # Excluded from version control
workspaces/default/                   # Local only; exclude from version control
├── workspace.json
├── sales.duckdb
├── raw/                              # Managed original source snapshot
└── runs/                             # Completed versioned analysis bundles
README.md                            # Clone/install/run entry point (to be implemented)
docs/                                # Local setup, workspace lifecycle, troubleshooting
artifacts/                            # Optional generated exports
```

**Structure Decision**: One package with one responsibility per module; no separate frontend/backend,
database server, deployment configuration, or abstractions without a concrete use.

### Data Preparation and Availability

1. Obtain the original workbook from UCI with CC BY 4.0 attribution. Enumerate sheet names, headers,
   row counts, timestamp ranges, and potential cross-sheet overlaps. Save a SHA-256 checksum and
   audit summary. Do not assume sheet names or duplicate counts have already been verified.
2. Read sheets with pandas and an explicit openpyxl engine. Normalize documented aliases, including
   `Invoice`/`InvoiceNo`, `Price`/`UnitPrice`, and `Customer ID`/`CustomerID`. Ambiguous aliases are an
   intake error. Read invoice and stock codes as strings, not numerical quantities.
3. Required usable fields: invoice identifier, product code, transaction timestamp, quantity, and
   country. Price is retained for diagnostics, not inferred inventory penalties. Customer ID and
   description are optional; missing values there do not remove otherwise valid sales.
4. For the built-in UK demonstration, use DuckDB SQL to normalize country whitespace/case and
   keep `United Kingdom`; reject unusable
   required fields, nonfinite/noninteger quantities, and invalid timestamps with counted reasons.
   Exclude cancellation invoices (case-insensitive leading `C`) and nonpositive quantities from
   positive-unit sales, preserving separate exclusion summaries. Do not retroactively erase an
   earlier sale because a later return exists.
5. Flag suspected non-merchandise codes for a documented explicit mapping, frozen after intake
   review. Unsupported codes remain selectable with an explanation. Keep large legitimate orders;
   no full-history statistical outlier removal. Do not automatically deduplicate indistinguishable
   invoice/product lines without evidence of source duplication. Resolve overlapping sheet records
   once in the documented intake audit; ambiguous duplication blocks an affected aggregate.
6. Aggregate positive units by exact product code and UK local civil date with DuckDB. Preserve
   daily sums and row/exclusion counts. Do not fill before the first observed qualifying sale.
   Fill later absent dates with zero only within the assumed complete recording period, using
   the agreed offered-and-available assumption. Never infer discontinuation from the last sale
   found in the full dataset.
7. Treat timestamps as local UK civil timestamps for day grouping, not UTC; timezone provenance
   and historical publication delays are unavailable. Use only transactions dated before the
   Monday origin. This is an explicit availability assumption, not a verified reporting history.
8. Remove partial edge weeks from outcomes. Calendar completeness does not prove complete
   transaction capture. Display that limitation and freeze dataset coverage after the audit.

### Forecast Protocol and Search

#### Target and chronological blocks

Let `o` be Monday 00:00 local time. Fit through the previous Sunday; predict the seven dates
`o,...,o+6`. Let `Y_o` be their total positive sales. Each week receives equal evaluation weight.
No random temporal splits, overlap between target weeks, or daily-origin pseudo-replication.

The built-in Online Retail II protocol uses the following complete weeks, derived from UCI's documented coverage.
Confirm them in the intake audit, then freeze them before examining test outcomes:

| Block | Dates inclusive | Purpose |
| --- | --- | --- |
| Initial fitting, 26 weeks | 2009-12-07–2010-06-06 | Fit initial models; select demonstration examples using this block only. |
| Rolling calibration, 26 weeks | 2010-06-07–2010-12-05 | Generate truly out-of-sample weekly errors for every candidate. |
| Rolling selection, 26 weeks | 2010-12-06–2011-06-05 | Score candidates and freeze one winning structure per product. |
| Final test, 26 weeks | 2011-06-06–2011-12-04 | Evaluate selected pipeline and seasonal naive without reselection. |

Do not use partial 2009-12-01–06 or 2011-12-05–09 as complete scored weeks. The final demonstration
forecast origin can be 2011-12-05 using observations through 2011-12-04; its partly observed future
week remains unscored and those partial observations cannot enter its decision. Label this a
historical demonstration, not a forecast for the current calendar year. Actionable selected-model
forecasts and inventory replay are restricted to origins on or after 2011-06-06, after selection
completes. Earlier calibration/selection charts are retrospective candidate diagnostics; they cannot
use the eventual winner as if it had already been chosen at those earlier origins.

#### Eligibility (explicit design defaults)

At an origin, point forecasting requires at least 26 complete weeks of product history, positive
sales in at least 13 of the preceding 26 weeks, and no run of eight zero-sales weeks ending at the
cutoff. Apply these tests to past observations only. These cutoffs bound sparse/inactive products;
they do not establish statistical validity. Products lacking the fixed protocol's history cannot
receive a validation-selected model and must show why. Inventory and interval output additionally
require at least 26 completed valid errors for the method in use and a finite predictive support.
A 26-week calibration block does not ensure 26 usable errors for every product; late introductions,
inactivity, and fit failures can delay support. Never pad the error bank or borrow future errors.

Choose three demonstration products from initial-block characteristics only: rank products meeting
eligibility by number of positive-sales weeks, then total initial units, then product code. Do not
replace examples because test performance is poor. Report later eligibility loss or fit failure.
For a final checkpoint, aim to complete all planned validation weeks and at least 20 eligible test
weeks per demonstration product; if this is not achieved, report the shortfall, not a changed test.

#### Seven candidates and fitting

- `SN7`: repeat the preceding seven daily observations.
- `ES_N_N`, `ES_A_N`, `ES_Ad_N`: no, additive, or damped additive trend; no seasonality.
- `ES_N_A7`, `ES_A_A7`, `ES_Ad_A7`: the same trend choices with additive period-seven seasonality.

Use `statsmodels.tsa.holtwinters.ExponentialSmoothing`, estimated initialization, `missing='raise'`,
no Box–Cox transform, and optimized parameters. Damping is enabled only for additive trend.
Use one documented optimizer and initialization policy for all origins, such as L-BFGS-B with
`use_brute=False`; lock the actual library version and record warnings/convergence status.
[Official constructor and supported options](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.html),
[fit options](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.fit.html).

Create fresh fit objects per origin with expanding past-only history. Project negative daily point
forecasts to zero before summing; use this identical postprocessing in calibration, selection,
test, and the app. Record projection counts. The resulting weekly model point forecast `f_o`
remains real-valued; it is distinct from the mean of the empirical predictive distribution.

Select minimum selection-block MAE of weekly totals. A candidate must have valid forecasts for
all planned eligible selection origins; numerical failures disqualify it rather than reducing its
scored sample. If there are fewer than 20 eligible selection origins, do not declare a winner.
Report counts and failures for every candidate. Compare successful candidates on exactly the same
origins. Ties within absolute `1e-8` MAE use fixed order:
`SN7, ES_N_N, ES_A_N, ES_Ad_N, ES_N_A7, ES_A_A7, ES_Ad_A7`.
No final-test outcomes, CRPS, or inventory costs enter selection.

Freeze structure before test; refit its numerical parameters weekly using expanding history.
Earlier completed test weeks may enter subsequent fits and error banks under this declared policy;
this is prequential evaluation, not an embargo on all test-era updating. A failed test fit yields
no selected-method forecast or recommendation for that week; it does not trigger an unrecorded
reselection. Report planned, eligible, scored, and failed week counts and paired comparison weeks.
Always retain the separately evaluated seasonal-naive baseline. Rolling-origin guidance:
[Forecasting: Principles and Practice](https://otexts.com/fpp3/tscv.html).

### Predictive Demand Distribution and Validation

For each model structure, store `e_j = Y_j - f_j` from prior out-of-sample complete weeks. Begin
with calibration-block errors; append selection and earlier completed test errors under the same
fit policy. At origin `o`, retain the most recent 52 valid completed weekly errors, never the current
week. Require at least 26. Keep errors uncentered so historical bias is not silently removed.

For `m` available errors define equally weighted nonnegative integer support:

```text
x_j = max(0, floor(f_o + e_j + 0.5)),   probability = 1/m for each entry
```

Duplicate support values retain their accumulated probability. This is a simple empirical additive
weekly-error approximation. It assumes recent aggregate errors transfer to the next week; it is
not an ETS state-space predictive distribution or a reconstruction of latent lost demand.
Aggregate weekly errors incorporate realized within-week effects without assuming independent
daily errors. Do not resample independent daily residuals, add daily interval endpoints, or infer
a full distribution from two interval bounds. Display weekly intervals only; daily plots show
point forecasts without fabricated daily uncertainty bands.

Use the entire empirical support for primary expectations and scores. The separate required
Monte Carlo experiment estimates these same expectations to study numerical sampling error; it
does not replace the exact primary calculations.
Define `Q(p)` as the smallest support value whose empirical cumulative probability is at least p.
Central 80% interval: `[Q(.10), Q(.90)]`; central 95%: `[Q(.025), Q(.975)]`. Include endpoints when
scoring coverage. Show the support mean as predictive mean and `f_o` separately as model forecast.
Validate after rounding/clipping, which changes the distribution. Report support size, distinct
values, proportion clipped to zero, and quantile resolution `1/m`. Warn when an inventory critical
ratio falls in the outer `1/m` tails or selects an extreme support value; no tail beyond the
observed residual support is modeled.

For `n` common scored weeks, use these definitions:

```text
MAE = mean(abs(Y_o - f_o))                         [weekly units; lower is better]
RMSE = sqrt(mean((Y_o - f_o)^2))                  [weekly units; lower is better]
coverage(level) = mean(L_o <= Y_o <= U_o)         [fraction; compare with stated level]
mean_width(level) = mean(U_o - L_o)              [weekly units; coverage/width trade-off]
CRPS_o = mean_j(abs(x_j - Y_o))
         - sum_j sum_k abs(x_j - x_k)/(2*m*m)    [weekly units; lower is better]
CRPS = mean(CRPS_o)
```

Use all pair terms for exact empirical-distribution CRPS. Do not use the finite-sample correction
for a different latent-distribution estimand. The scoring-rule basis is
[Gneiting and Raftery (2007)](https://doi.org/10.1198/016214506000001437).
Show baseline and selected-method scores on common scored weeks, dates, and counts; never replace
missing forecasts with zero. Within-product weeks have equal weights. If showing a multi-product
summary, macro-average product scores with equal product weights, show product counts, and keep
per-product results visible. Undefined scores are null with a reason. Do not use MAPE on zero sales.

Report validation and final-test distribution diagnostics separately. Small samples do not justify
claims of nominal calibration or reliable extreme quantiles. There is no required coverage band or
required method improvement for a successful project: numerical correctness and honest reporting
are mandatory; poor calibration is a substantive result.

### Inventory Optimization and Policy Simulation

Let `c_o > 0` and `c_u > 0` be finite pounds per leftover and unmet unit. They are net penalties,
not selling prices, purchase costs, or measured business losses. Quantity means stock available at
the start of the period; starting inventory, ordering lead time, and pipeline stock are not modeled.
Each product is independent, with integer `q >= 0` and no shared budget or capacity limit.

For the empirical support calculate:

```text
L(q) = mean_j max(q - x_j, 0)               [expected leftover units]
U(q) = mean_j max(x_j - q, 0)               [expected unmet units]
C(q) = c_o * L(q) + c_u * U(q)             [expected pounds]
alpha = c_u / (c_u + c_o)
q_star = smallest integer q with F(q) >= alpha
```

Compute the critical ratio stably for very different positive costs; reject nonfinite resulting
arithmetic with an explanation. For this discrete linear objective,
`C(q+1)-C(q) = (c_o+c_u)*F(q)-c_u`, so the smallest quantile minimizer is exact for the supplied
empirical model, including ties. No arbitrary upper capacity or general solver is necessary.
This analytical solution does not prove the forecast distribution represents actual demand.
[Single-period inventory reference](https://rossetti.github.io/RossettiInventoryBook/07-Chapter7.html).

The benchmark is `q_B = floor(mean(previous eight complete weekly sales totals) + 0.5)`.
Use the same half-up rounding convention throughout. Costs do not affect `q_B`.
Show expected cost/leftovers/unmet units for both quantities under the same predictive support.
The optimizer cannot be expected to lose to the benchmark on its own modeled objective; explicitly
separate that mechanical result from the historical policy comparison.

For each eligible held-out origin, choose quantities using earlier data, then substitute observed
`Y_o` for demand and compute both simulated realized costs, leftovers, and unmet units. Report
paired per-week results, means, cumulative costs, and `cost_benchmark - cost_optimized`, including
negative values. Use precisely the same weeks and costs for both policies; show withholding counts.
Default illustrative costs are `c_o=1, c_u=3`, labeled hypothetical and editable. Cost changes
recompute policy arithmetic against cached historical predictive supports, not forecasts or winners.

Historical replay is the principal simulation. Do not describe it as observed lost demand,
verified business savings, a causal effect, or proof of optimal real-world replenishment.
No significance test for cost improvement is needed at checkpoint. The optional block-bootstrap
extension below provides exploratory intervals after core evaluation; it does not establish
verified savings, nominal coverage, or an outcome-dependent model-selection criterion.

### Monte Carlo Estimation and Simulation-Based Optimization

**Added 2026-11-23**: Include this bounded statistical computing experiment on demand for one
supported product and Monday origin at a time, reusing its saved predictive support. This is an
addition to the original schedule, estimated at 2–4 implementation/verification hours to confirm
later. Do not run a repeated experiment for every product/test week by default. It does not change
seven-candidate model search, distribution construction, or the exact primary recommendation.

#### Random sampling and repeated design

Use NumPy `Generator` with an explicitly recorded `PCG64` bit generator and `SeedSequence` root
seed 615. Spawn 100 child streams, one per independent repetition; record the generator, root seed,
spawn keys, NumPy version, and sampling algorithm version. Draw with replacement from saved demand
values and their normalized weights. No extra residual model or parametric demand distribution is
introduced. Official APIs: [Generator](https://numpy.org/doc/stable/reference/random/generator.html),
[choice](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html).

Default sizes are B=100, 1,000, and 10,000; default repetitions R=100. In each repetition draw 10,000
values once and use prefixes for the smaller sizes. Repetitions use distinct child streams; sizes
within a repetition intentionally share nested draws. Use the same draws for both fixed policies
and for every candidate quantity in that repetition. Never pool nested-size estimates as independent
repetitions. Settings are explicit design defaults, recorded rather than selected for favorable
results. Draws must use only the origin's available support, never the future realized outcome.

#### Expectation estimates and Monte Carlo uncertainty

For each fixed quantity q (exact optimizer and eight-week benchmark), draw D_1,...,D_B and compute:

```text
L_b(q) = max(q - D_b, 0)
U_b(q) = max(D_b - q, 0)
C_b(q) = c_o*L_b(q) + c_u*U_b(q)
MC_mean(g) = mean_b g_b
MC_SE(g) = sample_standard_deviation(g_b, ddof=1) / sqrt(B)
paired_delta_b = C_b(q_benchmark) - C_b(q_exact)
```

Report means and standard errors for cost, leftovers, unmet demand, and paired cost difference.
The paired standard error uses the standard deviation of `paired_delta_b`, not independent-policy
standard errors. Compare each estimate with its exact finite-support expectation, recording signed
and absolute error. For each size summarize bias, RMSE of estimates against the exact expectation,
and empirical standard deviation across repetitions. Plot cost estimates/errors versus B with exact
reference lines and across-repetition variability. These are computational diagnostics conditional
on the fitted distribution, not confidence intervals for true business savings.

A larger B does not guarantee smaller error in every particular realization. Degenerate demand can
give exact estimates and zero error. A zero sample standard error when rare outcomes were missed is
not proof of no uncertainty. Show the support count/tail warnings from the base distribution.
Do not add more Monte Carlo draws to claim better empirical tail information or better forecasting.

#### Sample-average optimization experiment

For each repetition/size, define the feasible candidate set as `{0} union distinct(original demand
support)`. All candidates are nonnegative integers and at most the largest support value. For the
piecewise-linear empirical objective a minimizing candidate exists in this set, so there is no
need to scan a potentially huge integer range or invent a capacity constraint.

Evaluate the mean sampled cost of each candidate using common draws. Choose the smallest minimizing
quantity `q_MC`; handle floating ties with a documented scale-aware tolerance
`1e-10 * max(1, abs(minimum_sampled_cost))`. Compare q_MC with q_exact, but judge optimization accuracy
primarily by `regret = C_exact(q_MC) - C_exact(q_exact)`, since distinct tied quantities can have the
same optimal cost. Report sample-objective cost, exact-model cost, regret, runtime and objective
counts. Label sample-objective cost as a training objective; minimizing it does not make it an
unbiased evaluation of the selected quantity. Exact evaluation supplies the independent reference;
future extensions could instead use separate evaluation draws.

Keep q_exact as the app's recommendation. Do not choose a forecast model, seed, repetition, or
primary stocking policy by the best displayed Monte Carlo outcome. Held-out historical sales
replay remains the principal generalization check; conditional simulated superiority under the
optimizer's own assumed distribution is not independent evidence of business benefit.

#### Outputs, caching, and scope

Expose an expandable **Monte Carlo experiment** panel within inventory, with an explicit Run action.
Show B, R, seed, support count, both fixed quantities, exact expectations, simulation summaries,
convergence plot, and sampled-optimum/regret summary. Withhold the experiment when predictive
support is unavailable. Cost/seed changes rerun this experiment only, never forecasting.
Process one repetition at a time to bound memory; record actual runtime instead of promising it.

Save configuration, stream provenance, fixed policies, per-repetition/size summaries, sampled
optima, aggregate diagnostics, and completion status in a separate immutable experiment bundle.
Reference its predictive support by hash and source run/origin. Include costs, numerical-code and
dependency versions, sizes, repetitions, root seed, stream scheme, and support hash in the cache key.
Keep experiment settings separately hashed from the forecasting protocol. Persist references through
the workspace save/open lifecycle; a new seed invalidates only the Monte Carlo bundle. Save the
completed experiment settings as well as result references. Saving large draw arrays is optional if streams reproduce under the locked environment. Do not mark a
partial experiment complete. Raw customer-level data are not needed for this experiment.

### Optional Paired Moving-Block Bootstrap of Inventory Costs

**Added 2026-12-16 — optional extension**. Implement only after the core forecasting, policy replay,
and Monte Carlo workflows pass their checks. Omission is not a failed core/checkpoint requirement.
Planning allowance: 2–3 additional implementation/documentation hours, subject to actual validation;
this is not a change to the historical November checkpoint schedule or a measured runtime claim.

#### Estimand, inputs, and eligibility

For one product and fixed positive cost pair, use completed held-out policy outcomes from the full
predefined evaluation window. Let `delta_t = cost_benchmark_t - cost_optimized_t`; estimate the mean
of these weekly paired differences in pounds/week. Positive values favor the optimized policy.
Keep each paired observation together: resampling the difference directly is equivalent to applying
identical resampled indices to the two cost arrays. Do not independently resample the policies.

Require at least 20 matched, finite, consecutive Monday-origin weeks, and complete paired outcomes
for every week in the predefined window. Never compress a missing week into an apparently adjacent
pair or pick a favorable contiguous subwindow after seeing results. Missing/duplicate dates,
withheld policy weeks, inconsistent costs/protocols, or a short window yield an explained unavailable
status. Use one product at a time; do not pool products as independent weeks. The default window is
the previously defined final-test period. A different window must be explicitly recorded before
its comparative results are used; if selected after viewing them, disclose that choice as exploratory.

This is retrospective inference after outcomes are observed. It cannot feed back into forecast
selection, residual calibration at earlier origins, stocking quantities, or the predefined test.
Neither the bootstrap nor a new seed may rewrite the underlying paired outcomes.

#### Algorithm and fixed design defaults

Use a non-circular moving-block bootstrap: construct all `n-l+1` overlapping consecutive blocks of
length `l` from the dated delta sequence. For each replicate, sample `ceil(n/l)` block starts
uniformly with replacement, concatenate the selected blocks in their original within-block order,
and truncate only the final sampled block so the replicate contains exactly n observations.
Resampling order is for computing a mean, not for fitting a time-series model to artificial dates.

Default primary length is `l=4` weeks, with prespecified sensitivity lengths `l=2` and `l=6` weeks.
These are project defaults, not theoretically optimal lengths. A length is supported only if
`1 <= l <= n` and `floor(n/l) >= 4`; also retain the overall n>=20 eligibility gate. Withhold the
primary interval if its length is unsupported. Report any unavailable sensitivity length and its
reason rather than changing the window. About 26 test weeks still give few effective blocks;
passing these practical gates is not a guarantee of reliable inference.

Use R=2,000 replicates per supported length, explicit NumPy `PCG64`, root seed 615, and a distinct
bootstrap stream namespace, e.g. `SeedSequence([615, 2, l])`, with child streams per replicate.
Record the root entropy, namespace, length, spawn keys/scheme, generator and dependency versions.
Keep these streams and their cache independent of the existing Monte Carlo experiment. Reject
noninteger/negative seeds, R<2, invalid lengths, and nonfinite cost differences. Settings must be
saved before sampling; never choose the narrowest or most favorable sensitivity interval as primary.

For replicate means `m_1,...,m_R` calculate:

```text
observed_mean = mean_t(delta_t)
bootstrap_SE = sample_standard_deviation(m_1,...,m_R, ddof=1)
percentile_interval_95 = [Q_boot(.025), Q_boot(.975)]
bootstrap_bias_diagnostic = mean_r(m_r) - observed_mean
```

`Q_boot(p)` is the smallest replicate mean whose empirical cumulative probability is at least p.
Use the same quantile convention for all lengths. The bootstrap standard error is the spread of
replicate means; do NOT divide it by sqrt(R). More replicates reduce bootstrap simulation noise,
not uncertainty from having only n evaluation weeks. A constant delta sequence gives zero spread
and coincident endpoints; label that a degenerate empirical result, not certainty about future savings.

#### Interpretation and output

Show observed mean, bootstrap SE, approximate 95% percentile interval, bootstrap mean/bias diagnostic,
length, R, seed, date range, n, and number of possible blocks. Include a small sensitivity table for
l=2/4/6 and a weekly-difference plot for assessing stability. Clearly label the primary length.
No hypothesis-test p-values, probability-of-business-savings labels, or guaranteed coverage claims.
An interval crossing zero is compatible with either direction under the approximation; an interval
excluding zero remains conditional on the bootstrap assumptions, recorded policy sequence, and
sales-as-demand simulation. No interval outcome is a project acceptance requirement.

Block resampling preserves dependence within sampled blocks while approximating longer-range
structure. Meaningful inference requires approximately stable differences and sufficiently short
memory. Large trends, regime changes, or outcome-driven selection undermine that interpretation;
flag these concerns and use descriptive reporting when the stability assumption is not defensible.
Do not claim a successful stationarity test proves validity. With the short test history, all intervals
are exploratory and block-length sensitivity must remain visible.

The extension does not refit models or repeat model search; it therefore does not propagate full
model-fitting/selection uncertainty, reconstruct latent demand, or establish causal business savings.
It complements Monte Carlo numerical-error estimates and remains distinct from a demand prediction
interval. Statistical background: [CMU, Simulation for Inference: The Bootstrap](https://www.stat.cmu.edu/~cshalizi/dst/18/lectures/18/lecture-18.html).

#### Persistence, interface, and checks

Add an optional **Bootstrap policy comparison** action to the historical inventory comparison, not
the single-future-week forecast. Reuse saved paired historical outcomes; no model fitting or demand
sampling occurs. Save a separate immutable completed bundle with source run/outcome hash, product,
window, costs, settings/stream provenance, replicate means, per-length summaries and completion state.
Add optional settings/result references to the workspace. Cost/window/outcome or bootstrap-code
changes invalidate only affected bootstrap results; a seed/length change does not alter forecasts,
primary inventory decisions or existing Monte Carlo bundles. Reopen only compatible complete bundles.

Verify fixed block-index fixtures, within-block order, paired indices, exact output length including
final truncation, direct mean/percentile calculations, and SE without sqrt(R) division. Cover constant
and zero differences, short/gapped windows, unsupported lengths, independent stream namespaces,
workspace replay, and unchanged primary results. Tests must not demand a positive policy difference,
a narrow interval, or nominal coverage from a single observed dataset. This amendment creates design
documents only; it does not execute these checks or compute any bootstrap intervals.

### Monitoring

Use signed weekly errors `e=actual-model forecast`. Positive errors mean underprediction. Monitor
the frozen selected structure over test weeks; never use current unfinished-week outcomes.
Use its calibration-plus-selection errors as the pre-test reference, with mean `mu_ref`. Show that
mean separately so a persistent pre-existing bias is not hidden by centering.

Define `z_0=0` and `z_k=.2*(e_k-mu_ref)+.8*z_(k-1)`. Replay the reference errors chronologically,
then take the empirical 95th percentile (inverse-CDF convention) of their absolute centered EWMA
values as the fixed review threshold `H`. Start test monitoring from the final reference state;
alert when `abs(z_k)>H`. Freeze `mu_ref`, `H`, lambda, and selected structure throughout test.
With fewer than 26 reference errors, withhold monitoring. If `H=0`, label the reference degenerate;
any nonzero deviation is a review signal, without a nominal false-alarm claim.

This deliberately simple, empirically calibrated band is exploratory. Serial dependence, selection,
and small reference samples mean 95th-percentile calibration is not a guaranteed 5% future alert
rate. Signed EWMA primarily detects shifts in directional bias; interval/CRPS diagnostics address
other uncertainty failures. No automatic retraining or parameter changes follow alerts.
[NIST EWMA background](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc314.htm).

### Application and Reproducibility Design

One page with product selection and explicit Run analysis action, then four views: sales/forecast,
validation/test comparison, monitoring, and inventory. Display origin/cutoff, assumptions, and status
before results. Product choices cover the catalog; unavailable analyses explain the failed gate.
Use Plotly for sales, daily point forecasts, weekly intervals, errors, and policy-cost comparisons.

Read and aggregate data once; cache serializable results, not mutable fit objects. Product-analysis
cache keys include source checksum, protocol/preprocessing versions, product, dates, candidate
settings, and source revision. A separate cost form reruns only inventory calculations.
[Streamlit caching](https://docs.streamlit.io/develop/concepts/architecture/caching),
[forms](https://docs.streamlit.io/develop/concepts/architecture/forms).

Each run records code revision or source hash, Python/package versions, raw checksum, SQL and
protocol hashes, normalized schema, exclusions, candidates and failed fits, origins, cutoff dates,
daily/weekly predictions, actuals only when observed, error support with source origins, metrics,
monitor reference and alerts, inventory costs/decisions, and Monte Carlo stream/configuration and
summary artifacts. The Monte Carlo experiment uses recorded seeded streams; primary forecast,
empirical-distribution, and exact inventory computations remain deterministic. Exact decisions
and candidate selection must reproduce; floating metrics use `atol=1e-8, rtol=1e-6` in the locked
reference environment. Record rather than hide cross-platform numerical variation.

The saved workspace additionally records completed Monte Carlo settings and bundle references;
reopening a compatible experiment restores its results without new draws.

### Local Workspace Persistence and User Setup

**Added 2026-11-23**: This is a scope addition to the October plan. The dated checkpoint schedule
below is historical; it does not establish that the checkpoint or implementation is complete.
Budget approximately 3–5 additional implementation/verification hours for minimal persistence and
plain documentation, to be confirmed during implementation; MkDocs presentation is optional.

Use a local workspace directory, default `workspaces/default`, selected explicitly by name/path.
Each user clone can create its own workspace; no database server or account is required. Persist
prepared sales in `sales.duckdb`, not just a DataFrame or a temporary SQL relation. An explicit
file-backed DuckDB connection supports reopening data across processes
([DuckDB persistent storage](https://duckdb.org/docs/2.0/clients/python/overview#persistent-storage)).
Keep JSON/CSV result bundles and a small `workspace.json` manifest alongside it. Streamlit session
state may hold live widget values, but durable recovery must read the workspace: it resets on a
browser connection reset ([Streamlit session-state limitations](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)).

- First preparation copies the chosen workbook into workspace-managed storage, hashes/audits it,
  and commits prepared tables plus provenance. Later startup reads the workspace database and
  manifest; the external source file does not need to be selected again. This currently concerns
  the built-in dataset only, not a new CSV upload flow.
- Provide **Save workspace** and **Open workspace** actions and show workspace name, location,
  last successful save, and unsaved-changes indicator. Save valid working choices explicitly and
  after successfully applied analysis/cost submissions. Do not silently persist invalid inputs.
- Save product, Monday origin, costs, active view, protocol snapshot/hash, dataset checksum,
  schema version, analysis-version/source hash, dependency-lock hash, and completed run references.
  Rehydrate settings before rendering their widgets. Loaded run outputs must still be filtered by
  the restored origin's information cutoff; a later week's error bank cannot serve an earlier week.
- Reuse compatible completed bundles before fitting models. Changing only costs recomputes inventory
  arithmetic; changing dataset/protocol/model code invalidates affected numerical results. Loading
  stale results shows an explanation, not a current recommendation. Match all cache keys from the
  reproducibility design. In-memory cache clearing must not delete a workspace.
- Commit database preparation in a transaction with immutable snapshot identifiers; retain tables
  needed by the previous manifest instead of replacing its dataset in place. Write completed bundles to a new immutable run
  directory, then atomically replace the manifest as the last step. Until this pointer update
  succeeds, the previous complete workspace remains authoritative. Save UI state through the same
  atomic manifest replacement. No need for serialized live model objects or resumable partial fits.
- Reopening resolves relative paths within the workspace, validates schema/hashes/bundle completion,
  and reports missing or damaged components. Preserve prepared data when only a result is stale;
  offer explicit recomputation. An unsupported schema is a recoverable error with upgrade/restore
  instructions, not an automatic destructive reset. Handle a busy local database with an instruction
  to close the other writing process; concurrent multi-user writing is outside this design.
- For backup, stop the app and close database connections, then copy the entire workspace, including
  the source snapshot, database, manifest, and run bundles. Reopen a restored copy at a different
  path using relative references. Deleting a workspace requires an explicit user action; do not
  delete it through a generic clear-cache action. Keep workspaces/raw data out of Git.

Provide a root README linking `docs/local-setup.md`, `docs/workspaces.md`, and
`docs/troubleshooting.md`. Cover clone URL (once the GitHub repository exists), supported Python and
exact dependency installation, OS-specific environment activation, initial dataset acquisition and
attribution, database creation/path, workspace selection, app launch, save/restart/reopen, backup,
restore, explicit reset, stale results, schema errors, and file locks. Commands must use the actual
implemented CLI and pass one clean-clone smoke check. Do not publish invented working setup claims.
Plain Markdown is sufficient initially. Optionally render the same docs through MkDocs after the
workflow works; keep a separate docs dependency group and avoid a second copy of the instructions.

Future validated CSV imports should create a new immutable dataset snapshot inside a chosen
workspace and invalidate related analyses. Hosted persistence would require a separate design for
user identity, isolation, and durable storage; the local design makes no cross-device promise.

### Correctness and Acceptance Evidence

- Data: hand-computed UK aggregate, returns separate, no dependence on customer IDs, exclusion
  reconciliation, and overlap/duplicate handling. First-sale and partial-week boundaries explicit.
- Leakage: modify/append future transactions and future errors; earlier eligibility, forecasts,
  banks, quantities, and monitor states must stay identical. Also assert each bank source week ends
  before the decision origin and no final-test values enter structure selection.
- Models: all seven structures instantiated correctly; seasonal-naive toy example; daily totals
  sum correctly; deterministic ties and all-fold failure rules; identical postprocessing everywhere.
- Metrics: hand-computed MAE, RMSE, coverage and width; degenerate-distribution CRPS equals absolute
  error; a two-point distribution verifies all CRPS pair terms. Empty samples produce unavailable.
- Inventory: exhaustive integer comparison over `0..max(support)` on small distributions; exact
  critical-ratio ties, all-zero demand, high/low ratios, duplicate support, and expected-cost identity.
  Match expected costs within `1e-8`. A larger cost input need not improve true outcomes.
- Simulation: both policies use identical held-out outcomes, eight prior weeks only, no resubstitution
  outcome in its own uncertainty support, and signed savings retained.
- EWMA: manual recurrence and frozen reference; no unfinished-week update; synthetic sustained
  shifts trigger review and future errors do not change earlier states.
- End to end: one clean rerun and three training-selected examples; unsupported product and invalid
  cost UI flows; saved reports match displayed metrics. Record runtime on the actual laptop.

- Persistence: save, refresh, stop/start, and reopen with original source moved; restore product,
  origin, costs, active view, prepared sales and compatible result references without another fit.
  Exercise changed-data/protocol invalidation, an earlier-origin restore, two workspaces, interrupted
  save, damaged manifest/bundle, and backup relocation; preserve the last complete save.
- Documentation: follow clone/install/prepare/run/save/reopen from a clean environment and record
  versions and command outcomes. Only mark published commands working after this walkthrough.

- Monte Carlo: deterministic fixed-draw mean/SE and paired-difference fixtures; draws confined to
  support and shared by both policies; child-stream replay; degenerate support; seed changes do
  not alter exact recommendations or model choice; snapshot/origin/seed cache invalidation.
- Sample-average optimization: small fixtures match exhaustive integer search, including ties and
  zero demand; evaluate every selected q_MC under exact support and verify regret >= -1e-8. Do not
  assert that every random run improves with B or that every approximate optimizer equals q_exact.
- Experiment persistence: completed configuration/results survive restart and reproduce with the
  locked generator environment; missing or partial bundles are not shown as complete.

These are planned checks, not test results from an implemented application.

- Optional bootstrap, if implemented: complete paired consecutive held-out weeks, fixed costs,
  moving-block/truncation fixtures, correct bootstrap SE and percentile endpoints, degenerate cases,
  block-length sensitivity/unavailability, independent stream replay and saved-workspace recovery.
  Omission does not block the core acceptance gate; no bootstrap feature is implemented here.

### Milestones, Budget, and Risks

| Dates (2026) | Core hours | Deliverable and gate |
| --- | --- | --- |
| Oct 26–Nov 1 | 5 | Intake audit, frozen protocol, SQL daily aggregates, seasonal-naive path and boundary checks. |
| Nov 2–8 | 5 | Six smoothing structures, rolling model search, model-specific errors, MAE/RMSE and fit-failure report. |
| Nov 9–15 | 5 | Integer empirical support, intervals/CRPS, exact optimizer, historical benchmark simulation and numerical fixtures. |
| Nov 16–22 | 5 | EWMA, thin interface and plots, three examples, clean rerun, checkpoint narrative and limitations. |
| Nov 23 | 0 scheduled | Demonstrate local workflow; retain up to four additional hours from 6-hour weeks as buffer. |

The 20-hour core is ambitious, not an assurance. Integrate numerical checks with each stage. If
behind, remove visual polish, optional exports, and extra example products before any agreed model
search, evaluation, uncertainty, optimizer, monitoring, or correctness requirement. If core gates
still cannot be met, report the specific incomplete scope rather than quietly claiming completion.

| Risk | Mitigation |
| --- | --- |
| Workbook quality or sheet overlap | Audit first; preserve counts, inspect ambiguous duplication; do not assume a cleaned source. |
| Late/sparse or discontinued products | Past-only eligibility, visible unsupported status, any-product selection retained. |
| Slow repeated fits | On-demand one-product work and cache; no all-catalog fitting. Profile before changing search. |
| Nonconvergence | Explicit failure records and all-fold candidate qualification; no silent omission or replacement. |
| Only 26–52 tail observations | Show support resolution and extreme-cost warnings; report poor coverage honestly. |
| Nonstationary errors or wholesale orders | Show calibration/test diagnostics and EWMA limitations; no guarantee of reliable demand tails. |
| Sales censored by unavailable inventory | Disclose availability assumption; simulate only; do not estimate verified lost demand. |
| Selection optimism and limited test size | Separate test, frozen structure, no outcome-driven retuning or significance claims. |
| Time budget | Keep local, one horizon, seven models, one monitor and exact optimizer; Monte Carlo runs on demand for one product/week; defer hosting/CSV/Tableau. |
| Monte Carlo misinterpretation | Show exact references and numerical errors; more draws cannot correct model error or prove business savings. |

Optional bootstrap scope added December 16 is budgeted separately at approximately 2–3 hours and
must not displace core numerical validation. Avoid automatic all-product analyses, nested refitting,
and new dependencies; the existing NumPy stack suffices for the specified algorithm.

### Complexity Tracking

No constitution violations or extra infrastructure. Exact expectations and the integer quantile
remain the primary solution. A separate bounded Monte Carlo module supplies numerical experiments
without adding model fits, general-purpose solvers, or a multi-period inventory problem.

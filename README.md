# ForecastGuard

**Weekly retail forecasts, honest evaluation, and cost-aware stocking decisions.**

- **Live app:** [Open ForecastGuard](https://forecastguard-kate.streamlit.app/).
  Choose a workspace name or open either demo from the sidebar. Hosted workspaces are temporary;
  download your results before leaving. See [hosting details](docs/deployment.md).
- **Run locally:** [local setup](docs/local-setup.md) for persistent workspaces on your computer.
- **Documentation:** [walkthrough](docs/user-guide.md) · [methods](docs/methods.md) · [saved workspaces](docs/workspaces.md)
- **Reports:** [validation and example results](docs/validation.md) · [requirements mapping](docs/submission-checklist.md)
- **Video:** [recording route and narration](docs/demo-recording.md). The final recording/video URL is a separate student submission.
- **Agentic workflow:** [AI_USAGE.md](AI_USAGE.md).

ForecastGuard is intended for anyone working with compatible retail sales data. Its UK development
focus comes from the example data, UK civil-date and GBP defaults, rather than a guarantee of
accuracy or one universally transferable pretrained model. Each product/dataset is fitted separately.

The demonstration includes L-BFGS-B fitting, Monte Carlo simulations, and an optional block bootstrap
for paired inventory cost differences. See [methods](docs/methods.md) for when these apply.

## Quick start (Python 3.12)

```bash
git clone https://github.com/seoyeonkatejung/forecastguard.git
cd forecastguard
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pytest -q
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). On Windows use
`py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` for environment creation/activation.
The remaining `python -m ...` commands are the same. The tested platform is macOS/Apple Silicon;
Windows instructions have not been independently exercised. VS Code can also use this `.venv`.

The included demo file is `data/cleaned_data/online_retail_ii_clean.csv` (about 41 MB).
If it is absent from your checkout, obtain this prepared file from the project owner, or upload
a compatible CSV/Excel file. The original public workbook is available from [UCI](https://archive.ics.uci.edu/dataset/502/online+retail+ii),
but the app does not silently replace the prepared CSV with it.

## Walk through a real scenario

1. Set **Workspace folder** in the sidebar and click **Use this workspace**. Then choose
   **Built-in UK retail demo**, choose whether to clean first, and click **Analyze built-in UK data**.
   Either demo shortcut also selects its own separate workspace automatically.
2. Preparation reports SQL aggregates and exclusions. It automatically analyzes the first
   initial-training-ranked eligible product. Any catalog product remains selectable; unsupported
   products show their history and specific eligibility reasons.
3. Open **Model comparison**: validation MAE chooses among seasonal naive, six exponential-smoothing
   models, and SARIMA. The SARIMA panel shows an initial-training-only L-BFGS/Powell/Nelder-Mead pilot.
   A converged finite-fit solver is selected by a frozen likelihood/tie policy, not by test outcomes.
4. In **Inventory lab**, enter strictly positive leftover/unmet-demand penalties and compare the
   exact empirical newsvendor quantity against the prior eight-week mean policy. Cost changes reuse forecasts.
5. Run the seeded Monte Carlo experiment; compare numerical estimates with exact expectations.
6. Save the workspace and reopen it after a restart. Prepared data and compatible completed results
   reload without the external source or another model fit.

For your own data, choose **Upload a retail dataset**. **Yes** reveals cleaning options before the raw
file uploader; **No** skips source cleaning and starts preparation/analysis after upload. Regardless
of this choice, the statistical target remains positive product-unit sales; cancellations and returns
are never negative demand. Use **All countries** when there is no country column, and declare local
business-day and cost-currency assumptions. [Schema and limitations](docs/user-guide.md).

## Statistical methods and evidence

The supplied cleaned CSV has 52 complete weeks, so the app freezes an **exploratory four-by-13-week**
protocol from coverage before scoring. It requires 13 earlier weeks and 13 completed errors for
uncertainty; this is not equivalent to the original two-year/26-error evidence target. Datasets with
104+ complete weeks use the standard 26-week calibration/selection/test blocks.

**New: 13–51 complete weeks automatically use [short-history mode](docs/short-history.md).**
This provides a prespecified seasonal-naive next-week point forecast. At exactly 13 weeks there
are no completed eligible accuracy checks; 14/15 weeks can provide 1/2, with at most eight descriptive
rolling checks. There is no model search or independent test, and intervals, inventory recommendations,
Monte Carlo and EWMA limits are withheld. Fewer than 13 complete weeks remains history only.

Fresh fits use expanding past-only daily histories and weekly totals. Models are selected on
validation MAE; test MAE/RMSE are reported on common successful weeks. Uncentered completed weekly
errors form an integer empirical demand distribution. Reports include CRPS, interval coverage and
width, sample sizes, fit failures and exploratory EWMA bias-shift monitoring. Inventory uses an exact
critical-ratio quantile, with hypothetical costs; held-out comparisons use sales as a demand proxy.
The optional block bootstrap requires 20+ consecutive paired test weeks and is unavailable for the
13-week compact demo. No improvement, nominal calibration, or real business savings is guaranteed.

Methods: [rolling-origin evaluation](https://otexts.com/fpp3/tscv.html),
[statsmodels SARIMA fitting](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.fit.html),
[exponential smoothing](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.html),
[proper scoring rules](https://doi.org/10.1198/016214506000001437),
[single-period inventory](https://rossetti.github.io/RossettiInventoryBook/07-Chapter7.html).

## Reproducibility from the command line

```bash
python -m forecastguard.cli prepare --source data/cleaned_data/online_retail_ii_clean.csv --workspace workspaces/default
python -m forecastguard.cli analyze --demo --workspace workspaces/default
python -m forecastguard.cli monte-carlo --product 85123A --workspace workspaces/default
```

`--demo` analyzes three products ranked from initial history only. `--product CODE` analyzes another
product. Optional preparation flags include `--clean`, `--drop-zero-price`, `--market`, and `--currency`.
Experiment commands require an existing compatible analysis; they never silently refit models.
Runs store data checksum, protocol, selection, solver diagnostics, daily/weekly forecasts, support
provenance, environment and source hashes. Full analysis bundles can be downloaded in the app.

## Credits and license

Original code is [MIT licensed](LICENSE). Online Retail II is CC BY 4.0, donated by Daqing Chen;
see [dataset attribution](DATA_LICENSE.md). Computation uses pandas/NumPy, DuckDB, statsmodels/SciPy,
Streamlit, Plotly and openpyxl. Codex assisted implementation and verification as documented in
[AI_USAGE.md](AI_USAGE.md). The older notebook uses a different two-year dataset/protocol; its outputs
are retained as historical experiments and are not the cleaned-CSV app's reported results.

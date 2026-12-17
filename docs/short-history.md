# Forecasting from 13 weeks

ForecastGuard chooses a mode automatically from the number of **complete Monday–Sunday weeks**:

| Available coverage | What the app provides |
|---|---|
| Fewer than 13 weeks | Sales history and the reason forecasts are unavailable |
| 13–51 weeks | A prespecified seasonal-naive next-week point forecast; limited descriptive rolling checks when possible |
| 52–103 weeks | The compact full workflow: eight-model validation selection, held-out evaluation, and uncertainty/inventory when supported |
| 104+ weeks | The standard full evaluation profile |

The product also needs 13 complete weeks of its own prior history in short mode, positive sales
in at least 7 of those 13 weeks, and no eight trailing zero-sales weeks. Global dataset coverage
alone does not make a late or inactive product eligible. Missing days after first sale are zeros
only under the stated complete-recording and offered-and-available assumptions.

## How the short forecast works

The fixed **seasonal-naive (SN7)** method repeats the previous complete week's seven daily values.
It is a transparent starting point for weekly patterns. It is not a validation-selected winner;
short mode does not run SARIMA optimizer comparisons or eight-model selection. Each forecast uses
observations strictly before its next Monday cutoff. Partial edge weeks never enter fitting or scores.

At exactly **13 weeks**, all 13 provide the initial history. There is no subsequent complete week
to evaluate a forecast made after 13 training weeks, so **MAE and RMSE are unavailable, not zero**.
At **14 weeks**, one rolling check can be available; at **15**, two. With longer short histories,
show the latest **up to eight** eligible weekly checks. Each uses past-only observations and a
complete later outcome. Counts, failures and ineligible dates are shown. Their descriptive errors
are limited evidence, not a separate final-test estimate or proof of future accuracy.

## What is deliberately unavailable

Short mode provides no prediction intervals, validated demand distribution, interval coverage/CRPS,
exact cost-based stocking recommendation, inventory replay, Monte Carlo, bootstrap, or EWMA limits.
A point forecast does not supply a demand distribution. The app does not manufacture one from
training residuals or a few weekly errors, and does not label a point forecast as an optimal stock.

Use the **Forecast** and **Model comparison** views to inspect points and rolling-check counts;
**Inventory lab** and **Reliability** explain why their outputs are withheld. The saved/downloadable
bundle includes the short-mode protocol and explicit unavailable reasons, so reopening a workspace
cannot turn these results into apparently validated full-mode outputs.

The original full evaluation remains available automatically at **52+ complete weeks** and retains
its own eligibility, error-bank and support gates. The supplied cleaned UK CSV still uses that
full compact workflow. See [methods](methods.md) and [validation](validation.md).

Try the explicitly synthetic [13-week sample](../examples/upload_13_weeks.csv) with **All countries**; it has no country column.

## Open the example with one click

Click **Open short-history demo** in the sidebar under **LOCAL WORKSPACE**. The app creates the
separate synthetic 13-week workspace on first use, or reopens its saved results, and takes you to
Overview. Your current dataset and saved analyses remain in their original workspace. The folder
field updates automatically; you can set the previous folder and click **Use this workspace** to return.

If the original demo workspace now contains another dataset, the button preserves it and opens
a separate matching synthetic demo workspace automatically. It checks the source checksum as well
as short-history coverage, so another 13-week upload is not mistaken for the packaged example.

Click **Open full-history demo (52 weeks)** in the sidebar to return to the built-in UK dataset
and its full compact evaluation. It reuses compatible saved results, opens Overview, and preserves
the short-history workspace. If the default workspace contains different data, a separate full-demo
workspace is used instead of replacing it.

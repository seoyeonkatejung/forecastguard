# Using ForecastGuard

## Data intake

First set **Workspace folder** in the sidebar and click **Use this workspace**. Data-source and
upload controls are hidden until a folder is explicitly confirmed. Editing the folder hides intake
again until you confirm the new location. Either demo shortcut selects its own separate folder.
Saved analyses may still be viewed before confirming a folder for adding or replacing data.

Choose a source, then answer **Would you like ForecastGuard to clean your data first?**

- **Yes:** choose negative-quantity, cancellation-invoice and zero-price removal before providing
  the raw CSV/Excel file. The app records ordered removal counts and offers a sanitized cleaned download.
- **No:** the source is unchanged; uploading starts schema validation and analysis automatically.
  Positive-unit target construction still excludes returns, cancellations, invalid fields and selected
  non-merchandise codes. Those mandatory statistical exclusions are separately counted.

CSV columns: product (`StockCode`, `product_id`, `sku`), date (`InvoiceDate`, `date`, `timestamp`),
and integer units (`Quantity`, `quantity`, `units`). Invoice, price, description and country are optional.
Known alternative aliases are shown in the app. Ambiguous aliases cause an error instead of a guess.
Dates should be unambiguous ISO local timestamps; mixed timezones must first be converted to one
business timezone. Declare the local-day interpretation and cost currency. **All countries** allows
single-market files without a country column. The UK service-code mapping is optional for uploads.

Excel sheets are merged only if their overlapping timestamp ranges contain identical full-row hash
multisets, preserving within-sheet multiplicities. Nonidentical overlap stops intake for a source audit.
Do not merge independent stores with identical SKU names unless they form the intended aggregate market.

The first initial-training-ranked eligible product starts automatically. Select any catalog code to
run or reopen its analysis. Too-short data and late/sparse/inactive products receive history and reasons,
not invented zero scores. At least 13 complete Monday–Sunday weeks allow a point-only baseline;
52 weeks are required for the full comparison protocol; it is designed for stable product histories, not annual or complex multi-seasonal demand.

## Views

- **Overview:** decision cutoff, point forecast, validation-selected model and held-out evidence.
- **Forecast:** the **Forecast model** dropdown defaults to the best model by rolling validation.
  Choose another candidate to see its daily and weekly predictions for the selected decision week.
  Its intervals use only earlier errors from that same model; failures are shown explicitly.
  Previewing a model leaves the validation winner and inventory recommendations unchanged.
  In short-history mode only the prespecified seasonal-naive baseline is available.
  The model point forecast and empirical predictive mean are deliberately separate.
- **Model comparison:** all eight validation candidates, common-week held-out metrics, failures,
  explicit SARIMA optimizer pilot and its separate prespecified test comparison.
- **Inventory lab:** positive hypothetical costs, exact integer stock, expectations, prior-eight-week
  benchmark, paired historical simulation, Monte Carlo and optional bootstrap.
- **Reliability:** frozen-reference signed-error EWMA. Alerts are review signals, not causal diagnoses.
- **Data & audit:** input checksum, source/target exclusions, SQL, protocol, versions and bundle download.
- **Recording guide (local app only):** actual-app route and course video/submission requirements.

Changing costs does not change model selection or refit forecasts. Apply cost edits with **Compare
policies**; invalid costs are not saved. Navigate or click **Save** to persist valid choices. Opening
another workspace switches both data and results. See [workspace recovery](workspaces.md).

See [short-history mode](short-history.md) for 13–51-week forecasts, limited rolling checks and explicitly unavailable uncertainty/inventory outputs.

## Saturdays and zero-filled dates

The Saturday recording note is shown only after choosing **Built-in UK retail demo** (including
the full-history demo shortcut), when the prepared data have no recorded positive Saturday sales.
That source choice is saved for each dataset snapshot. Uploaded datasets never receive this
built-in-specific note, even if they have no Saturday sales or use the same filename. Older saved
workspaces with unknown provenance do not receive the note until the built-in demo is explicitly chosen.

The note explains that, after first sale, missing dates are represented by zeros for a regular
seven-day series. Those zeros refer to recorded sales, not proof of zero customer demand or a
confirmed shop/invoice-processing schedule. General availability assumptions still apply to uploads.

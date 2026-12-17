# Save, reopen and recover

For the hosted app, see [deployment and temporary session workspaces](deployment.md).

Each local workspace contains:

```text
workspace.json          # atomic pointer + valid working choices
sales.duckdb            # immutable snapshot-tagged daily sales, catalog, provenance
raw/<sha256>.csv        # managed source, local only
runs/<id>/              # complete result JSON + checksum/completion manifest
experiments/<id>/       # separately versioned Monte Carlo/bootstrap bundles
pending/<cache-key>.json # selection frozen before final testing
```

The app saves successful preparation/analysis and valid submitted costs automatically. **Save**
records valid choices; **Use this workspace** confirms or switches workspace folders. Restarting/reloading reads the manifest
before widgets, then reopens prepared data and compatible results without the external source.
No live fitted models or arbitrary Python objects are serialized. Original uploaded sources stay
local; keep the complete `workspaces/` tree out of Git.

A result key includes dataset checksum/settings, product, protocol, implementation source hash and
actual package versions. Costs and Monte Carlo seeds do not enter the forecast key. Source/protocol/code
changes make old results incompatible; the app recomputes compatible data only when needed and never
presents another dataset's cached result. Support is tied to each origin's completed prior errors.

Run bundles are complete before the atomic manifest pointer update. An interrupted result save leaves
the preceding manifest usable; a stray partial folder is not shown as complete. Changed preparation
settings create a new snapshot while retaining earlier snapshot tables. Missing/corrupt components
produce an explanation; files are not silently deleted or reset. **Recompute this product explicitly**
replaces its pointer with a new complete bundle, keeping previous files for recovery.

For backup, stop the app and copy the entire workspace folder. Open the copy at a different path;
all managed references are relative. Do not copy a live database or only its manifest. To start over,
explicitly choose a new empty workspace. Clearing Streamlit's transient cache is not workspace deletion.
Multiple concurrent writing processes/users are outside this local app's scope.

## Workspace before upload

On a new browser session, confirm the sidebar folder with **Use this workspace** before data
intake is enabled. The default path is a suggestion, not an implicit upload destination. Invalid
or blank paths cannot unlock intake; changing the path requires confirmation again. Demo shortcuts
explicitly select their own folders. Prepared data and compatible results still reopen without
rereading the external source. Dataset source choices are stored per snapshot in `workspace.json`
(`data_sources`), so the built-in Saturday note is never inferred from an uploaded filename.

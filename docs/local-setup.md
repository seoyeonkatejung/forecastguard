# Run locally from a fresh clone

For the hosted app, see [deployment and temporary session workspaces](deployment.md).

Use the exact commands in [README](../README.md#quick-start-python-312). Python **3.12** is required;
a separately activated `.venv` avoids the machine's incompatible Python 3.11 numerical binaries.
The lock records the tested versions. No OpenAI key, database server, cloud account or paid API is needed.

From an activated environment:

```sh
python -m forecastguard.cli prepare --source data/cleaned_data/online_retail_ii_clean.csv --workspace workspaces/default
python -m forecastguard.cli analyze --demo --workspace workspaces/default
python -m streamlit run app.py
```

Preparation creates the local DuckDB database. The second command precomputes three training-ranked
products. Subsequent app visits reopen these complete results, which makes screen recording smooth.
The app can also prepare/analyze with one button, so CLI preparation is optional.

Choose another workspace with the sidebar or set `FORECASTGUARD_WORKSPACE` before launch. On macOS/Linux:

```sh
FORECASTGUARD_WORKSPACE=workspaces/recording python -m streamlit run app.py
```

After installation, `./scripts/start.sh` runs the project's `.venv` without requiring shell activation.
If the default port is occupied, use `python -m streamlit run app.py --server.port 8502`.
Stop the server with Ctrl+C. Local access is the verified submission route; no deployment URL is claimed.
The exact tested commands/platform and remaining external submission tasks are in [validation](validation.md).

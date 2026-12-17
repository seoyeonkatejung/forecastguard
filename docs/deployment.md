# Public deployment

Use Streamlit Community Cloud with repository `seoyeonkatejung/forecastguard`, branch `main`,
entry point `streamlit_app.py`, and Python **3.12** in Advanced settings.
Dependencies are installed from `requirements.txt`. No secrets or API keys are required.
The built-in demonstration reads `data/cleaned_data/online_retail_ii_clean.csv`.

Each hosted visitor gets a separate temporary workspace. Choose a workspace name first,
or use either demo shortcut. Uploads are processed on the hosting server, not on the visitor's
computer. Download the results before leaving. Workspaces are not accounts or durable storage:
a refresh, disconnected session, hosting sleep, or restart can lose access to them.
Do not upload confidential or personal data to this public teaching demonstration.

For persistent workspaces on your own computer, follow [local setup](local-setup.md) and run
`streamlit run app.py`. The public entry point always enables session isolation; local absolute
folder paths are not available there.

Live app: [ForecastGuard](https://forecastguard-kate.streamlit.app/).

Deployed and smoke-tested on December 17, 2026. The hosted short-history demo produced the
expected 91-unit point forecast with its validation and uncertainty limitations displayed.

# Troubleshooting

- **Python/SciPy import error:** use the pinned Python 3.12 `.venv`, not the machine's base Python.
  Run `.venv/bin/python -m streamlit run app.py` on macOS/Linux after installation.
- **Built-in CSV missing:** use the prepared project file named in README, or upload a compatible
  retail dataset. The app will not silently substitute the original two-year workbook.
- **No country column:** choose **All countries**. The country field is optional for a single-market upload.
- **No qualified model:** inspect eligibility and failure reasons. The fixed split requires at least
  52 complete weeks for full evaluation. A 13–51-week file gets a point-only seasonal-naive baseline;
  sparse/late products or fewer than 13 complete weeks may remain history-only. Do not change dates to improve scores.
- **Intervals/inventory unavailable:** too few completed valid weekly errors. Never pad with future
  errors, borrow another product's errors, or substitute two interval endpoints for a distribution.
- **Bootstrap unavailable:** the compact dataset has 13 test weeks; the optional method requires 20+.
- **Database busy:** stop the other app/CLI writer, then reopen. No database deletion is required.
- **Saved bundle damaged:** preserve files, back up the workspace, then explicitly recompute or restore
  a whole known-good workspace. A missing database cannot be reconstructed from its manifest alone.
- **Upload not reprocessing:** select another file or change preparation choices; identical input and
  settings are not automatically reprocessed on every view/cost change.
- **Negative cost difference:** this is a retained historical simulation result, not an application error.

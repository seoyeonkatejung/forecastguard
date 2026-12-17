# Dataset attribution and preparation

The built-in source is **Online Retail II**, donated by Daqing Chen, UCI Machine Learning Repository.
Dataset DOI: [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D).
Source: [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii).
License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

The application uses the owner's supplied `data/cleaned_data/online_retail_ii_clean.csv`.
It contains 485,125 UK transaction lines from 2010-12-01 to 2011-12-09. Its upstream cleaning
history is not reconstructed by the app. The app separately audits it, constructs positive-unit
merchandise targets, and excludes the partial first/last target weeks. Optional cleaning choices
are recorded separately. It does not substitute the older two-sheet workbook or notebook results.

The source has public customer identifiers; model preparation and downloadable analysis bundles
retain no customer identifiers. User uploads stay in local ignored workspaces and are not committed.
Do not put private business data or credentials in the public repository.

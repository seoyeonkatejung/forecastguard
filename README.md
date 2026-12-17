# Forecastguard

ForecastGuard is a demand forecasting and inventory decision-support prototype relevant to Manufacturing DX, demonstrated using retail sales data.

ForecastGuard is intended for anyone working with a compatible retail sales dataset, including
retailers outside the UK. It is especially suited to UK retail use cases since its development
and demonstration models are trained and evaluated on UK orders from Online Retail II, with UK-date
and GBP defaults. This does not establish an accuracy advantage for every UK dataset.

This app is trained based on online retail dataset from UK. 

Online Retail II (`online_retail_II 2.xlsx` locally) supplies training, calibration, validation and
held-out testing for the demonstration. Models are fitted separately to each dataset's own product
history; the app does not transfer one pretrained UK model unchanged to other retailers. The current
checkpoint uses built-in UK data; general uploads remain future work with compatibility checks and
dataset-specific fitting/evaluation. See [SPEC.md](SPEC.md) for scope and requirements.

Datasets: 
https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii 

Statistical Methods:\
Optimize predictive model using Quasi-Newton methods (L-BFGS-B)\
Monte Carlo simulations\
Optional block-bootstrap analysis of paired inventory cost differences

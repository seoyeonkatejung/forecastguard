"""Small, importable numerical helpers for the ForecastGuard teaching notebook."""
from __future__ import annotations
import hashlib
import json
import warnings
from pathlib import Path
from time import perf_counter

import duckdb
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

MODELS = {
    'SN7': (None, False, None),
    'ES_N_N': (None, False, None),
    'ES_A_N': ('add', False, None),
    'ES_Ad_N': ('add', True, None),
    'ES_N_A7': (None, False, 'add'),
    'ES_A_A7': ('add', False, 'add'),
    'ES_Ad_A7': ('add', True, 'add'),
}
PROTOCOL = {
    'initial': ['2009-12-07', '2010-06-06'],
    'calibration': ['2010-06-07', '2010-12-05'],
    'selection': ['2010-12-06', '2011-06-05'],
    'test': ['2011-06-06', '2011-12-04'],
    'demo_origin': '2011-12-05', 'optimizer': 'L-BFGS-B',
    'use_brute': False, 'maxiter': 1000, 'error_min': 26, 'error_max': 52,
    'tie_atol': 1e-8, 'minimum_selection_weeks': 20,
    'cost_overage': 1.0, 'cost_underage': 3.0, 'seed': 615,
    'non_merchandise': ['POST', 'DOT', 'M', 'D', 'C2', 'BANK CHARGES',
                        'AMAZONFEE', 'ADJUST', 'ADJUST2', 'TEST001', 'TEST002', 'CRUK'],
}
SQL = """
SELECT product, CAST(stamp AS DATE) AS day, SUM(quantity) AS units
FROM clean GROUP BY product, CAST(stamp AS DATE) ORDER BY product, day
"""


def digest(path: Path) -> str:
    """SHA-256 of the exact source bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(source: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Audit sheets, reconcile exact cross-sheet overlap, and aggregate UK positive units."""
    sheets, audit, ranges = [], [], []
    aliases = {'invoice': ['Invoice', 'InvoiceNo'], 'product': ['StockCode'],
               'stamp': ['InvoiceDate'], 'quantity': ['Quantity'], 'country': ['Country']}
    with pd.ExcelFile(source, engine='openpyxl') as book:
        for name in book.sheet_names:
            frame = pd.read_excel(book, sheet_name=name, dtype={'Invoice': str, 'InvoiceNo': str, 'StockCode': str})
            rename = {}
            for target, choices in aliases.items():
                present = [col for col in choices if col in frame]
                if len(present) != 1:
                    raise ValueError(f'{name}: missing or ambiguous {target}: {present}')
                rename[present[0]] = target
            frame = frame.rename(columns=rename)
            frame['stamp'] = pd.to_datetime(frame['stamp'], errors='coerce')
            lo, hi = frame.stamp.min(), frame.stamp.max()
            if pd.isna(lo) or pd.isna(hi):
                raise ValueError(f'{name}: no usable dates')
            ranges.append((lo, hi, name))
            audit.append({'sheet': name, 'rows': len(frame), 'start': str(lo), 'end': str(hi),
                          'duplicate_looking_rows_retained': int(frame.duplicated().sum())})
            # All original fields enter the overlap fingerprint, including price/customer/description.
            frame['_row_hash'] = pd.util.hash_pandas_object(frame, index=False).to_numpy()
            sheets.append(frame[['invoice', 'product', 'stamp', 'quantity', 'country', '_row_hash']])
    overlap_audit = []
    for i, (lo, hi, name) in enumerate(ranges):
        for j in range(i + 1, len(ranges)):
            lo2, hi2, name2 = ranges[j]
            left, right = max(lo, lo2), min(hi, hi2)
            if left <= right:
                a = sheets[i].loc[sheets[i].stamp.between(left, right), '_row_hash'].value_counts().sort_index()
                b = sheets[j].loc[sheets[j].stamp.between(left, right), '_row_hash'].value_counts().sort_index()
                if not a.equals(b):
                    raise ValueError(f'Nonidentical overlap {name}/{name2}: resolve source duplication before analysis.')
                remove = sheets[j].stamp.between(left, right)
                overlap_audit.append({'kept_sheet': name, 'removed_from': name2,
                    'rows_removed': int(remove.sum()), 'start': str(left), 'end': str(right),
                    'evidence': 'Identical full-row hash multisets, including within-sheet multiplicities.'})
                sheets[j] = sheets[j].loc[~remove].copy()
    data = pd.concat(sheets, ignore_index=True)
    data['quantity'] = pd.to_numeric(data.quantity, errors='coerce')
    for col in ['invoice', 'product', 'country']:
        data[col] = data[col].astype('string').str.strip()
    uk = data.country.str.casefold().eq('united kingdom').fillna(False)
    valid = (data.invoice.notna() & data.invoice.ne('') & data['product'].notna()
             & data['product'].ne('') & data.stamp.notna() & np.isfinite(data.quantity)
             & data.quantity.mod(1).eq(0)).fillna(False)
    cancel = data.invoice.str.upper().str.startswith('C', na=False)
    merchandise = ~data['product'].str.upper().isin(PROTOCOL['non_merchandise'])
    # Mutually exclusive, ordered reasons reconcile exactly to the input row count.
    reason = np.select([~uk, ~valid, cancel, data.quantity.le(0), ~merchandise],
                       ['non_UK', 'invalid_required_field', 'cancellation',
                        'nonpositive_quantity', 'non_merchandise'], default='included')
    exclusions = pd.Series(reason).value_counts().rename_axis('reason').to_frame('rows')
    clean = data.loc[reason == 'included'].copy()
    with duckdb.connect() as con:
        con.register('clean', clean)
        daily = con.execute(SQL).df()
    daily['day'] = pd.to_datetime(daily.day)
    if not np.isclose(daily.units.sum(), clean.quantity.sum()):
        raise AssertionError('Unit aggregation failed reconciliation')
    if data.stamp.min().normalize() > pd.Timestamp('2009-12-01') or data.stamp.max().normalize() < pd.Timestamp('2011-12-09'):
        raise ValueError('Workbook coverage does not support the frozen protocol')
    summary = {'source_sha256': digest(source), 'sheets': audit,
               'rows': len(data), 'included_units': float(clean.quantity.sum()),
               'cancellation_rows_UK_including_invalid': int((uk & cancel).sum()),
               'negative_rows_UK_including_cancellations': int((uk & data.quantity.lt(0)).sum()),
               'excluded_non_merchandise_codes': sorted(data.loc[uk & ~merchandise, 'product'].dropna().unique().tolist()),
               'sql': SQL, 'overlap': overlap_audit, 'raw_rows': sum(item['rows'] for item in audit),
               'duplicate_policy': 'Exact matching cross-sheet overlap retained once; within-sheet duplicate-looking lines retained.'}
    return daily, exclusions, summary


def series_for(daily: pd.DataFrame, product: str) -> pd.Series:
    """Fill only after first sale, within the fixed assumed complete recording window."""
    observed = daily.loc[daily['product'].eq(product)].set_index('day').units
    if observed.empty:
        raise ValueError(f'No merchandise sales for {product}')
    index = pd.date_range(observed.index.min(), PROTOCOL['demo_origin'], freq='D')
    return observed.reindex(index, fill_value=0).astype(float).rename(product)


def eligibility(y: pd.Series, origin: pd.Timestamp) -> list[str]:
    """Past-only gates for point forecasts; never inspect outcomes at/after origin."""
    past = y.loc[y.index < origin]
    if past.empty or past.index.min() > origin - pd.Timedelta(weeks=26):
        return ['fewer than 26 complete prior weeks']
    recent = past.reindex(pd.date_range(origin - pd.Timedelta(weeks=26), periods=182), fill_value=0)
    weekly = recent.to_numpy().reshape(26, 7).sum(axis=1)
    reasons = []
    if (weekly > 0).sum() < 13:
        reasons.append('fewer than 13 active weeks in preceding 26')
    if np.all(weekly[-8:] == 0):
        reasons.append('eight trailing zero-sales weeks')
    return reasons


def choose_examples(daily: pd.DataFrame) -> pd.DataFrame:
    """Rank eligible products using initial-block data only; retain top three."""
    start, end = map(pd.Timestamp, PROTOCOL['initial'])
    initial = daily.loc[daily.day.between(start, end)].copy()
    initial['week'] = initial.day - pd.to_timedelta(initial.day.dt.weekday, unit='D')
    totals = initial.groupby(['product', 'week']).units.sum().reset_index()
    ranks = totals.groupby('product').agg(active_weeks=('week', 'size'), initial_units=('units', 'sum'))
    first = daily.groupby('product').day.min()
    # Only earliest sale dates are consulted: future rows cannot change an initial eligible product.
    active_last8 = totals.loc[totals.week >= end - pd.Timedelta(weeks=8) + pd.Timedelta(days=1)].groupby('product').units.sum()
    ranks = ranks.loc[(ranks.active_weeks >= 13) & (first.reindex(ranks.index) <= start)
                      & active_last8.reindex(ranks.index, fill_value=0).gt(0)]
    return ranks.reset_index().sort_values(['active_weeks', 'initial_units', 'product'], ascending=[False, False, True]).head(3)


def forecast(y: pd.Series, origin: pd.Timestamp, model_id: str) -> dict:
    """Fresh expanding fit with fixed optimizer; expose failures and convergence warnings."""
    past = y.loc[(y.index >= pd.Timestamp(PROTOCOL['initial'][0])) & (y.index < origin)]
    record = {'origin': origin, 'cutoff': origin - pd.Timedelta(days=1), 'model': model_id,
              'status': 'failed', 'reason': '', 'warnings': '', 'projected_days': 0,
              'point': np.nan, 'daily': None}
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            if model_id == 'SN7':
                values = past.iloc[-7:].to_numpy()
            else:
                trend, damped, seasonal = MODELS[model_id]
                model = ExponentialSmoothing(past, trend=trend, damped_trend=damped,
                    seasonal=seasonal, seasonal_periods=7 if seasonal else None,
                    initialization_method='estimated', missing='raise', use_boxcox=False)
                fitted = model.fit(optimized=True, method='L-BFGS-B', use_brute=False,
                                   minimize_kwargs={'options': {'maxiter': PROTOCOL['maxiter']}})
                record['warnings'] = ' | '.join(str(w.message) for w in caught)
                if not fitted.mle_retvals.get('success', False):
                    raise RuntimeError(f'optimizer nonconvergence: {fitted.mle_retvals.get("message")}')
                values = np.asarray(fitted.forecast(7))
            if len(values) != 7 or not np.isfinite(values).all():
                raise ValueError('Invalid seven-day forecast')
            record.update(status='ok', projected_days=int((values < 0).sum()),
                          daily=np.maximum(0, values).tolist(), point=float(np.maximum(0, values).sum()))
    except Exception as exc:
        record['reason'] = f'{type(exc).__name__}: {exc}'
    return record


def roll(y: pd.Series, block: str, model_ids: list[str]) -> pd.DataFrame:
    """One nonoverlapping weekly outcome per Monday, retaining eligibility/failure rows."""
    rows = []
    for origin in pd.date_range(*PROTOCOL[block], freq='W-MON'):
        reasons = eligibility(y, origin)
        actual = float(y.reindex(pd.date_range(origin, periods=7)).sum())
        for model_id in model_ids:
            row = (forecast(y, origin, model_id) if not reasons else
                   {'origin': origin, 'model': model_id, 'status': 'ineligible',
                    'reason': '; '.join(reasons), 'point': np.nan, 'daily': None,
                    'cutoff': origin - pd.Timedelta(days=1), 'warnings': '', 'projected_days': 0})
            row.update(block=block, actual=actual)
            row['error'] = actual - row['point']
            rows.append(row)
    return pd.DataFrame(rows)


def select_model(selection: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    """All-fold validation MAE with the frozen deterministic tie order."""
    eligible = selection.loc[selection.status.ne('ineligible')]
    planned = eligible.origin.nunique()
    report = []
    for name in MODELS:
        part = eligible.loc[eligible.model.eq(name)]
        ok = part.loc[part.status.eq('ok')]
        qualified = planned >= 20 and len(ok) == planned
        report.append({'model': name, 'planned': selection.origin.nunique(), 'eligible': planned,
                       'scored': len(ok), 'failed': int(part.status.eq('failed').sum()),
                       'qualified': qualified, 'MAE': float(ok.error.abs().mean()) if qualified else np.nan,
                       'RMSE': float(np.sqrt(np.mean(ok.error**2))) if qualified else np.nan,
                       'reason': '' if qualified else 'Insufficient eligible weeks or incomplete fits'})
    report = pd.DataFrame(report)
    best = report.MAE.min()
    if not np.isfinite(best):
        raise ValueError('No candidate qualifies; inspect fit records')
    winner = report.loc[report.qualified & (report.MAE - best).abs().le(1e-8), 'model'].iloc[0]
    return winner, report


def quantile(values: np.ndarray, p: float) -> float:
    """Smallest value with empirical cumulative probability >= p, preserving duplicates."""
    ordered = np.sort(np.asarray(values))
    if len(ordered) == 0 or not 0 <= p <= 1:
        raise ValueError('Empty support or invalid quantile')
    return float(ordered[max(0, min(len(ordered) - 1, int(np.ceil(p * len(ordered))) - 1))])


def support_at(records: pd.DataFrame, model_id: str, origin: pd.Timestamp, point: float) -> dict:
    """Last 52 model-specific completed errors, transformed to integer weekly demand."""
    bank = records.loc[records.model.eq(model_id) & records.status.eq('ok')
                       & (records.origin + pd.Timedelta(days=7) <= origin)].sort_values('origin').tail(52)
    if len(bank) < 26:
        return {'status': 'unavailable', 'reason': f'Only {len(bank)} prior errors; need 26'}
    unrounded = point + bank.error.to_numpy()
    values = np.maximum(0, np.floor(unrounded + .5)).astype(np.int64)
    assert (bank.origin + pd.Timedelta(days=7) <= origin).all()
    return {'status': 'ok', 'values': values, 'source_origins': bank.origin.tolist(),
            'size': len(values), 'distinct': len(np.unique(values)),
            'clipped_fraction': float((unrounded < 0).mean()), 'mean': float(values.mean()),
            'low80': quantile(values, .1), 'high80': quantile(values, .9),
            'low95': quantile(values, .025), 'high95': quantile(values, .975)}


def crps(values: np.ndarray, actual: float) -> float:
    """Exact empirical CRPS, including all pair terms (no finite-sample correction)."""
    values = np.asarray(values)
    return float(np.abs(values - actual).mean() - np.abs(values[:, None] - values).mean() / 2)


def cost_components(values: np.ndarray, q: int, co: float, cu: float) -> dict:
    """Exact expectations under an equally weighted support; costs are hypothetical £/unit."""
    if not np.isfinite([co, cu]).all() or min(co, cu) <= 0:
        raise ValueError('Costs must be finite and strictly positive')
    leftover = np.maximum(q - np.asarray(values), 0)
    unmet = np.maximum(np.asarray(values) - q, 0)
    cost = co * leftover + cu * unmet
    if not np.isfinite(cost).all():
        raise ValueError('Cost arithmetic overflow')
    return {'cost': float(cost.mean()), 'leftover': float(leftover.mean()), 'unmet': float(unmet.mean())}


def optimize(values: np.ndarray, co: float, cu: float) -> tuple[int, float]:
    """Exact integer newsvendor minimizer, using a stable critical ratio."""
    cost_components(values, 0, co, cu)
    scale = max(co, cu)
    alpha = (cu / scale) / (co / scale + cu / scale)
    return int(quantile(values, alpha)), alpha


def distribution_report(records: pd.DataFrame, block: str, model_ids: list[str]) -> tuple[pd.DataFrame, dict]:
    """Score distributions only on common supported weeks; retain all failure records separately."""
    rows, supports = [], {}
    target = records.loc[records.block.eq(block) & records.model.isin(model_ids) & records.status.eq('ok')]
    for row in target.itertuples():
        support = support_at(records, row.model, row.origin, row.point)
        if support['status'] != 'ok':
            continue
        supports[(row.model, row.origin)] = support
        rows.append({'model': row.model, 'origin': row.origin, 'actual': row.actual, 'point': row.point,
                     'error': row.error, 'CRPS': crps(support['values'], row.actual),
                     'coverage80': support['low80'] <= row.actual <= support['high80'],
                     'coverage95': support['low95'] <= row.actual <= support['high95'],
                     'width80': support['high80'] - support['low80'],
                     'width95': support['high95'] - support['low95'],
                     'support_size': support['size'], 'clipped_fraction': support['clipped_fraction']})
    detail = pd.DataFrame(rows)
    if detail.empty:
        return detail, supports
    common = set.intersection(*(set(detail.loc[detail.model.eq(name), 'origin']) for name in model_ids))
    return detail.loc[detail.origin.isin(common)].copy(), supports


def summarize(detail: pd.DataFrame) -> pd.DataFrame:
    """Equal-week-weight accuracy and distribution metrics; empty is explicitly unavailable."""
    if detail.empty:
        return pd.DataFrame([{'status': 'unavailable: no common scored weeks'}])
    rows = []
    for name, part in detail.groupby('model', sort=False):
        rows.append({'model': name, 'weeks': len(part), 'start': str(part.origin.min().date()),
                     'end': str(part.origin.max().date()), 'MAE': part.error.abs().mean(),
                     'RMSE': np.sqrt(np.mean(part.error**2)),
                     **{col: part[col].mean() for col in ['CRPS', 'coverage80', 'coverage95', 'width80', 'width95']}})
    return pd.DataFrame(rows)


def replay(y: pd.Series, records: pd.DataFrame, supports: dict, winner: str,
           co: float = 1., cu: float = 3.) -> pd.DataFrame:
    """Historical paired policy simulation; quantities precede the shared outcome."""
    rows = []
    for record in records.loc[records.block.eq('test') & records.model.eq(winner)].itertuples():
        support = supports.get((winner, record.origin))
        if record.status != 'ok' or support is None:
            rows.append({'origin': record.origin, 'status': 'withheld', 'reason': 'Forecast/distribution unavailable'})
            continue
        values = support['values']
        q, alpha = optimize(values, co, cu)
        past8 = y.reindex(pd.date_range(record.origin - pd.Timedelta(weeks=8), periods=56))
        assert past8.index.max() < record.origin and past8.notna().all()
        qb = int(np.floor(past8.sum() / 8 + .5))
        opt, bench = cost_components([record.actual], q, co, cu), cost_components([record.actual], qb, co, cu)
        expected = cost_components(values, q, co, cu)
        rows.append({'origin': record.origin, 'status': 'ok', 'q_exact': q, 'q_benchmark': qb,
                     'actual_sales_proxy': record.actual, 'alpha': alpha,
                     'support_size': support['size'], 'tail_warning': alpha <= 1/len(values) or alpha >= 1-1/len(values) or q in [values.min(), values.max()],
                     **{f'optimized_{k}': v for k, v in opt.items()},
                     **{f'benchmark_{k}': v for k, v in bench.items()},
                     'expected_optimized_cost': expected['cost'],
                     'paired_difference': bench['cost'] - opt['cost']})
    return pd.DataFrame(rows)


def monitor(records: pd.DataFrame, winner: str) -> tuple[pd.DataFrame, dict]:
    """Fixed pre-test centered EWMA reference; update only completed test-week errors."""
    part = records.loc[records.model.eq(winner) & records.status.eq('ok')].sort_values('origin')
    reference = part.loc[part.block.isin(['calibration', 'selection'])]
    if len(reference) < 26:
        return pd.DataFrame(), {'status': 'unavailable: fewer than 26 reference errors'}
    mean = reference.error.mean()
    state, states = 0., []
    for error in reference.error:
        state = .2 * (error - mean) + .8 * state
        states.append(state)
    threshold = quantile(np.abs(states), .95)
    rows = []
    for row in part.loc[part.block.eq('test')].itertuples():
        state = .2 * (row.error - mean) + .8 * state
        rows.append({'origin': row.origin, 'available_on': row.origin + pd.Timedelta(days=7),
                     'error': row.error, 'ewma': state, 'alert': abs(state) > threshold})
    return pd.DataFrame(rows), {'mu_ref': float(mean), 'H': threshold, 'lambda': .2,
                               'reference_n': len(reference), 'degenerate': threshold == 0}


def monte_carlo(values: np.ndarray, q: int, qb: int, co: float, cu: float,
                seed: int = 615, repetitions: int = 100) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Paired nested-size MC and sampled-objective optimization against exact references."""
    exact = {'optimized': cost_components(values, q, co, cu), 'benchmark': cost_components(values, qb, co, cu)}
    exact_delta = exact['benchmark']['cost'] - exact['optimized']['cost']
    candidates = np.unique(np.r_[0, values])
    estimates, optima = [], []
    for rep, child in enumerate(np.random.SeedSequence(seed).spawn(repetitions)):
        rng = np.random.Generator(np.random.PCG64(child))
        draws = rng.choice(values, size=10000, replace=True)
        for size in [100, 1000, 10000]:
            start = perf_counter()
            sample = draws[:size]
            costs = {}
            for policy, quantity in [('optimized', q), ('benchmark', qb)]:
                left, unmet = np.maximum(quantity - sample, 0), np.maximum(sample - quantity, 0)
                costs[policy] = co * left + cu * unmet
                for metric, array in [('cost', costs[policy]), ('leftover', left), ('unmet', unmet)]:
                    reference = exact[policy][metric]
                    estimates.append({'repetition': rep, 'B': size, 'policy': policy, 'metric': metric,
                        'estimate': array.mean(), 'MC_SE': array.std(ddof=1)/np.sqrt(size),
                        'exact': reference, 'error': array.mean()-reference,
                        'abs_error': abs(array.mean()-reference), 'spawn_key': list(child.spawn_key)})
            delta = costs['benchmark'] - costs['optimized']
            estimates.append({'repetition': rep, 'B': size, 'policy': 'paired_difference', 'metric': 'cost',
                'estimate': delta.mean(), 'MC_SE': delta.std(ddof=1)/np.sqrt(size),
                'exact': exact_delta, 'error': delta.mean()-exact_delta,
                'abs_error': abs(delta.mean()-exact_delta), 'spawn_key': list(child.spawn_key)})
            objectives = np.array([cost_components(sample, int(c), co, cu)['cost'] for c in candidates])
            minimum = objectives.min()
            qmc = int(candidates[np.flatnonzero(objectives <= minimum + 1e-10*max(1, abs(minimum)))[0]])
            exact_cost = cost_components(values, qmc, co, cu)['cost']
            optima.append({'repetition': rep, 'B': size, 'q_MC': qmc, 'sample_objective': float(objectives[candidates == qmc][0]),
                           'exact_cost_q_MC': exact_cost, 'regret': exact_cost-exact['optimized']['cost'],
                           'objective_count': len(candidates), 'runtime_seconds': perf_counter()-start})
    return pd.DataFrame(estimates), pd.DataFrame(optima)

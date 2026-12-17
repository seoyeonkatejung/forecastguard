"""Freeze chronological protocols from coverage alone, before looking at accuracy."""
from __future__ import annotations
import math
import pandas as pd
from .common import hash_object

CANDIDATES = ['SN7','ES_N_N','ES_A_N','ES_Ad_N','ES_N_A7','ES_A_A7','ES_Ad_A7','SARIMA']
MODEL_LABELS = {'SN7':'Seasonal naive', 'ES_N_N':'Level only', 'ES_A_N':'Additive trend',
    'ES_Ad_N':'Damped trend', 'ES_N_A7':'Level + weekly seasonality',
    'ES_A_A7':'Trend + weekly seasonality', 'ES_Ad_A7':'Damped trend + weekly seasonality',
    'SARIMA':'SARIMA (1,0,1) × (1,0,0,7)'}


def make_protocol(metadata: dict) -> dict:
    """Use point-only short mode at 13–51 weeks; retain full evaluation at 52+ weeks."""
    start, end = pd.Timestamp(metadata['coverage_start']), pd.Timestamp(metadata['coverage_end'])
    first = start + pd.Timedelta(days=(-start.weekday()) % 7)
    last_sunday = end - pd.Timedelta(days=(end.weekday() + 1) % 7)
    total = max(0, (last_sunday - first).days // 7 + 1)
    if total < 13:
        raise ValueError(f'Only {total} complete Monday–Sunday weeks. Point forecasting needs at least 13; full evaluation needs 52. History remains available.')
    if total < 52:
        origin = first + pd.Timedelta(weeks=total)
        initial_end = first + pd.Timedelta(weeks=13) - pd.Timedelta(days=1)
        blocks = {'initial': [str(first.date()), str(initial_end.date())]}
        preview_weeks = min(8, total - 13)
        if preview_weeks:
            blocks['preview'] = [str((origin - pd.Timedelta(weeks=preview_weeks)).date()),
                                 str((origin - pd.Timedelta(days=1)).date())]
        result = {'version':4, 'profile':'short', 'blocks':blocks, 'complete_weeks':total,
            'history_weeks':13, 'active_weeks':7, 'demo_origin':str(origin.date()),
            'candidates':['SN7'], 'model_policy':'Prespecified seasonal-naive baseline; no model search',
            'preview_max_weeks':8, 'preview_planned_weeks':preview_weeks,
            'uncertainty_policy':'withheld_short_history', 'inventory_supported':False,
            'note':'Short-history point forecast only. No model selection or independent test set. '
                   'At exactly 13 weeks there are no prior 13-week-trained forecast checks; at 14–51 '
                   'weeks, at most eight descriptive rolling checks are shown. Prediction intervals, '
                   'predictive distributions, inventory optimization, Monte Carlo and EWMA are withheld. '
                   'The full workflow needs at least 52 complete weeks.'}
        result['hash'] = hash_object(result)
        return result
    size = 26 if total >= 104 else total // 4
    initial = total - 3 * size
    # Long datasets keep all earlier observations for initial fitting; later three blocks stay 26 weeks.
    lengths = [initial, size, size, size]
    blocks = {}
    cursor = first
    for name, weeks in zip(['initial','calibration','selection','test'], lengths):
        finish = cursor + pd.Timedelta(weeks=weeks) - pd.Timedelta(days=1)
        blocks[name] = [str(cursor.date()), str(finish.date())]
        cursor = finish + pd.Timedelta(days=1)
    compact = size < 26
    result = {'version':3, 'profile':'compact' if compact else 'standard', 'blocks':blocks,
        'history_weeks': min(initial, 26), 'active_weeks': math.ceil(min(initial,26)/2),
        'error_min':13 if compact else 26, 'error_max':52,
        'minimum_selection_weeks':10 if compact else 20, 'demo_origin':str(cursor.date()),
        'candidates':CANDIDATES, 'tie_atol':1e-8, 'sarima_order':[1,0,1],
        'sarima_seasonal_order':[1,0,0,7], 'sarima_maxiter':200,
        'optimizer_preference':['lbfgs','powell','nm'], 'optimizer_policy':'past-only convergence and likelihood pilot; fixed before calibration',
        'ES_optimizer':'L-BFGS-B', 'ES_maxiter':1000,
        'metrics':{'primary':'weekly MAE','secondary':['RMSE','CRPS','coverage80','coverage95','width80','width95']},
        'weights':'equal complete weeks', 'rounding':'floor(x+0.5), clipped at zero', 'ewma_lambda':0.2,
        'note': ('Exploratory short-history protocol: 13-error minimum, coarse tails, approximately 13 held-out weeks. Does not satisfy the original 104-week evidence target.'
                 if compact else 'Standard protocol: at least 26 weeks per block and 26 completed errors.')}
    result['hash'] = hash_object(result)
    return result


def eligibility(y: pd.Series, origin: pd.Timestamp, protocol: dict) -> list[str]:
    """Use only history observable before this decision's Monday."""
    weeks = protocol['history_weeks']
    past = y.loc[y.index < origin]
    if past.empty or past.index.min() > origin - pd.Timedelta(weeks=weeks):
        return [f'Need {weeks} complete prior weeks after first sale']
    recent = past.reindex(pd.date_range(origin-pd.Timedelta(weeks=weeks), periods=weeks*7))
    if recent.isna().any():
        return ['Incomplete historical daily series']
    totals = recent.to_numpy().reshape(weeks,7).sum(axis=1)
    reasons = []
    if (totals > 0).sum() < protocol['active_weeks']:
        reasons.append(f'Need {protocol["active_weeks"]} active weeks in preceding {weeks}')
    if (totals[-8:] == 0).all():
        reasons.append('Eight trailing zero-sales weeks')
    return reasons


def series_for(daily: pd.DataFrame, product: str, protocol: dict) -> pd.Series:
    """Zero-fill after first qualifying sale, never before it or beyond dataset coverage."""
    part = daily.loc[daily['product'].eq(product)].set_index('day').units
    if part.empty:
        raise ValueError('No positive merchandise sales for this product; history only.')
    index = pd.date_range(part.index.min(), pd.Timestamp(protocol['demo_origin'])-pd.Timedelta(days=1))
    return part.reindex(index,fill_value=0).astype(float).rename(product)


def examples(daily: pd.DataFrame, protocol: dict) -> list[str]:
    """Pick three examples by active initial weeks, units, code; never by test accuracy."""
    begin,end = map(pd.Timestamp, protocol['blocks']['initial'])
    part = daily.loc[daily.day.between(begin,end)].copy()
    part['week'] = part.day - pd.to_timedelta(part.day.dt.day_of_week,unit='D')
    grouped = part.groupby(['product','week']).units.sum().reset_index()
    ranks = grouped.groupby('product').agg(active=('week','size'),units=('units','sum')).reset_index()
    ranks = ranks.sort_values(['active','units','product'],ascending=[False,False,True])
    origin = pd.Timestamp(protocol['demo_origin'] if protocol['profile']=='short' else protocol['blocks']['calibration'][0])
    choices=[]
    for product in ranks['product']:
        y=series_for(daily,product,protocol)
        if not eligibility(y,origin,protocol):
            choices.append(str(product))
        if len(choices)==3:
            break
    return choices

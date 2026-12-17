"""Conservative next-week forecasts when a full evaluation split is unavailable."""
from __future__ import annotations
from time import perf_counter
import numpy as np
import pandas as pd
from .common import plain
from .forecasting import forecast, roll
from .protocol import eligibility

UNAVAILABLE = ('Short-history mode has no independent calibration/selection/test design. '
               'Prediction intervals and a validated demand distribution are unavailable; '
               'cost-based inventory recommendations and Monte Carlo are withheld.')


def analyze_short(y: pd.Series, result: dict, progress=None) -> dict:
    """Repeat last week's days; never choose a model from tiny or nonexistent backtests."""
    started=perf_counter()
    protocol=result['protocol']
    origin=pd.Timestamp(protocol['demo_origin'])
    result.update(mode='short_history',winner=None,baseline='SN7',solver=None,
        model_basis='Prespecified seasonal-naive baseline; not a validation-selected winner',
        selection_report=[],optimizer_report=[],point_metrics=[],distribution_metrics=[],supports={},
        uncertainty={'status':'unavailable','reason':UNAVAILABLE,'size':0},
        monitor={'status':'unavailable','reason':'No independent pre-test EWMA reference in short-history mode','records':[]},
        monitoring=[])
    reasons=eligibility(y,origin,protocol)
    if reasons:
        result.update(status='unavailable',reason='Short-history forecast unavailable: '+'; '.join(reasons))
        return plain(result)
    records=roll(y,'preview',['SN7'],protocol,None,progress) if 'preview' in protocol['blocks'] else []
    successful=[r for r in records if r['status']=='ok']
    errors=np.array([r['error'] for r in successful])
    preview={'model':'SN7','planned_weeks':len(records),'scored_weeks':len(successful),
        'failed_weeks':sum(r['status']=='failed' for r in records),
        'ineligible_weeks':sum(r['status']=='ineligible' for r in records),
        'MAE':float(np.abs(errors).mean()) if len(errors) else None,
        'RMSE':float(np.sqrt(np.mean(errors**2))) if len(errors) else None,
        'start':successful[0]['origin'] if successful else None,
        'end':successful[-1]['origin'] if successful else None,
        'interpretation':'Descriptive rolling forecast checks only; no model selection or independent final test',
        'reason':'' if successful else 'No completed eligible rolling checks; exactly 13 weeks supplies fitting history only'}
    next_forecast=forecast(y,origin,'SN7',protocol,None)
    result.update(status='complete' if next_forecast['status']=='ok' else 'unavailable',
        reason=next_forecast.get('reason',''),records=records,preview_metrics=preview,
        next_forecast=next_forecast,runtime_seconds=perf_counter()-started)
    return plain(result)

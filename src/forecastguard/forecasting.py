"""Bounded SARIMA solver diagnostics and eight-candidate past-only forecasts."""
from __future__ import annotations
import warnings
from time import perf_counter
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from .protocol import eligibility

ES = {'ES_N_N':(None,False,None),'ES_A_N':('add',False,None),'ES_Ad_N':('add',True,None),
      'ES_N_A7':(None,False,'add'),'ES_A_A7':('add',False,'add'),'ES_Ad_A7':('add',True,'add')}


def fit_sarima(past: pd.Series, method: str, protocol: dict):
    """Fit a fixed SARIMA structure on scaled data with one of the supported solvers."""
    scale=max(float(past.std()),1.)
    model=SARIMAX(past/scale,order=tuple(protocol['sarima_order']),
        seasonal_order=tuple(protocol['sarima_seasonal_order']),trend='c',
        enforce_stationarity=True,enforce_invertibility=True,missing='raise')
    result=model.fit(method=method,maxiter=protocol['sarima_maxiter'],disp=False,cov_type='none')
    return result,scale


def optimizer_pilot(y: pd.Series, protocol: dict) -> tuple[str | None,list[dict]]:
    """Select SARIMA's solver before calibration, using initial-training data only."""
    start,end=map(pd.Timestamp,protocol['blocks']['initial'])
    past=y.loc[start:end]
    rows=[]
    for method in protocol['optimizer_preference']:
        t=perf_counter()
        row={'optimizer':method,'converged':False,'negative_loglikelihood':None,'reason':'','warnings':'',
             'training_start':str(past.index.min().date()),'training_cutoff':str(end.date())}
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                fit,scale=fit_sarima(past,method,protocol)
                values=np.asarray(fit.forecast(7))*scale
            row['warnings']=' | '.join(str(w.message) for w in caught)
            row['converged']=bool(fit.mle_retvals.get('converged',False) and np.isfinite(values).all() and np.isfinite(fit.llf))
            row['negative_loglikelihood']=float(-fit.llf) if np.isfinite(fit.llf) else None
            row['reason']='' if row['converged'] else 'Convergence or finite-forecast check failed'
        except Exception as exc:
            row['reason']=str(exc)
        row['seconds']=perf_counter()-t
        rows.append(row)
    valid=[r for r in rows if r['converged']]
    if not valid:
        return None,rows
    best=min(r['negative_loglikelihood'] for r in valid)
    # Fixed, scale-aware objective tolerance; runtime is recorded, never an unstable tie-breaker.
    tolerance=1e-4*max(1.,abs(best))
    selected=next(r['optimizer'] for r in valid if r['negative_loglikelihood']<=best+tolerance)
    for row in rows:
        row['selected']=row['optimizer']==selected
    return selected,rows


def forecast(y: pd.Series, origin: pd.Timestamp, model_id: str, protocol: dict, solver: str | None) -> dict:
    """Fresh model object per origin; fixed solver policy; failures never become zeros."""
    past=y.loc[(y.index>=pd.Timestamp(protocol['blocks']['initial'][0])) & (y.index<origin)]
    row={'origin':str(origin.date()),'cutoff':str((origin-pd.Timedelta(days=1)).date()),'model':model_id,
         'status':'failed','reason':'','warnings':'','point':None,'daily':None,'projected_days':0,
         'optimizer':solver if model_id=='SARIMA' else 'L-BFGS-B' if model_id in ES else 'none'}
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            if model_id=='SN7':
                values=past.iloc[-7:].to_numpy()
            elif model_id=='SARIMA':
                if solver is None:
                    raise ValueError('No SARIMA optimizer passed initial-training checks')
                fit,scale=fit_sarima(past,solver,protocol)
                if not fit.mle_retvals.get('converged',False):
                    raise ValueError('SARIMA optimizer did not converge; no silent solver switch')
                values=np.asarray(fit.forecast(7))*scale
            else:
                trend,damped,seasonal=ES[model_id]
                fit=ExponentialSmoothing(past,trend=trend,damped_trend=damped,seasonal=seasonal,
                    seasonal_periods=7 if seasonal else None,initialization_method='estimated',missing='raise',use_boxcox=False).fit(
                    optimized=True,method='L-BFGS-B',use_brute=False,minimize_kwargs={'options':{'maxiter':protocol['ES_maxiter']}})
                if not fit.mle_retvals.get('success',False):
                    raise ValueError('Exponential-smoothing optimizer did not converge')
                values=np.asarray(fit.forecast(7))
            row['warnings']=' | '.join(str(w.message) for w in caught)
            if len(values)!=7 or not np.isfinite(values).all():
                raise ValueError('Forecast must contain seven finite values')
            row.update(status='ok',point=float(np.maximum(0,values).sum()),daily=np.maximum(0,values).tolist(),
                       projected_days=int((values<0).sum()))
    except Exception as exc:
        row['reason']=f'{type(exc).__name__}: {exc}'
    return row


def roll(y: pd.Series, block: str, models: list[str], protocol: dict, solver: str | None, progress=None) -> list[dict]:
    """Retain every planned origin/candidate, including ineligibility and fit failure."""
    rows=[]
    origins=pd.date_range(*protocol['blocks'][block],freq='W-MON')
    for i,origin in enumerate(origins):
        reasons=eligibility(y,origin,protocol)
        actual_values=y.reindex(pd.date_range(origin,periods=7))
        if actual_values.isna().any():
            raise ValueError('Incomplete target week must not be scored')
        actual=float(actual_values.sum())
        for model in models:
            row=(forecast(y,origin,model,protocol,solver) if not reasons else
                 {'origin':str(origin.date()),'cutoff':str((origin-pd.Timedelta(days=1)).date()),'model':model,
                  'status':'ineligible','reason':'; '.join(reasons),'warnings':'','point':None,'daily':None,'projected_days':0,'optimizer':solver})
            row.update(block=block,actual=actual,error=actual-row['point'] if row['point'] is not None else None)
            rows.append(row)
        if progress:
            progress(block,i+1,len(origins))
    return rows

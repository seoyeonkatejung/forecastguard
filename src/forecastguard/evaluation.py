"""Honest common-week scoring, empirical uncertainty, inventory replay and EWMA."""
from __future__ import annotations
import numpy as np
import pandas as pd
from .numerics import quantile, crps, optimize, cost_components


def select_model(records: list[dict], protocol: dict) -> tuple[str | None,list[dict]]:
    """Disqualify incomplete candidates; preserve the predetermined tie order."""
    eligible=[r for r in records if r['block']=='selection' and r['status']!='ineligible']
    origins=sorted(set(r['origin'] for r in eligible))
    report=[]
    for name in protocol['candidates']:
        part=[r for r in eligible if r['model']==name]
        good=[r for r in part if r['status']=='ok']
        qualified=len(origins)>=protocol['minimum_selection_weeks'] and len(good)==len(origins)
        errors=np.array([r['error'] for r in good])
        report.append({'model':name,'eligible_weeks':len(origins),'scored_weeks':len(good),
            'failed_weeks':sum(r['status']=='failed' for r in part),'qualified':qualified,
            'MAE':float(np.abs(errors).mean()) if qualified else None,
            'RMSE':float(np.sqrt(np.mean(errors**2))) if qualified else None,
            'reason':'' if qualified else 'Insufficient eligible weeks or at least one failed fit'})
    valid=[r for r in report if r['qualified']]
    if not valid:
        return None,report
    best=min(r['MAE'] for r in valid)
    return next(r['model'] for r in valid if abs(r['MAE']-best)<=protocol['tie_atol']),report


def support_at(records: list[dict], model: str, origin: str, point: float, protocol: dict) -> dict:
    """Nonnegative integer support from the latest completed same-model weekly errors."""
    if protocol.get('uncertainty_policy')=='withheld_short_history':
        return {'status':'unavailable','reason':'Short-history mode has no validated demand distribution; intervals and inventory recommendations are withheld','size':0}
    cutoff=pd.Timestamp(origin)
    bank=sorted([r for r in records if r['model']==model and r['status']=='ok'
        and r.get('error') is not None and pd.Timestamp(r['origin'])+pd.Timedelta(days=7)<=cutoff],key=lambda r:r['origin'])[-protocol['error_max']:]
    if len(bank)<protocol['error_min']:
        return {'status':'unavailable','reason':f'{len(bank)} completed errors; need {protocol["error_min"]}','size':len(bank)}
    shifted=point+np.array([r['error'] for r in bank])
    values=np.maximum(0,np.floor(shifted+.5)).astype(np.int64)
    return {'status':'ok','values':values.tolist(),'source_origins':[r['origin'] for r in bank],
        'size':len(values),'distinct':len(np.unique(values)),'mean':float(values.mean()),
        'clipped_fraction':float((shifted<0).mean()),'quantile_resolution':1/len(values),
        'low80':quantile(values,.1),'high80':quantile(values,.9),
        'low95':quantile(values,.025),'high95':quantile(values,.975)}


def score_block(records: list[dict], block: str, models: list[str], protocol: dict) -> dict:
    """Point and distribution scores use their respective explicitly common dates."""
    subsets={m:{r['origin']:r for r in records if r['block']==block and r['model']==m and r['status']=='ok'} for m in models}
    common=sorted(set.intersection(*(set(s) for s in subsets.values())))
    points=[]
    distributions=[]
    supports={}
    details=[]
    for name in models:
        for origin,row in subsets[name].items():
            support=support_at(records,name,origin,row['point'],protocol)
            if support['status']=='ok':
                supports[f'{name}|{origin}']=support
    common_dist=[o for o in common if all(f'{name}|{o}' in supports for name in models)]
    for name in models:
        part=[subsets[name][o] for o in common]
        errors=np.array([r['error'] for r in part])
        planned=[r for r in records if r['block']==block and r['model']==name]
        points.append({'model':name,'planned_weeks':len(planned),
            'eligible_weeks':sum(r['status']!='ineligible' for r in planned),'scored_weeks':len(part),
            'failed_weeks':sum(r['status']=='failed' for r in planned),'start':common[0] if common else None,
            'end':common[-1] if common else None,'MAE':float(np.abs(errors).mean()) if len(errors) else None,
            'RMSE':float(np.sqrt(np.mean(errors**2))) if len(errors) else None,
            'reason':'' if common else 'No common successful forecast weeks'})
        scored=[]
        for origin in common_dist:
            row=subsets[name][origin]
            s=supports[f'{name}|{origin}']
            item={'model':name,'origin':origin,'CRPS':crps(np.asarray(s['values']),row['actual']),
                'coverage80':s['low80']<=row['actual']<=s['high80'],
                'coverage95':s['low95']<=row['actual']<=s['high95'],
                'width80':s['high80']-s['low80'],'width95':s['high95']-s['low95']}
            scored.append(item)
            details.append(item)
        distributions.append({'model':name,'scored_weeks':len(scored),
            **{key:float(np.mean([r[key] for r in scored])) if scored else None
               for key in ['CRPS','coverage80','coverage95','width80','width95']},
            'reason':'' if scored else 'Insufficient common supported weekly errors'})
    return {'point_metrics':points,'distribution_metrics':distributions,'supports':supports,'distribution_detail':details}


def benchmark(y: pd.Series,origin: str) -> int:
    """Half-up rounded eight-prior-week mean, excluding this target week's sales."""
    date=pd.Timestamp(origin)
    values=y.reindex(pd.date_range(date-pd.Timedelta(weeks=8),periods=56))
    if values.isna().any():
        raise ValueError('Benchmark needs eight complete earlier weeks')
    return int(np.floor(values.sum()/8+.5))


def decision(support: dict,qb: int,co: float,cu: float) -> dict:
    """Exact primary inventory decision and its finite-support expectations."""
    if support['status']!='ok':
        raise ValueError(support['reason'])
    values=np.array(support['values'])
    q,alpha=optimize(values,co,cu)
    return {'q_exact':q,'q_benchmark':qb,'alpha':alpha,
        'optimized':cost_components(values,q,co,cu),'benchmark':cost_components(values,qb,co,cu),
        'tail_warning':bool(alpha<=1/len(values) or alpha>=1-1/len(values) or q in [values.min(),values.max()])}


def replay(result: dict, y: pd.Series, co: float, cu: float) -> list[dict]:
    """Both policies use the same held-out sales; preserve all withheld weeks."""
    rows=[]
    for row in result['records']:
        if row['block']!='test' or row['model']!=result['winner']:
            continue
        s=result['supports'].get(f'{row["model"]}|{row["origin"]}')
        if row['status']!='ok' or s is None:
            rows.append({'origin':row['origin'],'status':'withheld','reason':'Forecast/distribution unsupported'})
            continue
        d=decision(s,benchmark(y,row['origin']),co,cu)
        opt=cost_components([row['actual']],d['q_exact'],co,cu)
        bench=cost_components([row['actual']],d['q_benchmark'],co,cu)
        rows.append({'origin':row['origin'],'status':'ok','q_exact':d['q_exact'],'q_benchmark':d['q_benchmark'],
            'actual_sales_proxy':row['actual'],'optimized_cost':opt['cost'],'benchmark_cost':bench['cost'],
            'optimized_leftover':opt['leftover'],'benchmark_leftover':bench['leftover'],
            'optimized_unmet':opt['unmet'],'benchmark_unmet':bench['unmet'],
            'paired_difference':bench['cost']-opt['cost'],'expected_optimized_cost':d['optimized']['cost']})
    return rows


def monitor(records: list[dict],winner: str,protocol: dict) -> dict:
    """Frozen pre-test EWMA reference; completed test errors update it chronologically."""
    part=sorted([r for r in records if r['model']==winner and r['status']=='ok'],key=lambda r:r['origin'])
    reference=[r for r in part if r['block'] in ['calibration','selection']]
    if len(reference)<protocol['error_min']:
        return {'status':'unavailable','reason':'Insufficient pre-test reference errors','records':[]}
    mean=float(np.mean([r['error'] for r in reference]))
    state=0.
    states=[]
    for row in reference:
        state=.2*(row['error']-mean)+.8*state
        states.append(state)
    threshold=quantile(np.abs(states),.95)
    rows=[]
    for row in part:
        if row['block']=='test':
            state=.2*(row['error']-mean)+.8*state
            rows.append({'origin':row['origin'],'available_on':str((pd.Timestamp(row['origin'])+pd.Timedelta(days=7)).date()),
                'error':row['error'],'ewma':state,'alert':abs(state)>threshold})
    return {'status':'ok','mu_ref':mean,'H':threshold,'lambda':.2,'reference_n':len(reference),
        'degenerate':threshold==0,'records':rows}

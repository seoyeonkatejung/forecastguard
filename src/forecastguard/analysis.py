"""Shared CLI/UI analysis pipeline, with a freeze before final testing."""
from __future__ import annotations
from time import perf_counter
import numpy as np
import pandas as pd
from .common import environment, hash_object, implementation_hash, now, plain
from .data import PreparedData
from .evaluation import select_model, score_block, support_at, benchmark, monitor
from .forecasting import optimizer_pilot, roll, forecast
from .protocol import make_protocol, series_for, eligibility
from .workspace import Workspace
from .short_history import analyze_short


def analysis_key(data: PreparedData, product: str, protocol: dict) -> str:
    """No costs or experiment seeds enter the forecast cache identity."""
    return hash_object({'snapshot':data.metadata['snapshot_id'],'product':product,
        'protocol':protocol,'implementation':implementation_hash()})


def analyze(data: PreparedData, workspace: Workspace, product: str, progress=None, force: bool=False) -> tuple[dict,bool]:
    """Fit eight candidates, freeze validation choice, then walk forward on held-out weeks."""
    protocol=make_protocol(data.metadata)
    key=analysis_key(data,product,protocol)
    if not force:
        cached=workspace.load_result(key)
        if cached is not None:
            return cached,True
    started=perf_counter()
    result={'status':'unavailable','cache_key':key,'snapshot_id':data.metadata['snapshot_id'],
        'product':product,'protocol':protocol,'provenance':data.metadata,
        'environment':environment(),'implementation_hash':implementation_hash(),'created':now(),
        'winner':None,'records':[],'supports':{},'selection_report':[],'optimizer_report':[]}
    y=series_for(data.daily,product,protocol)
    if protocol['profile']=='short':
        result=analyze_short(y,result,progress)
        workspace.save_result(key,result)
        return result,False
    reasons=eligibility(y,pd.Timestamp(protocol['blocks']['calibration'][0]),protocol)
    if reasons:
        result['reason']='Cannot complete this fixed protocol: '+'; '.join(reasons)
        workspace.save_result(key,result)
        return result,False
    solver,pilot=optimizer_pilot(y,protocol)
    result.update(solver=solver,optimizer_report=pilot)
    records=[]
    for block in ['calibration','selection']:
        records+=roll(y,block,protocol['candidates'],protocol,solver,progress)
    winner,report=select_model(records,protocol)
    result.update(records=records,winner=winner,selection_report=report)
    if winner is None:
        result['reason']='No candidate has enough successful selection weeks. Inspect failure records.'
        workspace.save_result(key,result)
        return plain(result),False
    frozen={'winner':winner,'solver':solver,'protocol':protocol,'selection_report':report,
        'optimizer_report':pilot,'selection_cutoff':protocol['blocks']['selection'][1],
        'before_test_origin':protocol['blocks']['test'][0]}
    workspace.freeze(key,frozen)
    # Requested SARIMA also receives a declared test comparison even if validation selects another model.
    test_models=list(dict.fromkeys([winner,'SN7','SARIMA']))
    records+=roll(y,'test',test_models,protocol,solver,progress)
    main_models=list(dict.fromkeys([winner,'SN7']))
    scores=score_block(records,'test',main_models,protocol)
    sarima_scores=score_block(records,'test',['SARIMA'],protocol)
    validation_scores=score_block(records,'selection',protocol['candidates'],protocol)
    # Store support for SARIMA too, but do not narrow main winner-vs-baseline dates by its failures.
    supports={**scores['supports'],**sarima_scores['supports']}
    origin=protocol['demo_origin']
    next_forecast=None
    if not eligibility(y,pd.Timestamp(origin),protocol):
        next_forecast=forecast(y,pd.Timestamp(origin),winner,protocol,solver)
        if next_forecast['status']=='ok':
            supports[f'{winner}|{origin}']=support_at(records,winner,origin,next_forecast['point'],protocol)
    result.update(status='complete',reason='',frozen_selection=frozen,records=records,
        point_metrics=scores['point_metrics'],distribution_metrics=scores['distribution_metrics'],
        validation_distribution_metrics=validation_scores['distribution_metrics'],
        distribution_detail=scores['distribution_detail'],sarima_test_metrics=sarima_scores['point_metrics'],
        sarima_distribution_metrics=sarima_scores['distribution_metrics'],supports=supports,
        next_forecast=next_forecast,monitor=monitor(records,winner,protocol),
        runtime_seconds=perf_counter()-started)
    result['monitoring']=result['monitor']['records']
    result=plain(result)
    workspace.save_result(key,result)
    return result,False


def origin_view(result: dict,y: pd.Series,origin: str) -> dict:
    """Recover only the selected origin's forecast/support, never a later error bank."""
    if result['status']!='complete':
        return {'status':'unavailable','reason':result.get('reason','Analysis incomplete')}
    if result['protocol']['profile']=='short':
        row=result.get('next_forecast')
        if origin!=result['protocol']['demo_origin'] or row is None or row['status']!='ok':
            return {'status':'unavailable','reason':'Only the next complete week is available in short-history mode'}
        return {'status':'ok','forecast':row,'support':result['uncertainty'],
                'benchmark':None,'historical':False}
    if origin<result['protocol']['blocks']['test'][0]:
        return {'status':'unavailable','reason':'Selected-model decisions begin only after selection completes'}
    records=[r for r in result['records'] if r['model']==result['winner'] and r['origin']==origin and r['block']=='test']
    row=records[0] if records else result.get('next_forecast') if origin==result['protocol']['demo_origin'] else None
    if row is None or row['status']!='ok':
        return {'status':'unavailable','reason':row.get('reason','No supported forecast') if row else 'Origin not evaluated'}
    support=result['supports'].get(f'{result["winner"]}|{origin}',{'status':'unavailable','reason':'Too few completed forecast errors'})
    return {'status':'ok','forecast':row,'support':support,'benchmark':benchmark(y,origin),
        'historical':origin!=result['protocol']['demo_origin']}

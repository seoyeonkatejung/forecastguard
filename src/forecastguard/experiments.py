"""Separate reproducible numerical experiments; no model refitting."""
from __future__ import annotations
from time import perf_counter
import numpy as np
import pandas as pd
from .common import hash_object, plain, environment
from .numerics import monte_carlo, quantile
from .evaluation import decision
from .workspace import Workspace


def run_mc(workspace: Workspace,result: dict,origin: str,support: dict,qb: int,co: float,cu: float,seed: int=615) -> dict:
    """Persist 100 independent repetitions, paired policies, and nested 100/1k/10k draws."""
    if not isinstance(seed,int) or seed<0:
        raise ValueError('Seed must be a nonnegative integer')
    d=decision(support,qb,co,cu)
    settings=mc_settings(result,origin,support,co,cu,seed)
    key=hash_object(settings)
    old=workspace.load_experiment(key)
    if old is not None:
        return old
    start=perf_counter()
    estimates,optima=monte_carlo(np.array(support['values']),d['q_exact'],qb,co,cu,seed,100)
    assert (optima.regret>=-1e-8).all()
    summary=estimates.groupby(['policy','metric','B'],as_index=False).agg(
        exact=('exact','first'),estimate_mean=('estimate','mean'),bias=('error','mean'),
        RMSE=('error',lambda x:float(np.sqrt(np.mean(x**2)))),across_rep_SD=('estimate','std'),mean_MC_SE=('MC_SE','mean'))
    return workspace.save_experiment(key,plain({'status':'complete','key':key,'settings':settings,
        'q_exact':d['q_exact'],'q_benchmark':qb,'summary':summary.to_dict('records'),
        'estimates':estimates.to_dict('records'),'optima':optima.to_dict('records'),'runtime_seconds':perf_counter()-start}))


def moving_blocks(values: np.ndarray,length: int,replicates: int,seed: int) -> np.ndarray:
    """Overlapping non-circular blocks, concatenate and truncate each replicate to n."""
    n=len(values)
    rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,902,length])))
    blocks=int(np.ceil(n/length))
    starts=rng.integers(0,n-length+1,size=(replicates,blocks))
    indices=(starts[:,:,None]+np.arange(length)).reshape(replicates,-1)[:,:n]
    return values[indices].mean(axis=1)


def run_bootstrap(workspace: Workspace,result: dict,policies: list[dict],co: float,cu: float,seed: int=615) -> dict:
    """Optional full-window paired moving-block bootstrap; short/gapped histories are withheld."""
    good=[r for r in policies if r['status']=='ok']
    expected=pd.date_range(*result['protocol']['blocks']['test'],freq='W-MON')
    dates=pd.to_datetime([r['origin'] for r in good])
    if len(good)<20 or len(good)!=len(expected) or not dates.equals(expected):
        return {'status':'unavailable','reason':'Requires the complete predefined test window and at least 20 consecutive paired weeks. Compact-demo history is too short.'}
    settings={'kind':'block_bootstrap','source':result['cache_key'],'co':co,'cu':cu,'seed':seed,
        'lengths':[4,2,6],'replicates':2000,'outcome_hash':hash_object(policies),'version':1}
    key=hash_object(settings)
    old=workspace.load_experiment(key)
    if old is not None:
        return old
    values=np.array([r['paired_difference'] for r in good])
    rows=[]
    replicates={}
    for length in [4,2,6]:
        if len(values)//length<4:
            rows.append({'length':length,'status':'unavailable','reason':'Fewer than four full blocks'})
            continue
        means=moving_blocks(values,length,2000,seed)
        replicates[str(length)]=means.tolist()
        rows.append({'length':length,'primary':length==4,'status':'ok','n':len(values),
            'possible_blocks':len(values)-length+1,'observed_mean':float(values.mean()),
            'bootstrap_SE':float(means.std(ddof=1)),'low95':quantile(means,.025),'high95':quantile(means,.975),
            'bootstrap_mean':float(means.mean()),'bias':float(means.mean()-values.mean())})
    return workspace.save_experiment(key,{'status':'complete','settings':settings,'summary':rows,'replicate_means':replicates})


def mc_settings(result: dict, origin: str, support: dict, co: float, cu: float, seed: int) -> dict:
    """Stable independently seeded experiment identity for save/resume."""
    return {'kind':'MC','version':1,'source':result['cache_key'],'origin':origin,'support':hash_object(support),
        'co':co,'cu':cu,'seed':seed,'sizes':[100,1000,10000],'repetitions':100,
        'bit_generator':'PCG64','stream_scheme':'SeedSequence.spawn(100); independent repetitions, nested prefixes, paired policies',
        'environment':environment()}

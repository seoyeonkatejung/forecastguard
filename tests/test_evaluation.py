import numpy as np
import pandas as pd
import pytest
from forecastguard.protocol import make_protocol,examples
from forecastguard.evaluation import score_block,decision
from forecastguard.experiments import run_bootstrap,run_mc
from forecastguard.workspace import Workspace


def test_common_point_weeks_do_not_require_distribution_support():
    p=make_protocol({'coverage_start':'2010-12-01','coverage_end':'2011-12-09'})
    records=[]
    for origin in ['2011-09-05','2011-09-12']:
        records += [{'model':m,'block':'test','origin':origin,'status':'ok','point':8.,'actual':10.,'error':2.} for m in ['SN7','SARIMA']]
    scores=score_block(records,'test',['SN7','SARIMA'],p)
    assert all(r['MAE']==2 and r['scored_weeks']==2 for r in scores['point_metrics'])
    assert all(r['scored_weeks']==0 and r['CRPS'] is None for r in scores['distribution_metrics'])
    records[-1].update(status='failed',point=None,error=None)
    revised=score_block(records,'test',['SN7','SARIMA'],p)
    assert all(r['scored_weeks']==1 for r in revised['point_metrics'])
    assert revised['point_metrics'][1]['failed_weeks']==1


def test_duplicate_support_critical_ratio_and_expected_cost_identity():
    support={'status':'ok','values':[0,2,2,5]}
    d=decision(support,4,1,3)
    assert d['q_exact']==2 and d['alpha']==.75
    assert d['optimized']['cost']==d['optimized']['leftover']+3*d['optimized']['unmet']
    assert d['optimized']['cost']<=d['benchmark']['cost']


def test_training_example_choice_does_not_use_test_volumes():
    p=make_protocol({'coverage_start':'2010-12-01','coverage_end':'2011-12-09'})
    dates=pd.date_range('2010-12-01','2011-12-09')
    rows=[{'product':product,'day':d,'units':units} for product,units in [('A',1.),('B',2.)] for d in dates]
    daily=pd.DataFrame(rows)
    initial=examples(daily,p)
    daily.loc[(daily['product']=='A') & (daily.day>=p['blocks']['test'][0]),'units']=1e9
    assert examples(daily,p)==initial==['B','A']


def test_optional_bootstrap_short_history_and_constant_supported_case(tmp_path):
    w=Workspace(tmp_path)
    p=make_protocol({'coverage_start':'2009-12-01','coverage_end':'2011-12-09'})
    dates=pd.date_range(*p['blocks']['test'],freq='W-MON')
    policies=[{'origin':str(d.date()),'status':'ok','paired_difference':3.} for d in dates]
    r={'cache_key':'example','protocol':p}
    short=run_bootstrap(w,r,policies[:13],1,3)
    assert short['status']=='unavailable'
    full=run_bootstrap(w,r,policies,1,3)
    assert full['status']=='complete'
    assert full['summary'][0]['bootstrap_SE']==0
    assert full['summary'][0]['low95']==3 and full['summary'][0]['high95']==3
    assert all(len(v)==2000 for v in full['replicate_means'].values())
    gapped=policies.copy()
    gapped[3]={**gapped[3],'origin':policies[2]['origin']}
    assert run_bootstrap(w,r,gapped,1,3)['status']=='unavailable'


def test_mc_saved_reopen_and_seed_separation(tmp_path):
    w=Workspace(tmp_path)
    result={'cache_key':'forecast-is-fixed'}
    support={'status':'ok','values':[0,2,2,5]}
    a=run_mc(w,result,'2024-01-01',support,2,1,3,615)
    b=run_mc(Workspace(tmp_path),result,'2024-01-01',support,2,1,3,615)
    assert a['summary']==b['summary']
    c=run_mc(w,result,'2024-01-01',support,2,1,3,616)
    assert c['q_exact']==a['q_exact'] and c['key']!=a['key']
    assert w.state['runs']=={}  # the experiment did not fit or mutate forecasts
    assert len(w.state['experiments'])==2

import numpy as np
import pandas as pd
from forecastguard.protocol import make_protocol,eligibility,examples
from forecastguard.forecasting import forecast,optimizer_pilot
from forecastguard.evaluation import support_at,select_model,monitor,benchmark


def protocol():
    return make_protocol({'coverage_start':'2010-12-01','coverage_end':'2011-12-09'})


def series():
    index=pd.date_range('2010-12-01','2011-12-04')
    return pd.Series(np.arange(len(index))%7+3,index=index,dtype=float)


def test_future_sales_leave_earlier_forecasts_and_gates_identical():
    p=protocol()
    y=series()
    origin=pd.Timestamp(p['blocks']['calibration'][0])
    changed=y.copy()
    changed.loc[changed.index>=origin]=1e8
    assert eligibility(y,origin,p)==eligibility(changed,origin,p)==[]
    for model in ['SN7','ES_N_N','SARIMA']:
        a=forecast(y,origin,model,p,'lbfgs')
        b=forecast(changed,origin,model,p,'lbfgs')
        assert a['status']==b['status']=='ok'
        np.testing.assert_array_equal(a['daily'],b['daily'])
    assert benchmark(y,str(origin.date()))==benchmark(changed,str(origin.date()))


def test_error_bank_excludes_own_week_and_future():
    p=protocol()
    dates=pd.date_range('2011-03-07',periods=30,freq='W-MON')
    records=[{'model':'SN7','status':'ok','origin':str(o.date()),'error':float(i)} for i,o in enumerate(dates)]
    origin=str(dates[20].date())
    a=support_at(records,'SN7',origin,100.,p)
    for r in records:
        if r['origin']>=origin:
            r['error']=-1e9
    b=support_at(records,'SN7',origin,100.,p)
    assert a==b and a['size']==20
    assert max(a['source_origins'])<origin
    assert support_at(records,'SN7',str(dates[12].date()),1.,p)['status']=='unavailable'


def test_model_selection_all_fold_failure_and_ties():
    p=protocol()
    records=[{'model':m,'block':'selection','origin':str(o.date()),'status':'ok','error':1.}
        for o in pd.date_range(*p['blocks']['selection'],freq='W-MON') for m in p['candidates']]
    assert select_model(records,p)[0]=='SN7'
    records[0]['status']='failed'
    winner,report=select_model(records,p)
    assert winner=='ES_N_N' and not report[0]['qualified']
    # Even arbitrarily favorable final-test values cannot select a model.
    records.append({'model':'SARIMA','block':'test','origin':'2011-09-05','status':'ok','error':0.})
    assert select_model(records,p)[0]==winner


def test_monitor_manual_recurrence_frozen_reference():
    p=protocol()
    dates=pd.date_range('2011-03-07',periods=16,freq='W-MON')
    records=[{'model':'SN7','origin':str(o.date()),'status':'ok',
        'block':'calibration' if i<13 else 'test','error':0. if i<13 else 10.} for i,o in enumerate(dates)]
    result=monitor(records,'SN7',p)
    np.testing.assert_allclose([r['ewma'] for r in result['records']],[2.,3.6,4.88])
    assert result['H']==0 and result['degenerate']
    records[-1]['error']=-1000
    revised=monitor(records,'SN7',p)
    assert revised['records'][:2]==result['records'][:2]

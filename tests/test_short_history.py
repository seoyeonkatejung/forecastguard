"""Boundary, temporal, persistence and UI checks for point-only short histories."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from forecastguard.data import prepare
from forecastguard.protocol import make_protocol,series_for,examples
from forecastguard.analysis import analyze,origin_view
from forecastguard.evaluation import support_at
from forecastguard.forecasting import forecast
from forecastguard.workspace import Workspace,export_bundle


def fixture(weeks):
    dates=pd.date_range('2024-01-01',periods=weeks*7)
    frame=pd.DataFrame({'product_id':'A','date':dates.strftime('%Y-%m-%d'),
                        'units':10+np.arange(len(dates))%7})
    return prepare(frame.to_csv(index=False).encode(),'short.csv',{'market':'All countries'}),frame.to_csv(index=False).encode()


@pytest.mark.parametrize('weeks,profile,checks',[(13,'short',0),(14,'short',1),(15,'short',2),(20,'short',7),(21,'short',8),(51,'short',8),(52,'compact',None),(104,'standard',None)])
def test_coverage_boundaries(weeks,profile,checks):
    start=pd.Timestamp('2024-01-01')
    p=make_protocol({'coverage_start':str(start.date()),'coverage_end':str((start+pd.Timedelta(weeks=weeks)-pd.Timedelta(days=1)).date())})
    assert p['profile']==profile
    if profile=='short':
        assert p['preview_planned_weeks']==checks
        assert p['uncertainty_policy']=='withheld_short_history'
        assert 'selection' not in p['blocks'] and 'test' not in p['blocks']


def test_less_than_thirteen_complete_weeks_rejected():
    with pytest.raises(ValueError,match='13'):
        make_protocol({'coverage_start':'2024-01-01','coverage_end':'2024-03-30'})


@pytest.mark.parametrize('weeks,checks',[(13,0),(14,1),(15,2),(51,8)])
def test_next_week_forecast_and_unavailable_inference(tmp_path,weeks,checks):
    data,content=fixture(weeks)
    w=Workspace(tmp_path)
    w.prepare(data,content,'short.csv')
    result,hit=analyze(data,w,'A')
    assert result['status']=='complete' and not hit
    assert result['protocol']['profile']=='short'
    assert result['model_basis'].startswith('Prespecified')
    assert result['winner'] is None and result['baseline']=='SN7'
    np.testing.assert_array_equal(result['next_forecast']['daily'],[10,11,12,13,14,15,16])
    assert result['next_forecast']['point']==91
    assert result['preview_metrics']['scored_weeks']==checks
    assert result['selection_report']==[] and result['point_metrics']==[]
    assert result['supports']=={} and result['uncertainty']['status']=='unavailable'
    assert result['monitor']['status']=='unavailable'
    assert result['preview_metrics']['MAE']==(0. if checks else None)
    assert result['preview_metrics']['RMSE']==(0. if checks else None)
    y=series_for(data.daily,'A',result['protocol'])
    view=origin_view(result,y,result['protocol']['demo_origin'])
    assert view['status']=='ok' and view['support']['status']=='unavailable' and view['benchmark'] is None
    assert origin_view(result,y,'2024-01-01')['status']=='unavailable'
    assert support_at([], 'SN7',result['protocol']['demo_origin'],91.,result['protocol'])['status']=='unavailable'
    assert examples(data.daily,result['protocol'])==['A']
    again,cached=analyze(Workspace(tmp_path).load_data(),Workspace(tmp_path),'A')
    assert cached and again==result
    import zipfile,io
    with zipfile.ZipFile(io.BytesIO(export_bundle(result))) as bundle:
        exported=json.loads(bundle.read('analysis.json'))
        assert exported['uncertainty']['status']=='unavailable'
        assert exported['preview_metrics']['scored_weeks']==checks


def test_product_without_thirteen_prior_weeks_is_withheld(tmp_path):
    data,content=fixture(15)
    data.daily=data.daily.loc[data.daily.day>=pd.Timestamp('2024-01-22')].copy()
    w=Workspace(tmp_path)
    w.prepare(data,content,'short.csv')
    result,_=analyze(data,w,'A')
    assert result['status']=='unavailable' and '13' in result['reason']


def test_preview_forecasts_cannot_use_target_week_values(tmp_path):
    data,content=fixture(15)
    p=make_protocol(data.metadata)
    y=series_for(data.daily,'A',p)
    origin=pd.Timestamp(p['blocks']['preview'][0])
    changed=y.copy()
    changed.loc[changed.index>=origin]=1e6
    a=forecast(y,origin,'SN7',p,None)
    b=forecast(changed,origin,'SN7',p,None)
    assert a==b


def test_all_short_history_views_and_persistence(tmp_path,monkeypatch):
    data,content=fixture(13)
    w=Workspace(tmp_path)
    w.prepare(data,content,'short.csv')
    analyze(data,w,'A')
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path))
    root=Path(__file__).resolve().parents[1]
    at=AppTest.from_file(str(root/'app.py'),default_timeout=90).run()
    assert not at.exception
    assert any('Short-history mode' in x.value for x in at.warning)
    assert any(x.label=='Weekly forecast (units)' and x.value=='91' for x in at.metric)
    assert not any('Held-out MAE' in x.label for x in at.metric)
    refs=dict(Workspace(tmp_path).state['runs'])
    for page in ['Forecast','Model comparison','Inventory lab','Reliability','Data & audit','Recording guide','Overview']:
        at.radio(key='active_view').set_value(page).run()
        assert not at.exception and not at.error,page
        if page=='Inventory lab':
            assert not at.number_input
            assert any('withheld' in h.value.lower() for h in at.subheader)
    assert Workspace(tmp_path).state['runs']==refs
    reopened=AppTest.from_file(str(root/'app.py'),default_timeout=90).run()
    assert not reopened.exception
    assert any(x.label=='Weekly forecast (units)' and x.value=='91' for x in reopened.metric)

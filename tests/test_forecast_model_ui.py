"""Model previews use the chosen candidate without changing validation selection."""
from pathlib import Path
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from forecastguard.analysis import analyze,origin_view
from forecastguard.data import prepare
from forecastguard.forecasting import forecast
from forecastguard.protocol import series_for
from forecastguard.workspace import Workspace

ROOT=Path(__file__).resolve().parents[1]


def test_model_dropdown_defaults_switches_and_preserves_selection(tmp_path,monkeypatch):
    dates=pd.date_range('2024-01-01',periods=52*7)
    frame=pd.DataFrame({'product_id':'MODEL-DEMO','date':dates.strftime('%Y-%m-%d'),
        'units':np.round(30+np.arange(len(dates))*.2+8*np.sin(np.arange(len(dates))*2*np.pi/7)).astype(int)})
    content=frame.to_csv(index=False).encode()
    data=prepare(content,'model-demo.csv',{'market':'All countries','currency':'GBP'})
    workspace=Workspace(tmp_path/'workspace')
    workspace.prepare(data,content,'model-demo.csv')
    result,_=analyze(data,workspace,'MODEL-DEMO')
    assert result['status']=='complete'
    y=series_for(data.daily,'MODEL-DEMO',result['protocol'])
    winner=result['winner']
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(workspace.path))
    monkeypatch.setenv('FORECASTGUARD_HOSTED','0')
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    at.radio(key='active_view').set_value('Forecast').run()
    assert not at.exception and not at.error
    assert at.selectbox(key='forecast_model').value==winner
    origin=at.selectbox(key='origin').value
    best=origin_view(result,y,origin)
    assert next(m.value for m in at.metric if m.label=='Model weekly point')==f'{best["forecast"]["point"]:,.1f}'
    assert any('Best by validation (default)' in option for option in at.selectbox(key='forecast_model').options)
    alternative='ES_N_N' if winner!='ES_N_N' else 'SN7'
    saved_runs=dict(Workspace(workspace.path).state['runs'])
    for origin in [origin,result['protocol']['blocks']['test'][0]]:
        at.selectbox(key='origin').set_value(origin).run()
        at.selectbox(key='forecast_model').set_value(alternative).run()
        assert not at.exception and not at.error
        expected=forecast(y,pd.Timestamp(origin),alternative,result['protocol'],result['solver'])
        assert expected['status']=='ok'
        assert next(m.value for m in at.metric if m.label=='Model weekly point')==f'{expected["point"]:,.1f}'
        displayed=at.dataframe[-1].value
        np.testing.assert_allclose(displayed['forecast_units'],expected['daily'])
        assert Workspace(workspace.path).load_result(result['cache_key'])['winner']==winner
    # A failed alternative must display its failure instead of the winner's predictions.
    import forecastguard.forecasting as forecasting
    monkeypatch.setattr(forecasting,'forecast',lambda *args,**kwargs:{'status':'failed','reason':'Preview fit did not converge'})
    at.selectbox(key='origin').set_value(result['protocol']['demo_origin']).run()
    failed_model=next(m for m in result['protocol']['candidates'] if m not in [winner,alternative])
    at.selectbox(key='forecast_model').set_value(failed_model).run()
    assert not at.exception
    assert any('Preview fit did not converge' in w.value for w in at.warning)
    assert not any(m.label=='Model weekly point' for m in at.metric)
    at.radio(key='active_view').set_value('Overview').run()
    assert next(m.value for m in at.metric if m.label=='Selected model')==winner
    assert Workspace(workspace.path).state['runs']==saved_runs


def test_short_history_only_offers_prespecified_baseline(tmp_path,monkeypatch):
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'empty'))
    monkeypatch.setenv('FORECASTGUARD_HOSTED','0')
    # Copy the entry point/example so the demo shortcut writes into the test directory.
    import shutil
    app_root=tmp_path/'app'
    app_root.mkdir()
    shutil.copy2(ROOT/'app.py',app_root/'app.py')
    (app_root/'examples').mkdir()
    shutil.copy2(ROOT/'examples/upload_13_weeks.csv',app_root/'examples/upload_13_weeks.csv')
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=90).run()
    at.button(key='open_short_demo').click().run()
    at.radio(key='active_view').set_value('Forecast').run()
    assert not at.exception and not at.error
    model=next(s for s in at.selectbox if s.label=='Forecast model')
    assert model.disabled and model.value=='SN7'
    assert len(model.options)==1
    assert any('requires at least 52 complete weeks' in c.value for c in at.caption)

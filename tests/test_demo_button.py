"""Exercise actual first-use creation, switching, and reuse through the sidebar button."""
from pathlib import Path
import shutil
from streamlit.testing.v1 import AppTest
from forecastguard.data import prepare
from forecastguard.workspace import Workspace

ROOT=Path(__file__).resolve().parents[1]


def isolated_app(tmp_path,with_example=True):
    app_root=tmp_path/'app'
    app_root.mkdir()
    shutil.copy2(ROOT/'app.py',app_root/'app.py')
    if with_example:
        (app_root/'examples').mkdir()
        shutil.copy2(ROOT/'examples/upload_13_weeks.csv',app_root/'examples/upload_13_weeks.csv')
    return app_root


def test_button_creates_opens_and_reuses_demo_without_replacing_current_data(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path)
    current=Workspace(tmp_path/'my-workspace')
    content=(ROOT/'examples/upload_13_weeks.csv').read_bytes().replace(b'SHORT-DEMO',b'MY-PRODUCT')
    data=prepare(content,'my-retail.csv',{'market':'All countries'})
    current.prepare(data,content,'my-retail.csv')
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(current.path))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=90).run()
    assert not at.exception
    before=Workspace(current.path)
    snapshot=before.state['snapshot_id']
    runs=dict(before.state['runs'])
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    target=app_root/'workspaces/short-history-demo'
    assert at.session_state['workspace_path']==str(target)
    assert at.text_input(key='workspace_folder_edit').value==str(target)
    assert at.radio(key='active_view').value=='Overview'
    assert any(m.label=='Weekly forecast (units)' and m.value=='91' for m in at.metric)
    assert at.selectbox(key='product').value=='SHORT-DEMO'
    original=Workspace(current.path)
    assert original.state['snapshot_id']==snapshot and original.state['runs']==runs
    assert original.load_data().catalog['product'].tolist()==['MY-PRODUCT']
    demo=Workspace(target)
    assert at.session_state['workspace_confirmed_path']==str(target)
    assert demo.state['data_sources'][demo.state['snapshot_id']]=='synthetic_demo'
    demo_snapshot=demo.state['snapshot_id']
    demo_runs=dict(demo.state['runs'])
    at.radio(key='active_view').set_value('Forecast').run()
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    assert at.radio(key='active_view').value=='Overview'
    again=Workspace(target)
    assert again.state['snapshot_id']==demo_snapshot and again.state['runs']==demo_runs


def test_missing_example_explains_failure_and_keeps_current_workspace(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path,with_example=False)
    original=tmp_path/'untouched'
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(original))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=60).run()
    at.button(key='open_short_demo').click().run()
    assert not at.exception
    assert any('demo file is missing' in e.value for e in at.error)
    assert at.session_state['workspace_path']==str(original)
    assert not (app_root/'workspaces/short-history-demo/workspace.json').exists()


def test_button_recovers_from_full_history_dataset_in_old_demo_folder(tmp_path,monkeypatch):
    import pandas as pd
    app_root=isolated_app(tmp_path)
    occupied=Workspace(app_root/'workspaces/short-history-demo')
    dates=pd.date_range('2024-01-01',periods=52*7)
    frame=pd.DataFrame({'product_id':'MY-RETAIL','date':dates.strftime('%Y-%m-%d'),'units':20})
    content=frame.to_csv(index=False).encode()
    data=prepare(content,'my-retail.csv',{'market':'All countries'})
    occupied.prepare(data,content,'my-retail.csv')
    manifest=occupied.manifest.read_bytes()
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'current'))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=90).run()
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    expected=str(app_root/'workspaces/short-history-demo-synthetic')
    assert at.session_state['workspace_path']==expected
    assert at.selectbox(key='product').value=='SHORT-DEMO'
    assert any(m.label=='Weekly forecast (units)' and m.value=='91' for m in at.metric)
    assert occupied.manifest.read_bytes()==manifest
    assert Workspace(occupied.path).load_data().catalog['product'].tolist()==['MY-RETAIL']
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace_path']==expected
    assert occupied.manifest.read_bytes()==manifest


def test_button_preserves_other_short_data_and_occupied_fallback(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path)
    source=(ROOT/'examples/upload_13_weeks.csv').read_bytes().replace(b'SHORT-DEMO',b'MY-OTHER-PRODUCT')
    manifests={}
    for folder in ['short-history-demo','short-history-demo-synthetic']:
        w=Workspace(app_root/'workspaces'/folder)
        data=prepare(source,'different-short.csv',{'market':'All countries'})
        w.prepare(data,source,'different-short.csv')
        manifests[w.manifest]=w.manifest.read_bytes()
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'current'))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=90).run()
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace_path']==str(app_root/'workspaces/short-history-demo-synthetic-2')
    assert at.selectbox(key='product').value=='SHORT-DEMO'
    assert all(path.read_bytes()==body for path,body in manifests.items())


def full_demo_source(app_root):
    """Synthetic 52-week fixture for navigation; statistical behavior is tested separately."""
    import pandas as pd
    dates=pd.date_range('2024-01-01',periods=52*7)
    frame=pd.DataFrame({'product_id':'FULL-DEMO','date':dates.strftime('%Y-%m-%d'),
        'units':[20+i%7+3*((i//7)%4)+(i*11)%17 for i in range(len(dates))],
        'Country':'United Kingdom'})
    source=app_root/'data/cleaned_data/online_retail_ii_clean.csv'
    source.parent.mkdir(parents=True,exist_ok=True)
    source.write_bytes(frame.to_csv(index=False).encode())


def test_full_and_short_demo_buttons_round_trip_and_reuse_results(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path)
    full_demo_source(app_root)
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'starting'))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=180).run()
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    short_path=app_root/'workspaces/short-history-demo'
    short=Workspace(short_path)
    short_snapshot=short.state['snapshot_id']
    short_runs=dict(short.state['runs'])
    at.button(key='open_full_demo').click().run()
    assert not at.exception and not at.error
    full_path=app_root/'workspaces/default'
    assert at.session_state['workspace_path']==str(full_path)
    assert at.radio(key='active_view').value=='Overview'
    assert at.selectbox(key='product').value=='FULL-DEMO'
    assert any('Held-out MAE' in m.label for m in at.metric)
    assert not any('Short-history mode' in w.value for w in at.warning)
    full=Workspace(full_path)
    assert at.session_state['workspace_confirmed_path']==str(full_path)
    assert full.state['data_sources'][full.state['snapshot_id']]=='built_in_uk'
    snapshot=full.state['snapshot_id']
    runs=dict(full.state['runs'])
    at.button(key='open_short_demo').click().run()
    assert not at.exception and not at.error
    assert at.selectbox(key='product').value=='SHORT-DEMO'
    assert Workspace(short_path).state['snapshot_id']==short_snapshot
    assert Workspace(short_path).state['runs']==short_runs
    at.button(key='open_full_demo').click().run()
    assert not at.exception and not at.error
    assert Workspace(full_path).state['snapshot_id']==snapshot
    assert Workspace(full_path).state['runs']==runs


def test_full_demo_button_preserves_unrelated_default_dataset(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path)
    full_demo_source(app_root)
    content=(ROOT/'examples/upload_13_weeks.csv').read_bytes().replace(b'SHORT-DEMO',b'PRIVATE-EXAMPLE')
    occupied=Workspace(app_root/'workspaces/default')
    occupied.prepare(prepare(content,'private.csv',{'market':'All countries'}),content,'private.csv')
    before=occupied.manifest.read_bytes()
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'starting'))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=180).run()
    at.button(key='open_full_demo').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace_path']==str(app_root/'workspaces/full-history-demo')
    assert at.selectbox(key='product').value=='FULL-DEMO'
    assert occupied.manifest.read_bytes()==before
    assert Workspace(occupied.path).load_data().catalog['product'].tolist()==['PRIVATE-EXAMPLE']


def test_full_demo_button_missing_csv_keeps_current_workspace(tmp_path,monkeypatch):
    app_root=isolated_app(tmp_path)
    starting=tmp_path/'starting'
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(starting))
    at=AppTest.from_file(str(app_root/'app.py'),default_timeout=60).run()
    at.button(key='open_full_demo').click().run()
    assert not at.exception
    assert any('built-in UK CSV is missing' in e.value for e in at.error)
    assert at.session_state['workspace_path']==str(starting)

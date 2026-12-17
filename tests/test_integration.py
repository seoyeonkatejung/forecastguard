"""Opt-in real-file check: FORECASTGUARD_REAL_DATA=1 python -m pytest -q tests/test_integration.py."""
from pathlib import Path
import os
import pytest
import pandas as pd
from forecastguard.data import prepare
from forecastguard.workspace import Workspace,export_bundle
from forecastguard.protocol import make_protocol,examples,series_for
from forecastguard.analysis import analyze,origin_view
from forecastguard.evaluation import replay

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/cleaned_data/online_retail_ii_clean.csv'
pytestmark=pytest.mark.skipif(os.environ.get('FORECASTGUARD_REAL_DATA')!='1' or not DATA.exists(),reason='Opt-in real CSV integration run')


def test_three_training_ranked_examples_save_resume_and_temporal_cutoffs(tmp_path):
    content=DATA.read_bytes()
    data=prepare(content,DATA.name,{'market':'United Kingdom','currency':'GBP','timezone':'Europe/London','clean':False,'exclude_service_codes':True})
    w=Workspace(tmp_path/'original')
    w.prepare(data,content,DATA.name)
    p=make_protocol(data.metadata)
    products=examples(data.daily,p)
    assert products==['85123A','85099B','22693']
    for product in products:
        result,cached=analyze(data,w,product)
        assert result['status']=='complete' and not cached
        assert len(result['selection_report'])==8
        assert all(r['scored_weeks']==13 for r in result['point_metrics'])
        assert result['frozen_selection']['before_test_origin']==p['blocks']['test'][0]
        for key,support in result['supports'].items():
            origin=pd.Timestamp(key.split('|')[1])
            if support['status']=='ok':
                assert all(pd.Timestamp(d)+pd.Timedelta(days=7)<=origin for d in support['source_origins'])
        reopened=Workspace(w.path)
        restored=reopened.load_data()
        again,hit=analyze(restored,reopened,product)
        assert hit and again==result
        y=series_for(restored.daily,product,p)
        early=p['blocks']['test'][0]
        early_view=origin_view(again,y,early)
        if early_view['support']['status']=='ok':
            assert max(early_view['support']['source_origins'])<early
        assert len(replay(result,y,1,3))==13
        assert len(export_bundle(result))>100
    # Relocation and restart: all paths in the manifest remain relative.
    import shutil
    moved=tmp_path/'restored-backup'
    shutil.copytree(w.path,moved)
    portable=Workspace(moved)
    restored=portable.load_data()
    result,hit=analyze(restored,portable,products[0])
    assert hit and result['status']=='complete'


def test_actual_prepared_data_all_views_and_costs_without_refits(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    content=DATA.read_bytes()
    data=prepare(content,DATA.name,{'market':'United Kingdom','clean':False,'currency':'GBP'})
    w=Workspace(tmp_path/'ui')
    w.prepare(data,content,DATA.name)
    analyze(data,w,'85123A')
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(w.path))
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=180).run()
    assert not at.exception
    for page in ['Forecast','Model comparison','Inventory lab','Reliability','Data & audit','Recording guide','Overview']:
        at.radio(key='active_view').set_value(page).run()
        assert not at.exception and not at.error,page
    refs=dict(Workspace(w.path).state['runs'])
    at.radio(key='active_view').set_value('Inventory lab').run()
    at.number_input(key='overage').set_value(2.)
    at.number_input(key='underage').set_value(5.)
    at.button(key='FormSubmitter:inventory_costs-Compare policies').click().run()
    assert not at.exception
    assert Workspace(w.path).state['runs']==refs
    assert Workspace(w.path).state['choices']['overage']==2.
    at.number_input(key='overage').set_value(0.)
    at.button(key='FormSubmitter:inventory_costs-Compare policies').click().run()
    assert not at.exception and any('positive' in x.value for x in at.error)
    assert Workspace(w.path).state['choices']['overage']==2.

from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def test_onboarding_renders_optional_cleaning_before_upload(tmp_path,monkeypatch):
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path/'ui'))
    at=AppTest.from_file(str(APP),default_timeout=60).run()
    assert not at.exception
    assert any('A clearer view' in x.value for x in at.title)
    assert not at.get('file_uploader')
    at.button(key='confirm_workspace').click().run()
    assert not at.exception
    assert at.radio(key='clean_choice').value.startswith('No')
    at.radio(key='clean_choice').set_value('Yes — clean before analyzing').run()
    assert not at.exception
    assert len(at.checkbox)==3
    at.radio(key='source_mode').set_value('Upload a retail dataset').run()
    assert not at.exception
    assert any('Upload raw data' in x.label for x in at.get('file_uploader'))


def test_workspace_recovery_is_visible_without_deleting_files(tmp_path,monkeypatch):
    workspace=tmp_path/'broken'
    workspace.mkdir()
    (workspace/'workspace.json').write_text('{broken')
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(workspace))
    at=AppTest.from_file(str(APP),default_timeout=30).run()
    assert not at.exception
    assert any('unreadable' in e.value for e in at.error)
    assert (workspace/'workspace.json').read_text()=='{broken'

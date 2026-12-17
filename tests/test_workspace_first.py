"""Intake stays locked until a workspace has explicitly been selected."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


def test_first_launch_requires_folder_confirmation_before_upload(tmp_path,monkeypatch):
    default=tmp_path/'not-yet-selected'
    chosen=tmp_path/'chosen'
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(default))
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    assert not at.exception and not at.get('file_uploader')
    assert not any(r.key=='source_mode' for r in at.radio)
    assert any('Step 1: set the Workspace folder' in i.value for i in at.info)
    assert not default.exists()
    at.text_input(key='workspace_folder_edit').set_value(str(chosen)).run()
    assert not at.get('file_uploader')
    at.button(key='confirm_workspace').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace_path']==str(chosen)
    assert (chosen/'workspace.json').exists() and not default.exists()
    at.radio(key='source_mode').set_value('Upload a retail dataset').run()
    assert not at.exception and len(at.get('file_uploader'))==1


def test_pending_folder_change_hides_uploader_until_confirmed(tmp_path,monkeypatch):
    current=tmp_path/'current'
    target=tmp_path/'target'
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(current))
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    at.button(key='confirm_workspace').click().run()
    at.radio(key='source_mode').set_value('Upload a retail dataset').run()
    assert len(at.get('file_uploader'))==1
    at.text_input(key='workspace_folder_edit').set_value(str(target)).run()
    assert not at.get('file_uploader') and not target.exists()
    at.button(key='confirm_workspace').click().run()
    assert not at.exception and not at.error
    assert at.session_state['workspace_path']==str(target)
    at.radio(key='source_mode').set_value('Upload a retail dataset').run()
    assert len(at.get('file_uploader'))==1


def test_empty_folder_cannot_enable_uploads(tmp_path,monkeypatch):
    current=tmp_path/'current'
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(current))
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    at.text_input(key='workspace_folder_edit').set_value('').run()
    at.button(key='confirm_workspace').click().run()
    assert not at.exception
    assert any('Enter a workspace folder' in e.value for e in at.error)
    assert not at.get('file_uploader') and not current.exists()

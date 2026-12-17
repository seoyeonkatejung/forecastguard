from pathlib import Path
import pytest
from forecastguard.hosting import resolve_workspace

def test_hosted_names_are_isolated(tmp_path):
    first=tmp_path/'visitor1'
    second=tmp_path/'visitor2'
    assert resolve_workspace('default',first)==first/'default'
    assert resolve_workspace('default',second)==second/'default'
    assert resolve_workspace(str(first/'default'),first)==first/'default'
    for name in ('../visitor2/default',str(second/'default'),'/etc','.'):
        with pytest.raises(ValueError):
            resolve_workspace(name,first)

def test_hosted_symlink_cannot_escape(tmp_path):
    base=tmp_path/'visitor'
    base.mkdir()
    (base/'escape').symlink_to(tmp_path,target_is_directory=True)
    with pytest.raises(ValueError):
        resolve_workspace('escape/other',base)

def test_local_paths_remain_supported(tmp_path):
    assert resolve_workspace(str(tmp_path/'local'))==tmp_path/'local'

def test_two_hosted_browser_sessions_cannot_share_workspaces(monkeypatch):
    from streamlit.testing.v1 import AppTest
    root=Path(__file__).resolve().parents[1]
    monkeypatch.setenv('FORECASTGUARD_HOSTED','1')
    first=AppTest.from_file(str(root/'app.py')).run()
    second=AppTest.from_file(str(root/'app.py')).run()
    assert not first.exception and not second.exception
    first_path=first.session_state['workspace_path']
    assert first_path != second.session_state['workspace_path']
    assert first.text_input(key='workspace_folder_edit').value=='default'
    assert not first.get('file_uploader')
    second.text_input(key='workspace_folder_edit').set_value(first_path).run()
    second.button(key='confirm_workspace').click().run()
    assert not second.exception
    assert any('inside your own session' in e.value for e in second.error)
    assert not second.get('file_uploader')
    second.text_input(key='workspace_folder_edit').set_value('my-retail').run()
    second.button(key='confirm_workspace').click().run()
    assert not second.exception and not second.error
    assert Path(second.session_state['workspace_path']).name=='my-retail'
    second.button(key='open_short_demo').click().run(timeout=90)
    assert not second.exception and not second.error
    assert second.selectbox(key='product').value=='SHORT-DEMO'
    demo=Path(second.session_state['workspace_path'])
    assert demo.parent==Path(first_path).parent.parent/second.session_state['hosted_workspace_id']
    assert any(m.label=='Weekly forecast (units)' and m.value=='91' for m in second.metric)

def test_public_entry_point_enables_hosted_mode(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('FORECASTGUARD_HOSTED','0')
    root=Path(__file__).resolve().parents[1]
    at=AppTest.from_file(str(root/'streamlit_app.py'),default_timeout=30).run()
    assert not at.exception
    assert at.text_input(key='workspace_folder_edit').label=='Workspace name'
    assert 'forecastguard-hosted' in at.session_state['workspace_path']

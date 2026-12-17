"""Saturday messaging follows saved source choice, not uploaded dates or filenames."""
from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from forecastguard.data import prepare
from forecastguard.workspace import Workspace
from forecastguard.analysis import analyze

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('origin',['built_in_uk','upload','unknown'])
@pytest.mark.parametrize('include_saturday',[False,True])
def test_saturday_note_requires_builtin_choice(tmp_path,monkeypatch,origin,include_saturday):
    dates=pd.date_range('2024-01-01',periods=91)
    if not include_saturday:
        dates=dates[dates.day_of_week!=5]
    frame=pd.DataFrame({'product_id':'A','date':dates.strftime('%Y-%m-%d'),'units':20})
    content=frame.to_csv(index=False).encode()
    # An uploaded file can even have the built-in filename; that must not opt it into the note.
    data=prepare(content,'online_retail_ii_clean.csv',{'market':'All countries'})
    w=Workspace(tmp_path)
    w.prepare(data,content,'online_retail_ii_clean.csv')
    if origin!='unknown':
        w.state['data_sources']={data.metadata['snapshot_id']:origin}
        w.save()
    result,_=analyze(data,w,'A')
    refs=dict(w.state['runs'])
    monkeypatch.setenv('FORECASTGUARD_WORKSPACE',str(tmp_path))
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    assert not at.exception
    for view in ['Forecast','Data & audit']:
        at.radio(key='active_view').set_value(view).run()
        assert not at.exception and not at.error
        notes=[x.value for x in at.info if 'Saturday recording note:' in x.value]
        assert bool(notes)==(origin=='built_in_uk' and not include_saturday)
        if notes:
            assert 'do not necessarily mean zero customer demand' in notes[0]
    at.button(key='confirm_workspace').click().run()
    if origin=='upload':
        assert at.radio(key='source_mode').value=='Upload a retail dataset'
        at.radio(key='source_mode').set_value('Built-in UK retail demo').run()
        assert not any('Saturday recording note:' in x.value for x in at.info)
    if origin=='built_in_uk' and not include_saturday:
        at.radio(key='source_mode').set_value('Upload a retail dataset').run()
        assert not at.exception
        assert not any('Saturday recording note:' in x.value for x in at.info)
    assert Workspace(tmp_path).state['runs']==refs
    assert result['next_forecast']['point']==(140 if include_saturday else 120)
    # Restart preserves upload provenance, even though the source file shares the demo filename.
    reopened=AppTest.from_file(str(ROOT/'app.py'),default_timeout=90).run()
    reopened.radio(key='active_view').set_value('Forecast').run()
    if origin=='upload':
        assert reopened.session_state['source_mode']=='Upload a retail dataset'
        assert not any('Saturday recording note:' in x.value for x in reopened.info)

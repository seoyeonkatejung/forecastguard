import pandas as pd
import pytest
from forecastguard.data import prepare
from forecastguard.protocol import make_protocol,examples
from forecastguard.workspace import Workspace


def contents():
    return b'Invoice,StockCode,InvoiceDate,Quantity,Price,Country\n10,A,2020-01-06,2,0,United Kingdom\n11,A,2020-01-06,3,1,United Kingdom\nC12,A,2020-01-07,-2,1,United Kingdom\n13,A,2020-01-07,-1,1,United Kingdom\n14,B,2020-01-07,5,1,France\n15,POST,2020-01-07,1,1,United Kingdom\n'


def test_sql_hand_aggregation_and_skip_semantics():
    data=prepare(contents(),'toy.csv',{'market':'United Kingdom','clean':False})
    assert data.daily.units.tolist()==[5]
    assert data.metadata['included_units']==5
    assert data.metadata['cleaning_skipped']
    assert sum(data.metadata['target_exclusions'].values())==6
    assert data.metadata['target_exclusions']['cancellations']==1


def test_optional_rules_and_no_cancellation_as_demand():
    data=prepare(contents(),'toy.csv',{'market':'United Kingdom','clean':True,'drop_negative':True,'drop_cancel':True,'drop_zero_price':True})
    assert data.daily.units.tolist()==[3]
    assert sum(r['rows_removed'] for r in data.metadata['cleaning'])==3
    assert len(data.cleaned)==3
    assert 'Customer ID' not in data.cleaned


def test_alias_mapping_and_missing_country():
    good=b'product_id,date,units\nA,2020-01-06,7\n'
    assert prepare(good,'x.csv',{'market':'All countries'}).daily.units.iloc[0]==7
    with pytest.raises(ValueError,match='Ambiguous'):
        prepare(b'product_id,StockCode,date,units\nA,B,2020-01-06,7\n','x.csv')
    with pytest.raises(ValueError,match='Missing'):
        prepare(b'wrong,date\nA,2020-01-06\n','x.csv')


def test_protocol_coverage_only_and_disjoint_weeks():
    p=make_protocol({'coverage_start':'2010-12-01','coverage_end':'2011-12-09'})
    assert p['profile']=='compact' and p['history_weeks']==13 and p['error_min']==13
    assert p['blocks']['initial']==['2010-12-06','2011-03-06']
    assert p['blocks']['test']==['2011-09-05','2011-12-04']
    assert p['demo_origin']=='2011-12-05'
    q=make_protocol({'coverage_start':'2009-12-01','coverage_end':'2011-12-09'})
    assert q['error_min']==26 and q['profile']=='standard'
    assert q['blocks']['test'][0]=='2011-06-06'
    assert make_protocol({'coverage_start':'2020-01-01','coverage_end':'2020-06-01'})['profile']=='short'
    with pytest.raises(ValueError,match='13'):
        make_protocol({'coverage_start':'2020-01-06','coverage_end':'2020-03-29'})


def test_workspace_roundtrip_and_no_external_source_requirement(tmp_path):
    data=prepare(contents(),'toy.csv',{'market':'United Kingdom'})
    w=Workspace(tmp_path/'workspace')
    w.prepare(data,contents(),'toy.csv')
    w.save({'product':'A','overage':1.,'underage':3.})
    other=Workspace(tmp_path/'workspace')
    restored=other.load_data()
    assert restored.metadata==data.metadata
    pd.testing.assert_frame_equal(restored.daily,data.daily,check_dtype=False)
    assert other.state['choices']['product']=='A'
    # Changed preparation settings create a distinct snapshot, retaining old data.
    revised=prepare(contents(),'toy.csv',{'market':'All countries'})
    other.prepare(revised,contents(),'toy.csv')
    assert revised.metadata['snapshot_id']!=data.metadata['snapshot_id']
    import duckdb
    with duckdb.connect(str(other.path/'sales.duckdb'),read_only=True) as con:
        assert con.execute('SELECT COUNT(*) FROM snapshots').fetchone()[0]==2


def test_result_integrity_and_interrupted_manifest_preserves_last_save(tmp_path):
    data=prepare(contents(),'toy.csv',{'market':'United Kingdom'})
    w=Workspace(tmp_path)
    w.prepare(data,contents(),'toy.csv')
    result={'snapshot_id':data.metadata['snapshot_id'],'cache_key':'abc','status':'complete'}
    w.save_result('abc',result)
    assert Workspace(tmp_path).load_result('abc')==result
    manifest=w.manifest.read_bytes()
    (tmp_path/'.interrupted-save').write_text('{partial')
    assert Workspace(tmp_path).load_result('abc')==result
    assert w.manifest.read_bytes()==manifest
    folder=tmp_path/w.state['runs']['abc']
    (folder/'result.json').write_text('{}')
    with pytest.raises(ValueError,match='checksum'):
        w.load_result('abc')

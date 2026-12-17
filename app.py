"""ForecastGuard: run with python -m streamlit run app.py."""
from __future__ import annotations
import hashlib
import io
import json
import os
import sys
import tempfile
import uuid
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from forecastguard.common import hash_object, plain, environment
from forecastguard.data import prepare,PreparedData
from forecastguard.workspace import Workspace,export_bundle
from forecastguard.hosting import resolve_workspace
from forecastguard.protocol import make_protocol,examples,series_for,MODEL_LABELS
from forecastguard.analysis import analyze,origin_view,analysis_key
from forecastguard.short_ui import render_short
from forecastguard.evaluation import decision,replay,support_at
from forecastguard.forecasting import forecast
from forecastguard.experiments import run_mc,run_bootstrap,mc_settings

st.set_page_config(page_title='ForecastGuard · Retail decisions',page_icon='◈',layout='wide',initial_sidebar_state='expanded')
HOSTED=os.environ.get('FORECASTGUARD_HOSTED')=='1'
if HOSTED and 'hosted_workspace_id' not in st.session_state:
    st.session_state.hosted_workspace_id=uuid.uuid4().hex
WORKSPACE_BASE=(Path(tempfile.gettempdir())/'forecastguard-hosted'/st.session_state.hosted_workspace_id
                if HOSTED else ROOT/'workspaces').resolve()

def workspace_path(value):
    return resolve_workspace(value,WORKSPACE_BASE if HOSTED else None)

def workspace_label(path):
    return str(path.relative_to(WORKSPACE_BASE)) if HOSTED else str(path)

st.markdown('''<style>
.block-container{padding-top:3.5rem;padding-bottom:3rem;max-width:1450px}
[data-testid="stSidebar"]{border-right:1px solid #dfE7e9}
h1{letter-spacing:-1.8px!important;font-weight:750!important}h2{letter-spacing:-.6px!important}
.eyebrow{color:#087f8c;font-size:.75rem;font-weight:700;letter-spacing:.17em;margin-bottom:.35rem}
.subtitle{color:#617581;font-size:1.05rem;max-width:860px;line-height:1.6}
.banner{padding:1.2rem 1.5rem;background:#e8f3f3;border:1px solid #cce3e3;border-radius:14px;margin:1rem 0}
[data-testid="stMetric"]{background:white;border:1px solid #e0e8eb;border-radius:12px;padding:1rem}
[data-testid="stMetricLabel"]{color:#617581}
[data-testid="stDataFrame"]{border-radius:10px}
.stButton>button{border-radius:8px;font-weight:600}
.step{background:white;border:1px solid #dfe8eb;border-radius:12px;padding:1.25rem;min-height:145px}
.small-note{font-size:.85rem;color:#627883}
</style>''',unsafe_allow_html=True)

VIEWS=['Overview','Forecast','Model comparison','Inventory lab','Reliability','Data & audit']
if not HOSTED:
    VIEWS.append('Recording guide')


def figure(title: str,ylabel: str='Units / week') -> go.Figure:
    """Use a consistent legible theme for live screen recordings."""
    fig=go.Figure()
    fig.update_layout(title=title,template='plotly_white',height=380,margin=dict(l=15,r=15,t=50,b=20),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='white',font=dict(family='Arial',color='#142D3D'),
        yaxis_title=ylabel,legend=dict(orientation='h',y=-.2),hovermode='x unified')
    return fig


def show_table(rows, **kwargs):
    """Avoid hidden index columns in grading/demo views."""
    st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch',**kwargs)


@st.cache_data(show_spinner=False)
def read_prepared(path: str,snapshot: str):
    """Cache immutable prepared aggregates; workspaces persist them across processes."""
    return Workspace(path).load_data()


@st.cache_data(show_spinner=False)
def forecast_model_view(result: dict,y: pd.Series,origin: str,model: str) -> dict:
    """Preview one candidate with only pre-cutoff observations and same-model errors."""
    if model==result['winner']:
        return origin_view(result,y,origin)
    protocol=result['protocol']
    if model not in protocol['candidates'] or origin<protocol['blocks']['test'][0]:
        return {'status':'unavailable','reason':'This model or decision week is outside the evaluated protocol.'}
    rows=[r for r in result['records'] if r['model']==model and r['origin']==origin and r['block']=='test']
    row=rows[0] if rows else forecast(y,pd.Timestamp(origin),model,protocol,result.get('solver'))
    if row['status']!='ok':
        return {'status':'unavailable','reason':row.get('reason','The model could not produce a forecast.')}
    support=support_at(result['records'],model,origin,row['point'],protocol)
    return {'status':'ok','forecast':row,'support':support}


def hydrate(workspace: Workspace) -> None:
    """Restore saved choices before Streamlit creates their widgets."""
    choices=workspace.state.get('choices',{})
    for key in ['product','origin','overage','underage','active_view','experiment_seed']:
        if key in choices:
            st.session_state[key]=choices[key]
    st.session_state.pop('result',None)
    st.session_state.pop('analysis_identity',None)
    for transient in ['retail_upload','processed_upload','cleaned_download','mc_display']:
        st.session_state.pop(transient,None)
    origin=workspace.state.get('data_sources',{}).get(workspace.state.get('snapshot_id'))
    st.session_state['source_mode']='Upload a retail dataset' if origin=='upload' else 'Built-in UK retail demo'


def save_choices(workspace: Workspace) -> None:
    """Save only applied/valid costs; unsubmitted cost widgets remain visibly unsaved."""
    keys=['product','origin','active_view','experiment_seed']
    values={k:st.session_state[k] for k in keys if k in st.session_state}
    applied=st.session_state.get('applied_costs',(1.,3.))
    values.update(overage=applied[0],underage=applied[1])
    workspace.save(values)


def do_analysis(data,workspace,product,force=False):
    """Report live progress once per origin; reuse saved results on all later visits."""
    bar=st.progress(0,text='Checking saved results and freezing the evaluation protocol…')
    def update(block,done,total):
        offset={'calibration':0,'selection':1,'test':2,'preview':0}[block]
        bar.progress(min((offset+done/total)/3,1.),text=f'{block.title()} · week {done} of {total} · {product}')
    try:
        result,cached=analyze(data,workspace,product,update,force)
    finally:
        bar.empty()
    st.session_state['result']=result
    st.session_state['analysis_identity']=(data.metadata['snapshot_id'],product)
    st.session_state['cache_hit']=cached
    if result['status']=='complete':
        st.toast('Saved analysis reopened · no model refits' if cached else 'Analysis complete and saved',icon='✅')
    save_choices(workspace)
    return result


def open_matching_short_demo() -> tuple[Workspace,PreparedData]:
    """Reuse the packaged synthetic example; preserve unrelated or damaged workspaces."""
    source=ROOT/'examples/upload_13_weeks.csv'
    if not source.exists():
        raise ValueError('The synthetic demo file is missing: examples/upload_13_weeks.csv')
    content=source.read_bytes()
    expected_sha=hashlib.sha256(content).hexdigest()
    index=0
    while True:
        name=('short-history-demo' if index==0 else
              'short-history-demo-synthetic' if index==1 else f'short-history-demo-synthetic-{index}')
        path=WORKSPACE_BASE/name
        try:
            candidate=Workspace(path)
            data=candidate.load_data()
        except ValueError:
            # A broken existing workspace is preserved; the demo opens elsewhere.
            index+=1
            continue
        if data is None:
            data=prepare(content,source.name,{'market':'All countries','clean':False,'currency':'GBP'})
            candidate.prepare(data,content,source.name)
            return candidate,data
        if data.metadata.get('source_sha256')==expected_sha:
            try:
                if make_protocol(data.metadata)['profile']=='short':
                    return candidate,data
            except ValueError:
                pass
        # Even another short dataset is not the packaged demo. Never replace it.
        index+=1


def open_matching_full_demo() -> tuple[Workspace,PreparedData]:
    """Reopen the full UK example or create a separate copy without replacing other data."""
    source=ROOT/'data/cleaned_data/online_retail_ii_clean.csv'
    if not source.exists():
        raise ValueError('The built-in UK CSV is missing: data/cleaned_data/online_retail_ii_clean.csv')
    content=source.read_bytes()
    expected_sha=hashlib.sha256(content).hexdigest()
    index=0
    while True:
        name='default' if index==0 else 'full-history-demo' if index==1 else f'full-history-demo-{index}'
        try:
            candidate=Workspace(WORKSPACE_BASE/name)
            data=candidate.load_data()
        except ValueError:
            index+=1
            continue
        if data is None:
            data=prepare(content,source.name,{'market':'United Kingdom','clean':False,'currency':'GBP',
                'timezone':'Europe/London','exclude_service_codes':True})
            if make_protocol(data.metadata)['profile']=='short':
                raise ValueError('The built-in file needs at least 52 complete weeks for full evaluation.')
            candidate.prepare(data,content,source.name)
            return candidate,data
        if data.metadata.get('source_sha256')==expected_sha:
            try:
                if make_protocol(data.metadata)['profile'] in ['compact','standard']:
                    return candidate,data
            except ValueError:
                pass
        index+=1


with st.sidebar:
    st.markdown('### ◈ ForecastGuard')
    st.caption('RETAIL FORECASTS. AUDITABLE DECISIONS.')
    default_path=(str(WORKSPACE_BASE/'default') if HOSTED else os.environ.get('FORECASTGUARD_WORKSPACE',str(WORKSPACE_BASE/'default')))
    if 'workspace_path' not in st.session_state:
        st.session_state.workspace_path=default_path
    if 'pending_workspace_folder' in st.session_state:
        st.session_state.workspace_folder_edit=st.session_state.pop('pending_workspace_folder')
    try:
        workspace=Workspace(workspace_path(st.session_state.workspace_path))
    except ValueError as exc:
        st.error(str(exc))
        alternative=st.text_input('Open another workspace',value=('recovery' if HOSTED else str(WORKSPACE_BASE/'recovery')))
        if st.button('Open recovery workspace'):
            st.session_state.workspace_path=str(workspace_path(alternative))
            st.rerun()
        st.stop()
    if st.session_state.get('hydrated_workspace')!=str(workspace.path):
        hydrate(workspace)
        st.session_state.hydrated_workspace=str(workspace.path)
        saved=workspace.state.get('choices',{})
        st.session_state['applied_costs']=(saved.get('overage',1.),saved.get('underage',3.))
    if st.session_state.get('active_view') not in VIEWS:
        st.session_state.active_view='Overview'
    st.radio('Workspace view',VIEWS,key='active_view',label_visibility='collapsed')
    st.divider()
    st.caption('SESSION WORKSPACE' if HOSTED else 'LOCAL WORKSPACE')
    st.caption('Step 1 · Choose where your dataset and results will be saved.')
    st.text_input('Workspace name' if HOSTED else 'Workspace folder',value=workspace_label(workspace.path),key='workspace_folder_edit')
    a,b=st.columns([1.5,1])
    if a.button('Use this workspace',key='confirm_workspace',width='stretch',type='primary'):
        selected=st.session_state.workspace_folder_edit.strip()
        if not selected:
            st.error('Enter a workspace folder before continuing.')
        else:
            try:
                target=Workspace(workspace_path(selected))
                target.save()
                st.session_state.workspace_path=str(target.path)
                st.session_state.pending_workspace_folder=workspace_label(target.path)
                st.session_state.workspace_confirmed_path=str(target.path)
                st.rerun()
            except (ValueError,OSError) as exc:
                st.error(f'Cannot use this workspace: {exc}')
    folder_input=st.session_state.workspace_folder_edit.strip()
    try:
        selected_path=workspace_path(folder_input) if folder_input else None
    except ValueError:
        selected_path=None
    workspace_ready=(bool(folder_input)
        and st.session_state.get('workspace_confirmed_path')==str(workspace.path)
        and selected_path==workspace.path)
    if b.button('Save',width='stretch',disabled=not workspace_ready):
        save_choices(workspace)
        st.toast('Valid working choices saved',icon='✅')
    st.caption('Or choose a prepared demo workspace:')
    if st.button('Open short-history demo',key='open_short_demo',width='stretch'):
        try:
            demo_workspace,demo_data=open_matching_short_demo()
            demo_protocol=make_protocol(demo_data.metadata)
            demo_products=examples(demo_data.daily,demo_protocol)
            if not demo_products:
                raise ValueError('The demo workspace has no eligible short-history example.')
            choices={**demo_workspace.state.get('choices',{}),'product':demo_products[0],
                     'origin':demo_protocol['demo_origin'],'active_view':'Overview'}
            demo_workspace.state.setdefault('data_sources',{})[demo_data.metadata['snapshot_id']]='synthetic_demo'
            demo_workspace.save(choices)
            if workspace.path!=demo_workspace.path:
                save_choices(workspace)
            st.session_state.workspace_path=str(demo_workspace.path)
            st.session_state.pending_workspace_folder=workspace_label(demo_workspace.path)
            st.session_state.workspace_confirmed_path=str(demo_workspace.path)
            st.session_state.pop('hydrated_workspace',None)
            st.rerun()
        except (ValueError,OSError) as exc:
            st.error(f'Could not open the short-history demo: {exc}')
    if st.button('Open full-history demo (52 weeks)',key='open_full_demo',width='stretch'):
        try:
            demo_workspace,demo_data=open_matching_full_demo()
            demo_protocol=make_protocol(demo_data.metadata)
            demo_products=examples(demo_data.daily,demo_protocol)
            if not demo_products:
                raise ValueError('The full-history demo has no eligible example.')
            choices={**demo_workspace.state.get('choices',{}),'product':demo_products[0],
                     'origin':demo_protocol['demo_origin'],'active_view':'Overview'}
            demo_workspace.state.setdefault('data_sources',{})[demo_data.metadata['snapshot_id']]='built_in_uk'
            demo_workspace.save(choices)
            if workspace.path!=demo_workspace.path:
                save_choices(workspace)
            st.session_state.workspace_path=str(demo_workspace.path)
            st.session_state.pending_workspace_folder=workspace_label(demo_workspace.path)
            st.session_state.workspace_confirmed_path=str(demo_workspace.path)
            st.session_state.pop('hydrated_workspace',None)
            st.rerun()
        except (ValueError,OSError) as exc:
            st.error(f'Could not open the full-history demo: {exc}')
    if workspace.state.get('last_saved'):
        st.caption(f'Last save: {workspace.state["last_saved"][:19].replace("T"," ")} UTC')
    st.caption('Uploads are processed on the hosting server in a separate temporary workspace for this browser session. Download results before leaving; sessions may be lost on refresh, sleep or restart.' if HOSTED else 'Prepared data and completed analyses stay on this computer.')

st.markdown('<div class="eyebrow">FORECAST · COMPARE · DECIDE</div>',unsafe_allow_html=True)
st.title('A clearer view of next week.')
st.markdown('<p class="subtitle">Turn product sales into seven-day forecasts, check them against history, and explore a cost-aware stocking decision.</p>',unsafe_allow_html=True)

try:
    data=read_prepared(str(workspace.path),workspace.state['snapshot_id']) if workspace.state.get('snapshot_id') else None
except Exception as exc:
    st.error(f'Workspace could not be reopened: {exc}')
    st.info('Existing files were preserved. Open a different workspace above or restore your complete backup.')
    st.stop()

if not workspace_ready:
    st.info('Step 1: set the '+('Workspace name' if HOSTED else 'Workspace folder')+' in the sidebar and click Use this workspace before choosing or uploading data. Demo buttons select their own separate workspace.')
else:
    with st.expander('2 · Choose data and optional cleaning' if data is None else 'Add or replace a dataset',expanded=data is None):
        left,right=st.columns([1.3,1])
        with left:
            source_mode=st.radio('Data source',['Built-in UK retail demo','Upload a retail dataset'],horizontal=True,key='source_mode')
            clean_choice=st.radio('Would you like ForecastGuard to clean your data first?',
                ['No — analyze the dataset as supplied','Yes — clean before analyzing'],key='clean_choice')
            cleaning=clean_choice.startswith('Yes')
            drop_negative=drop_cancel=True
            drop_zero=False
            if cleaning:
                st.caption('Choose your rules, then provide the raw file. Counts and a cleaned download appear after processing.')
                drop_negative=st.checkbox('Drop rows with negative quantities',value=True)
                drop_cancel=st.checkbox('Drop cancellation invoices (invoice begins with C)',value=True)
                drop_zero=st.checkbox('Drop zero-price rows',value=True)
            if source_mode.startswith('Upload'):
                st.caption('CSV or Excel · 13 complete weeks for point forecasts; 52 for full evaluation · stock/product code, date, integer units required')
                market=st.selectbox('Market to analyze',['All countries','United Kingdom'],key='upload_market')
                locale=st.text_input('Business timezone / local-date interpretation',value='Europe/London')
                currency=st.selectbox('Cost currency',['GBP','USD','EUR','CAD','AUD','Other'],key='upload_currency')
                service_codes=st.checkbox('Exclude known UK service/adjustment codes',value=market=='United Kingdom')
            else:
                market,locale,currency,service_codes='United Kingdom','Europe/London','GBP',True
            settings={'clean':cleaning,'drop_negative':drop_negative,'drop_cancel':drop_cancel,'drop_zero_price':drop_zero,
                'market':market,'timezone':locale,'currency':currency,'exclude_service_codes':service_codes}
            content=None
            name=None
            should_prepare=False
            if source_mode.startswith('Built-in'):
                builtin=ROOT/'data/cleaned_data/online_retail_ii_clean.csv'
                st.caption('online_retail_ii_clean.csv · UK development and demonstration data')
                if st.button('Analyze built-in UK data',type='primary',width='stretch'):
                    if not builtin.exists():
                        st.error('Built-in CSV is missing. Follow README data setup or upload your own compatible file.')
                    else:
                        content=builtin.read_bytes()
                        name=builtin.name
                        should_prepare=True
            else:
                uploaded=st.file_uploader('Upload raw data' if cleaning else 'Upload your dataset — analysis starts automatically',type=['csv','xlsx','xlsm'],key='retail_upload')
                if uploaded is not None:
                    content=uploaded.getvalue()
                    name=uploaded.name
                    intake_key=hash_object({'source':hashlib.sha256(content).hexdigest(),'settings':settings})
                    should_prepare=st.session_state.get('processed_upload')!=intake_key
            if should_prepare:
                try:
                    with st.spinner('Validating, applying your choices, and aggregating daily sales with SQL…'):
                        prepared=prepare(content,name,settings)
                        workspace.prepare(prepared,content,name)
                        workspace.state.setdefault('data_sources',{})[prepared.metadata['snapshot_id']]=(
                            'built_in_uk' if source_mode.startswith('Built-in') else 'upload')
                        workspace.save()
                        if cleaning:
                            st.session_state['cleaned_download']=prepared.cleaned.to_csv(index=False).encode()
                        else:
                            st.session_state.pop('cleaned_download',None)
                        if source_mode.startswith('Upload'):
                            st.session_state['processed_upload']=intake_key
                        st.session_state.pop('result',None)
                        data=prepared
                    try:
                        protocol=make_protocol(data.metadata)
                        demos=examples(data.daily,protocol)
                        if demos:
                            st.session_state['product']=demos[0]
                            st.session_state['origin']=protocol['demo_origin']
                            do_analysis(data,workspace,demos[0])
                        else:
                            st.warning('Data prepared. No initially eligible demonstration product; inspect history and eligibility below.')
                    except ValueError as exc:
                        st.warning(str(exc))
                    st.rerun()
                except Exception as exc:
                    st.error(f'This dataset could not be analyzed: {exc}')
            if st.session_state.get('cleaned_download') is not None:
                st.download_button('Download cleaned transactions',st.session_state.cleaned_download,'retail_cleaned.csv','text/csv')
        with right:
            st.markdown('#### A transparent data handoff')
            st.markdown('''1. **Choose** whether to clean your source file.
    2. **Validate** dates, product codes and quantities.
    3. **Compare** forecasts using earlier weeks only.
    4. **Save** the analysis so you can return instantly.''')
            st.info('Skipping optional cleaning keeps the source unchanged. The analysis target is always positive merchandise-unit sales; returns and cancellations are counted separately and never treated as negative demand.')
            with st.expander('Supported columns'):
                st.code('StockCode / product_id / sku\nInvoiceDate / date / timestamp\nQuantity / quantity / units\nOptional: Invoice, Price, Country, Description',language=None)
                st.caption('Dates use local business days. Missing country is allowed with All countries. Multiple aliases for the same field must be resolved before upload.')

if data is None:
    st.markdown('### From transactions to a decision')
    cols=st.columns(3)
    for col,title,text in zip(cols,['01 · Forecast','02 · Verify','03 · Decide'],[
        'Compare seasonal naive, six smoothing structures, and SARIMA.',
        'Inspect held-out accuracy, uncertainty coverage, and solver diagnostics.',
        'Explore exact inventory choices and reproducible Monte Carlo experiments.']):
        col.markdown(f'<div class="step"><b>{title}</b><p>{text}</p></div>',unsafe_allow_html=True)
    if st.session_state.active_view=='Recording guide':
        st.info('Load the built-in data once, then use the recording checklist below after analysis.')
    st.stop()

try:
    protocol=make_protocol(data.metadata)
except ValueError as exc:
    st.warning(str(exc))
    st.subheader('Prepared sales history')
    st.line_chart(data.daily.groupby('day').units.sum())
    show_table([data.metadata['target_exclusions']])
    st.info('History-only mode: no model winner, predictive distribution, or inventory quantity is manufactured.')
    st.stop()

catalog=data.catalog.copy()
descriptions=dict(zip(catalog['product'],catalog.description.fillna('')))
products=catalog['product'].astype(str).tolist()
initial_examples=examples(data.daily,protocol)
if st.session_state.get('product') not in products:
    st.session_state['product']=initial_examples[0] if initial_examples else products[0]
controls=st.columns([2.5,1.25,1.25])
with controls[0]:
    product=st.selectbox('Product',products,key='product',format_func=lambda p:f'{p} · {descriptions.get(p,"")[:65]}')
with controls[1]:
    st.caption('ANALYSIS PROFILE')
    st.markdown({'short':'**Short-history · point only**','compact':'**Compact evaluation · exploratory**','standard':'**Standard · 26-week blocks**'}[protocol['profile']])
with controls[2]:
    st.caption('PREPARED DATA')
    st.markdown(f'**{data.metadata["source_rows"]:,} transactions**')

if protocol['profile']=='compact':
    st.caption(f'Compact protocol · {protocol["history_weeks"]} initial weeks · {protocol["error_min"]} prior errors minimum · coarse uncertainty tails. Frozen from coverage before scoring; not the original two-year acceptance target.')

identity=(data.metadata['snapshot_id'],product)
if st.session_state.get('analysis_identity')!=identity:
    st.session_state.pop('result',None)
    key=analysis_key(data,product,protocol)
    try:
        saved_result=workspace.load_result(key)
        if saved_result:
            st.session_state.result=saved_result
            st.session_state.analysis_identity=identity
            st.session_state.cache_hit=True
    except ValueError as exc:
        st.warning(f'{exc} Use Recompute explicitly to recover this analysis.')
    if not st.session_state.get('result'):
        try:
            do_analysis(data,workspace,product)
        except ValueError as exc:
            st.warning(str(exc))

result=st.session_state.get('result')
y=None
try:
    y=series_for(data.daily,product,protocol)
except ValueError as exc:
    st.warning(str(exc))
if not result or result['status']!='complete':
    st.warning(result.get('reason','This product is unsupported for the fixed evaluation protocol.') if result else 'No complete analysis is available.')
    if y is not None:
        st.line_chart(y)
    if result and result.get('selection_report'):
        show_table(result['selection_report'])
    if st.button('Recompute analysis'):
        do_analysis(data,workspace,product,force=True)
        st.rerun()
    st.stop()

dataset_source=workspace.state.get('data_sources',{}).get(data.metadata['snapshot_id'])
if (dataset_source=='built_in_uk'
        and st.session_state.get('source_mode')=='Built-in UK retail demo'
        and st.session_state.active_view in ['Forecast','Data & audit']):
    recorded_days=pd.to_datetime(data.daily['day'])
    if not recorded_days.dt.day_of_week.eq(5).any():
        st.info('Saturday recording note: No Saturday transactions appear in this prepared positive-sales '
                'dataset. After a product’s first sale, missing Saturday dates are filled with zeros to '
                'maintain the seven-day calendar. These zeros represent no recorded sales and do not '
                'necessarily mean zero customer demand. The data do not establish the retailer’s '
                'opening hours or invoice-processing schedule.')

if protocol['profile']=='short':
    if st.session_state.active_view=='Forecast':
        st.selectbox('Forecast model',['SN7'],format_func=lambda m:'Seasonal naive · prespecified short-history baseline',disabled=True)
        st.caption('Model comparison requires at least 52 complete weeks. Short-history mode uses one prespecified baseline.')
    render_short(data,result,y,workspace,figure,show_table)
    save_choices(workspace)
    st.stop()

origins=sorted({r['origin'] for r in result['records'] if r['block']=='test' and r['model']==result['winner']}|{protocol['demo_origin']})
if st.session_state.get('origin') not in origins:
    st.session_state.origin=protocol['demo_origin']
origin=st.selectbox('Decision week · Monday–Sunday',origins,key='origin',
    format_func=lambda d:f'{d} → {(pd.Timestamp(d)+pd.Timedelta(days=6)).date()}'+(' · unscored historical demo' if d==protocol['demo_origin'] else ' · held-out replay'))
view=origin_view(result,y,origin)
if view['status']!='ok' and st.session_state.active_view!='Forecast':
    st.warning(view['reason'])
    st.stop()
support=view.get('support',{'status':'unavailable','reason':view.get('reason','Forecast unavailable')})
winner=result['winner']
currency=data.metadata['settings'].get('currency','GBP')
symbol={'GBP':'£','USD':'$','EUR':'€','CAD':'C$','AUD':'A$'}.get(currency,currency+' ')
co,cu=st.session_state.get('applied_costs',(1.,3.))
policies=replay(result,y,co,cu)
good=pd.DataFrame([r for r in policies if r['status']=='ok'])
primary={r['model']:r for r in result['point_metrics']}
selected_mae=primary[winner]['MAE']
base_mae=primary['SN7']['MAE']
page=st.session_state.active_view
display_cutoff=str((pd.Timestamp(origin)-pd.Timedelta(days=1)).date())
st.caption(f'Cutoff: {display_cutoff} · Next 7 local calendar dates · Saved results reopened' if st.session_state.get('cache_hit') else f'Cutoff: {display_cutoff} · Seven calendar days · Analysis saved')

if page=='Overview':
    st.subheader('This week, with the evidence beside it.')
    metrics=st.columns(4)
    metrics[0].metric('Weekly forecast (units)',f'{view["forecast"]["point"]:,.0f}')
    metrics[1].metric('Selected model',winner)
    metrics[2].metric('Held-out MAE (units / week)',f'{selected_mae:,.1f}' if selected_mae is not None else 'Unavailable')
    metrics[3].metric('SARIMA optimizer',(result.get('solver') or 'Unavailable').upper())
    fig=figure('What the model sees, and what comes next','Units / day')
    cut=pd.Timestamp(origin)
    past=y.loc[cut-pd.Timedelta(days=90):cut-pd.Timedelta(days=1)]
    fig.add_trace(go.Scatter(x=past.index,y=past.values,name='Earlier sales',line=dict(color='#9bb4c1',width=1.5)))
    fig.add_trace(go.Scatter(x=pd.date_range(origin,periods=7),y=view['forecast']['daily'],name='Next 7 days · point forecast',mode='lines+markers',line=dict(color='#087f8c',width=3)))
    st.plotly_chart(fig,width='stretch')
    l,r=st.columns([1.2,1])
    with l:
        st.markdown('#### How this recommendation was chosen')
        st.write(f'{MODEL_LABELS[winner]} had the lowest eligible rolling-validation MAE among eight candidates. Test outcomes did not select the winner.')
        if selected_mae is not None and base_mae is not None:
            st.write(f'Held-out MAE: **{selected_mae:,.1f}** versus **{base_mae:,.1f} units/week** for seasonal naive.')
        st.caption('L-BFGS / Powell / Nelder-Mead fit numerical parameters. Validation selects the forecasting structure. Inventory uses an exact quantile.')
    with r:
        st.markdown('#### A decision, with its limits')
        if support['status']=='ok':
            d=decision(support,view['benchmark'],co,cu)
            st.write(f'At {symbol}{co:g} per leftover unit and {symbol}{cu:g} per unmet unit: **stock {d["q_exact"]:,} units**.')
            st.write(f'Weekly 80% interval: **{support["low80"]:,.0f}–{support["high80"]:,.0f} units**.')
        else:
            st.info(support['reason'])
        st.caption('Observed sales proxy demand; stockouts and lost demand are unobserved. These are simulated choices, not verified business savings.')

elif page=='Forecast':
    st.subheader('One complete week. One explicit cutoff.')
    model_options=[winner]+[m for m in protocol['candidates'] if m!=winner]
    if st.session_state.get('forecast_model_identity')!=result['cache_key']:
        st.session_state.forecast_model=winner
        st.session_state.forecast_model_identity=result['cache_key']
    if st.session_state.get('forecast_model') not in model_options:
        st.session_state.forecast_model=winner
    forecast_model=st.selectbox('Forecast model',model_options,key='forecast_model',
        format_func=lambda m:f'{MODEL_LABELS[m]} · {m}'+(' · Best by validation (default)' if m==winner else ''))
    st.caption(f'Best by rolling validation: {MODEL_LABELS[winner]} ({winner}). '
        'Choose another model to explore its predictions for the same decision week. '
        'This preview does not change the selected model or inventory recommendations.')
    with st.spinner('Preparing selected model forecast…'):
        forecast_view=forecast_model_view(result,y,origin,forecast_model)
    if forecast_view['status']!='ok':
        st.warning(f'{MODEL_LABELS[forecast_model]} forecast unavailable: {forecast_view["reason"]}')
    else:
        forecast_row=forecast_view['forecast']
        forecast_support=forecast_view['support']
        st.caption(f'Displaying {MODEL_LABELS[forecast_model]} ({forecast_model}) · cutoff {forecast_row["cutoff"]}')
        c=st.columns(4)
        c[0].metric('Model weekly point',f'{forecast_row["point"]:,.1f}')
        if forecast_support['status']=='ok':
            c[1].metric('Predictive mean',f'{forecast_support["mean"]:,.1f}')
            c[2].metric('Weekly 80% interval',f'{forecast_support["low80"]:,.0f}–{forecast_support["high80"]:,.0f}')
            c[3].metric('Weekly 95% interval',f'{forecast_support["low95"]:,.0f}–{forecast_support["high95"]:,.0f}')
            st.caption(f'{forecast_support["size"]} prior completed errors from {forecast_model} · {forecast_support["distinct"]} distinct demand values · quantile resolution {forecast_support["quantile_resolution"]:.1%} · clipped fraction {forecast_support["clipped_fraction"]:.1%}')
        else:
            st.info('Selected-model uncertainty unavailable: '+forecast_support['reason'])
        if forecast_model!=winner:
            st.caption('Alternative-model preview: intervals use this model’s available earlier calibration/selection errors and any saved test errors. This preview is not a new held-out model ranking.')
        dates=pd.date_range(origin,periods=7)
        fig=figure(f'{MODEL_LABELS[forecast_model]} · daily point forecast','Units / day')
        fig.add_trace(go.Bar(x=dates,y=forecast_row['daily'],name=f'{forecast_model} daily forecast',marker_color='#087f8c'))
        st.plotly_chart(fig,width='stretch')
        st.caption('Uncertainty intervals describe the weekly total, not individual daily bars.')
        show_table([{'date':str(d.date()),'forecast_units':v} for d,v in zip(dates,forecast_row['daily'])])
    st.info('The final demonstration week is historical and remains unscored because it is only partly observed or beyond the file. No forecast here refers to the current calendar year.')

elif page=='Model comparison':
    st.subheader('Choose on validation. Report on held-out weeks.')
    st.caption('Primary: MAE = mean absolute weekly error. Secondary: RMSE = square root of mean squared weekly error. Lower is better; equal weight per complete week.')
    st.markdown('#### Validation · all eight candidates')
    show_table(result['selection_report'])
    st.markdown('#### Final test · selected method versus seasonal naive')
    show_table(result['point_metrics'])
    st.markdown('#### Weekly uncertainty · common supported test weeks')
    show_table(result['distribution_metrics'])
    st.caption('Coverage includes endpoints. CRPS uses the full rounded/clipped empirical distribution; lower is better. Short samples do not establish nominal calibration.')
    records=pd.DataFrame(result['records'])
    test=records.loc[records.block.eq('test')]
    fig=figure('Held-out weekly sales and forecasts')
    actual=test.drop_duplicates('origin')
    fig.add_trace(go.Scatter(x=actual.origin,y=actual.actual,name='Observed sales',line=dict(color='#142d3d')))
    seen=set()
    for name,color in [(winner,'#087f8c'),('SN7','#d49649')]:
        if name in seen:
            continue
        seen.add(name)
        part=test.loc[test.model.eq(name) & test.status.eq('ok')]
        fig.add_trace(go.Scatter(x=part.origin,y=part.point,name=name,line=dict(color=color)))
    st.plotly_chart(fig,width='stretch')
    with st.expander('SARIMA optimizer diagnostics and separate test comparison',expanded=False):
        st.write('Solvers are checked on initial-training data only. Among converged finite fits, select by comparable likelihood with a fixed preference tolerance. The solver is frozen before calibration. This is a bounded diagnostic, not a universal best-optimizer claim.')
        show_table(result['optimizer_report'])
        show_table(result['sarima_test_metrics'])
        st.caption('SARIMA is an additional prespecified comparator; its failures do not remove weeks from the primary selected-versus-baseline comparison.')
    with st.expander('Fit warnings, failures, and daily projections'):
        issues=records.loc[records.status.ne('ok') | records.warnings.ne('') | records.projected_days.gt(0)]
        st.write(f'{len(issues)} records with warnings, failure, ineligibility, or projection.')
        st.dataframe(issues.drop(columns=['daily'],errors='ignore'),hide_index=True,width='stretch')

elif page=='Inventory lab':
    st.subheader('A stocking quantity that reflects your costs.')
    with st.form('inventory_costs'):
        a,b,c=st.columns([1,1,1])
        a.number_input(f'Leftover penalty ({currency} / unit)',value=float(co),key='overage',step=.25)
        b.number_input(f'Unmet-demand penalty ({currency} / unit)',value=float(cu),key='underage',step=.25)
        submitted=c.form_submit_button('Compare policies',type='primary',width='stretch')
    if submitted:
        try:
            if support['status']=='ok':
                decision(support,view['benchmark'],st.session_state.overage,st.session_state.underage)
            elif not np.isfinite([st.session_state.overage,st.session_state.underage]).all() or min(st.session_state.overage,st.session_state.underage)<=0:
                raise ValueError('Costs must be finite and strictly positive')
            st.session_state['applied_costs']=(float(st.session_state.overage),float(st.session_state.underage))
            save_choices(workspace)
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    if (st.session_state.get('overage',co),st.session_state.get('underage',cu))!=(co,cu):
        st.caption('Unapplied cost edits · displayed results use the last valid submitted costs.')
    if support['status']!='ok':
        st.warning(support['reason'])
    else:
        d=decision(support,view['benchmark'],co,cu)
        m=st.columns(4)
        m[0].metric('Exact recommended stock',f'{d["q_exact"]:,} units')
        m[1].metric('Eight-week benchmark',f'{d["q_benchmark"]:,} units')
        m[2].metric('Critical ratio',f'{d["alpha"]:.1%}')
        m[3].metric('Conditional expected cost',f'{symbol}{d["optimized"]["cost"]:,.2f}')
        show_table([{'policy':name,'quantity':q,**stats} for name,q,stats in [
            ('Exact quantile',d['q_exact'],d['optimized']),('Eight-week mean',d['q_benchmark'],d['benchmark'])]])
        if d['tail_warning']:
            st.warning('This cost ratio selects an empirical tail/extreme support value. No tail beyond observed errors is modeled.')
        st.caption('Exact quantile minimizes expected linear leftover/unmet cost under this empirical distribution. This mechanical modeled advantage is not independent evidence of real savings.')
        st.markdown('#### Historical paired policy replay')
        if not good.empty:
            delta=good.paired_difference.mean()
            st.metric('Mean benchmark minus optimized simulated cost',f'{symbol}{delta:,.2f} / week')
            st.caption('Positive favors the optimized policy. Negative results are retained. Both quantities were selected before the same weekly sales outcome.')
            fig=figure('Cumulative simulated costs',f'Simulated cost ({currency})')
            for col,label,color in [('optimized_cost','Exact policy','#087f8c'),('benchmark_cost','Eight-week benchmark','#d49649')]:
                fig.add_trace(go.Scatter(x=good.origin,y=good[col].cumsum(),name=label,line=dict(color=color,width=2)))
            st.plotly_chart(fig,width='stretch')
            with st.expander(f'All {len(policies)} planned policy weeks · {len(policies)-len(good)} withheld'):
                show_table(policies)
        st.info('Simulation using observed sales as a demand proxy. Stockouts and lost demand are unobserved; results are not verified business savings.')
        with st.expander('Monte Carlo experiment · numerical accuracy',expanded=False):
            st.caption('100 / 1,000 / 10,000 draws · 100 independent repetitions · paired policies · exact recommendation remains unchanged.')
            seed=int(st.number_input('Experiment seed',min_value=0,value=615,step=1,key='experiment_seed'))
            config_key=hash_object({'analysis':result['cache_key'],'origin':origin,'co':co,'cu':cu,'seed':seed,'kind':'MC-display'})
            if st.button('Run Monte Carlo experiment',type='primary'):
                with st.spinner('Comparing sampled expectations and sampled optima with exact answers…'):
                    st.session_state['mc_display']=(config_key,run_mc(workspace,result,origin,support,view['benchmark'],co,cu,seed))
                save_choices(workspace)
            pair=st.session_state.get('mc_display')
            if not pair or pair[0]!=config_key:
                saved_mc=workspace.load_experiment(hash_object(mc_settings(result,origin,support,co,cu,seed)))
                if saved_mc:
                    pair=(config_key,saved_mc)
            if pair and pair[0]==config_key:
                mc=pair[1]
                show_table(mc['summary'])
                selected=pd.DataFrame(mc['summary'])
                selected=selected.loc[selected.policy.eq('paired_difference') & selected.metric.eq('cost')]
                fig=figure('Monte Carlo variability versus exact expected difference',f'Conditional expected difference ({currency})')
                fig.add_trace(go.Scatter(x=selected.B,y=selected.estimate_mean,mode='lines+markers',name='Mean ± repetition SD',
                    error_y=dict(type='data',array=selected.across_rep_SD),line=dict(color='#087f8c')))
                fig.add_hline(y=selected.exact.iloc[0],line_dash='dash')
                fig.update_xaxes(type='log',title='Draws per repetition')
                st.plotly_chart(fig,width='stretch')
                opt=pd.DataFrame(mc['optima'])
                show_table(opt.groupby('B',as_index=False).agg(mean_regret=('regret','mean'),max_regret=('regret','max'),mean_q_MC=('q_MC','mean')))
                st.download_button('Download Monte Carlo results',json.dumps(mc,indent=2),'monte_carlo.json','application/json')
            st.caption('Monte Carlo SE is numerical sampling error conditional on the model. More draws do not add demand evidence or fix poor forecasts.')
        with st.expander('Optional paired block bootstrap'):
            st.caption('Requires at least 20 complete consecutive paired test weeks; compact-demo histories are explicitly unavailable.')
            if st.button('Bootstrap policy comparison'):
                boot=run_bootstrap(workspace,result,policies,co,cu)
                if boot['status']=='unavailable':
                    st.info(boot['reason'])
                else:
                    show_table(boot['summary'])
                    st.download_button('Download bootstrap results',json.dumps(boot,indent=2),'bootstrap.json','application/json')
                    st.caption('Exploratory intervals assume sufficiently stable short-memory weekly differences; model-fitting/selection uncertainty is not propagated.')

elif page=='Reliability':
    st.subheader('Review a shift in forecast bias.')
    mon=result['monitor']
    if mon['status']!='ok':
        st.info(mon['reason'])
    else:
        c=st.columns(3)
        c[0].metric('Pre-test mean signed error',f'{mon["mu_ref"]:,.1f}')
        c[1].metric('Fixed review threshold',f'±{mon["H"]:,.1f}')
        c[2].metric('Completed-week review signals',sum(r['alert'] for r in mon['records']))
        fig=figure('Centered EWMA · outcomes enter only after a week ends','Centered signed-error EWMA')
        values=pd.DataFrame(mon['records'])
        fig.add_trace(go.Scatter(x=values.available_on,y=values.ewma,name='EWMA',line=dict(color='#087f8c',width=2)))
        for level in [mon['H'],-mon['H']]:
            fig.add_hline(y=level,line_dash='dash',line_color='#d49649')
        alerts=values.loc[values.alert]
        fig.add_trace(go.Scatter(x=alerts.available_on,y=alerts.ewma,mode='markers',name='Review signal',marker=dict(color='#c46448',size=10)))
        st.plotly_chart(fig,width='stretch')
        st.caption(f'λ = 0.2 · {mon["reference_n"]} pre-test errors · positive errors mean underprediction. Review limits are empirical and do not guarantee a 5% false-alarm rate. Alerts do not trigger automatic model reselection.')
        show_table(mon['records'])

elif page=='Data & audit':
    st.subheader('Every result has a traceable input.')
    st.write(f'**Source:** {data.metadata["source_name"]} · **market:** {data.metadata["settings"].get("market")} · **currency:** {currency}')
    st.code(data.metadata['source_sha256'],language=None)
    st.markdown('#### Optional source cleaning')
    show_table(data.metadata['cleaning'] or [{'status':'Skipped — source was not transformed'}])
    st.markdown('#### Mandatory positive-sales target exclusions')
    show_table([{'reason':k,'rows':v} for k,v in data.metadata['target_exclusions'].items()])
    st.caption('Counts are mutually exclusive after optional cleaning. Within-sheet duplicate-looking transactions are retained; matched cross-sheet overlap is audited separately.')
    st.markdown('#### Frozen chronological protocol')
    show_table([{'block':k,'start':v[0],'end':v[1]} for k,v in protocol['blocks'].items()])
    st.caption(protocol['note'])
    with st.expander('SQL used for daily aggregation'):
        st.code(data.metadata['sql'],language='sql')
    with st.expander('Environment, protocol and full provenance'):
        st.json({'protocol':protocol,'audit':data.metadata,'environment':result['environment'],
            'implementation_hash':result['implementation_hash'],'runtime_seconds':result['runtime_seconds']})
    st.download_button('Download reproducible analysis bundle',export_bundle(result,policies),f'forecastguard_{product}.zip','application/zip',type='primary')
    if st.button('Recompute this product explicitly'):
        do_analysis(data,workspace,product,force=True)
        st.rerun()

elif page=='Recording guide':
    st.subheader('A real demo, ready for your screen recording.')
    st.success('This workspace contains computed results. Views and valid cost changes reuse them without refitting.')
    st.markdown('''**Before recording**
- Use a 1440 × 900 or larger window and a readable zoom level.
- Analyze the built-in dataset once. Reopen this workspace to verify saved results.
- Record a 30-second microphone test; check playback before the final take.

**Suggested 6–8 minute route**
1. **Problem · 45 seconds:** explain who needs a weekly forecast and cost-aware stocking quantity.
2. **Overview + Forecast · 90 seconds:** show the real product, cutoff, next-week point forecast and weekly uncertainty.
3. **Model comparison · 60 seconds:** show validation selection, the untouched-by-selection test period, and the SARIMA solver diagnostics.
4. **Inventory lab · 90 seconds:** change costs, compare policies, and show one seeded Monte Carlo experiment. Retain any negative simulated cost difference.
5. **Agentic workflow · 90 seconds:** switch to the actual Codex chat and show a concrete problem, a fix, and the automated verification. Do not invent multiple-agent work or human checks that did not happen.
6. **Limitations · 45 seconds:** explain the compact history, coarse uncertainty tails, and sales-as-demand assumption.

**Submission checklist**
- At least 3 minutes; aim for 5–10 with audible narration and captions.
- Software footage must come from this running app; do not substitute generated mockups.
- Host on public/unlisted YouTube or U-M Drive shared with the University of Michigan as Viewer.
- Submit the video URL and repository URL in their separate Canvas assignments.
- Test audience access, and keep the video accessible through December 31, 2026.
- Deadline from the supplied course pages: December 17, 2026, 3:30 PM Eastern.''')
    st.caption('This guide supports a recording; it is not a prerecorded video or a completed Canvas submission.')

st.divider()
st.caption('ForecastGuard · Retail datasets, with a UK development focus · Past-only fits · Equal-weight complete weeks · '+('Temporary session workspace' if HOSTED else 'Local saved workspace'))
# Save navigation/product/origin without overwriting pending cost edits.
current={k:st.session_state.get(k) for k in ['product','origin','active_view','experiment_seed'] if k in st.session_state}
previous=workspace.state.get('choices',{})
if any(previous.get(k)!=v for k,v in current.items()):
    save_choices(workspace)

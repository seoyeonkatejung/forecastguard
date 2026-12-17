"""Explicitly point-only Streamlit presentation for 13–51 complete weeks."""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .workspace import export_bundle


def render_short(data, result: dict, y: pd.Series, workspace, figure, show_table) -> None:
    """Keep unavailable inference out of every view, not only behind a tooltip."""
    protocol=result['protocol']
    row=result['next_forecast']
    origin=protocol['demo_origin']
    st.session_state['origin']=origin
    page=st.session_state.active_view
    preview=result['preview_metrics']
    st.warning('Short-history mode · point forecast only. No validation-selected model, independent test, prediction intervals, or cost-based stock recommendation.')
    st.caption(f'{protocol["complete_weeks"]} complete dataset weeks · product requires 13 prior weeks and 7 active weeks · cutoff {row["cutoff"]} · forecast {origin} to {(pd.Timestamp(origin)+pd.Timedelta(days=6)).date()}. Any partial trailing week is excluded from fitting and scoring.')
    if page in ['Overview','Forecast']:
        st.subheader('A next-week baseline, with limited evidence.')
        metrics=st.columns(3)
        metrics[0].metric('Weekly forecast (units)',f'{row["point"]:,.0f}')
        metrics[1].metric('Method','Seasonal naive')
        metrics[2].metric('Completed rolling checks',preview['scored_weeks'])
        st.write('The forecast repeats the last complete week’s seven daily sales. This baseline is chosen in advance; no automatic model or optimizer selection is claimed.')
        fig=figure('Earlier daily sales and the next seven point forecasts','Units / day')
        past=y.loc[pd.Timestamp(origin)-pd.Timedelta(days=91):pd.Timestamp(origin)-pd.Timedelta(days=1)]
        fig.add_trace(go.Scatter(x=past.index,y=past.values,name='Earlier sales',line=dict(color='#9bb4c1')))
        dates=pd.date_range(origin,periods=7)
        fig.add_trace(go.Scatter(x=dates,y=row['daily'],name='Next week · point only',mode='lines+markers',line=dict(color='#087f8c',width=3)))
        st.plotly_chart(fig,width='stretch')
        if page=='Forecast':
            show_table([{'date':str(d.date()),'forecast_units':v} for d,v in zip(dates,row['daily'])])
        st.info(result['uncertainty']['reason'])
        if preview['scored_weeks']==0:
            st.write('At exactly 13 weeks, all 13 weeks provide the initial history. No later complete week is available to check a 13-week-trained forecast, so accuracy is unavailable—not zero.')
        else:
            st.write(f'{preview["scored_weeks"]} descriptive rolling checks are available in Model comparison. Their errors do not establish future accuracy or interval coverage.')
    elif page=='Model comparison':
        st.subheader('Limited rolling checks · no model search')
        show_table([preview])
        st.info('There is no held-out final-test score or comparison of eight fitted candidates in this mode. The latest up to eight eligible weekly checks describe the prespecified baseline only.')
        if result['records']:
            show_table([{k:v for k,v in r.items() if k!='daily'} for r in result['records']])
        else:
            st.write('MAE and RMSE are unavailable because there are no completed eligible checks.')
    elif page=='Inventory lab':
        st.subheader('Inventory recommendations are withheld')
        st.info(result['uncertainty']['reason'])
        st.write('The point forecast alone does not specify demand variability or its tails. The app therefore provides no exact stocking recommendation, expected cost, policy simulation, Monte Carlo experiment, or bootstrap in short-history mode.')
        st.caption('With 52+ complete weeks, the full workflow can assess support and eligibility separately.')
    elif page=='Reliability':
        st.subheader('Reliability evidence is limited')
        st.info(result['monitor']['reason'])
        st.write('A few rolling errors cannot establish calibrated uncertainty or a dependable false-alarm rate. No EWMA review limits are fabricated.')
    elif page=='Data & audit':
        st.subheader('Short-history audit and reproducibility')
        st.write(f'Source: **{data.metadata["source_name"]}** · model: **prespecified seasonal naive**')
        show_table([{'block':k,'start':v[0],'end':v[1]} for k,v in protocol['blocks'].items()])
        show_table([{'reason':k,'rows':v} for k,v in data.metadata['target_exclusions'].items()])
        st.code(data.metadata['sql'],language='sql')
        st.json({'protocol':protocol,'uncertainty':result['uncertainty'],'preview':preview,
            'audit':data.metadata,'environment':result['environment']})
        st.download_button('Download short-history analysis bundle',export_bundle(result),f'forecastguard_short_{result["product"]}.zip','application/zip')
    elif page=='Recording guide':
        st.subheader('Recording a short-history example')
        st.markdown('''1. Show the dataset coverage and the **Short-history · point only** label.
2. Show the next-week point forecast and explain that it repeats the previous seven days.
3. At 13 weeks, show unavailable accuracy; with 14–51 weeks, show the small descriptive rolling-check count.
4. Show that intervals and inventory recommendations are withheld, rather than presented as validated.
5. Explain that eight-model selection and a separate final test require the 52+ week full workflow.

Use actual software footage. The course video should be at least 3 minutes, preferably 5–10, and explain the tool, agentic workflow and verification.''')
    st.caption('Short-history forecasts assume continuing weekly patterns and complete recording; sales may be censored by stock availability. More data are needed to assess accuracy and uncertainty.')

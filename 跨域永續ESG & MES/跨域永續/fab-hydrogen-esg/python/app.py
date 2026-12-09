"""半導體廠餘氫回收與低碳能源評估系統（Streamlit）：streamlit run app.py"""
from dataclasses import replace
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from esg.constants import ENERGY, H2_PATHS, K
from esg.model import RecoveryInput, recovery, sensitivity, grid_scenarios, electrolysis_ef, break_even_grid
from esg.simulation import FabSimulator

st.set_page_config(page_title='半導體廠餘氫回收 ESG 評估', layout='wide')
st.title('半導體廠餘氫回收與低碳能源評估系統')
st.caption('跨域永續發展課程延伸｜Python（pandas、Plotly、Streamlit）｜資工系 4B 張育嘉')
FONT = dict(family='Microsoft JhengHei, Noto Sans CJK TC, sans-serif')
COL = {'非再生': '#9aa5b1', '生質': '#b45309', '再生': '#0f766e'}
t1, t2, t3, t4 = st.tabs(['能源比較', '製氫途徑', '餘氫回收試算與敏感度', '智慧工廠監測模擬'])

with t1:
    e = ENERGY.sort_values('中位數')
    fig = go.Figure(go.Bar(y=e['能源'], x=e['中位數'], orientation='h', marker_color=[COL[c] for c in e['類別']],
                           error_x=dict(type='data', symmetric=False, array=e['最大'] - e['中位數'], arrayminus=e['中位數'] - e['最小']),
                           text=e['中位數'], textposition='outside'))
    fig.add_vline(x=K['GRID_EF_ALL'] * 1000, line_dash='dash', line_color='#dc2626', annotation_text='台電 114 年 467')
    fig.update_layout(height=430, font=FONT, title='各能源生命週期排放（g CO2e/kWh，IPCC AR5 中位數，誤差線為最小–最大）')
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(ENERGY.drop(columns='id'), hide_index=True, use_container_width=True)

with t2:
    g = st.slider('電力排碳係數（kg CO2e/kWh）', 0.0, 0.8, K['GRID_EF'], 0.001)
    rows = pd.concat([H2_PATHS.assign(值=(H2_PATHS['下限'] + H2_PATHS['上限']) / 2),
                      pd.DataFrame([dict(途徑='台灣電網電解（本頁計算）', 值=electrolysis_ef(g), 出處='耗電 55 kWh/kg × 電力係數')])])
    fig = go.Figure(go.Bar(x=rows['值'], y=rows['途徑'], orientation='h', text=rows['值'].round(1), textposition='outside',
                           marker_color=['#6b7280', '#9aa5b1', '#0f766e', '#1d64c8']))
    fig.update_layout(height=320, font=FONT, title='製氫途徑排放強度（kg CO2e/kg H2）')
    st.plotly_chart(fig, use_container_width=True)
    ef = electrolysis_ef(g)
    (st.error if ef > K['GREY_H2'] else st.success)(
        f'以此電力係數電解製氫，排放 {ef:.1f} kg CO2e/kg，{"高於" if ef > K["GREY_H2"] else "已低於"}灰氫 {K["GREY_H2"]:g}。'
        f'電力排碳係數需低於 {break_even_grid():.2f}，電解氫才比灰氫低碳：氫氣是否低碳，取決於電力來源。')

with t3:
    c1, c2 = st.columns([1, 2])
    with c1:
        p = RecoveryInput(
            flow_lpm=st.slider('餘氫流量（L/min）', 1_000, 300_000, 280_000, 1_000),
            recovery=st.slider('回收率（%）', 50, 98, 80) / 100,
            uptime=st.slider('年運轉率（%）', 50, 100, 95) / 100,
            purify_kwh=st.slider('純化耗電（kWh/kg，假設）', 0.0, 10.0, 2.0, 0.1),
            fc_eff=st.slider('燃料電池效率（%，假設）', 30, 65, 50) / 100,
            grid_ef=st.slider('電力排碳係數（kg/kWh）', 0.0, 0.8, 0.466, 0.001))
    with c2:
        r = recovery(p)
        m1, m2, m3 = st.columns(3)
        m1.metric('年回收氫氣（公噸）', f"{r['kg'] / 1000:,.0f}")
        m2.metric('回用製程減碳（公噸 CO2e）', f"{r['reuse_co2'] / 1000:,.0f}")
        m3.metric('燃料電池發電減碳（公噸 CO2e）', f"{r['power_co2'] / 1000:,.0f}")
        st.write(f"回用製程的減碳量約為發電的 **{r['reuse_co2'] / max(r['power_co2'], 1e-9):.2f} 倍**："
                 f"每公斤氫回用可避免 {K['GREY_H2']:g} kg CO2e，拿去發電只能產生 {K['H2_LHV'] * p.fc_eff:.1f} 度電、"
                 f"避免 {K['H2_LHV'] * p.fc_eff * p.grid_ef:.2f} kg CO2e。")
        s = sensitivity(p)
        fig = go.Figure()
        for _, row in s.iterrows():
            lo, hi = sorted([row['低值結果'], row['高值結果']])
            fig.add_trace(go.Bar(y=[row['參數']], x=[hi - lo], base=[lo], orientation='h', marker_color='#1d64c8', showlegend=False,
                                 hovertemplate=f"{row['參數']}：{row['低值']:g}～{row['高值']:g}<br>%{{base:,.0f}}～%{{x:,.0f}}<extra></extra>"))
        fig.add_vline(x=s.attrs['base'], line_color='#333')
        fig.update_layout(height=360, font=FONT, title='敏感度分析：回用製程年減碳量（公噸），每次只改一個參數到上下限')
        st.plotly_chart(fig, use_container_width=True)
        gs = grid_scenarios(base=p)
        fig = go.Figure([go.Bar(name='回用製程', x=gs['電力排碳係數'].astype(str), y=gs['回用製程減碳_t'], marker_color='#0f766e'),
                         go.Bar(name='燃料電池發電', x=gs['電力排碳係數'].astype(str), y=gs['燃料電池發電減碳_t'], marker_color='#1d64c8')])
        fig.update_layout(height=320, font=FONT, barmode='group', title='電網低碳化情境：電網越乾淨，發電的減碳價值越低', xaxis=dict(title='電力排碳係數', type='category'))
        st.plotly_chart(fig, use_container_width=True)

with t4:
    c1, c2 = st.columns([1, 3])
    with c1:
        hours = st.slider('模擬時數', 1, 24, 12)
        mode = st.radio('回收氫氣用途', ['回用製程', '燃料電池發電'], horizontal=True)
        fault_at = st.slider('純化器故障時刻（開始後第幾小時，0 = 不注入）', 0, 23, 2)
        down = st.checkbox('EPI-01 保養停機 2 小時（第 6 小時起）', True)
        seed = st.number_input('隨機種子', 0, 9999, 7)
    sim = FabSimulator(seed=int(seed), mode='reuse' if mode == '回用製程' else 'power')
    for h in range(hours):
        if fault_at and h == fault_at: sim.inject_fault(30)
        if down and h == 6: sim.set_down('EPI-01')
        if down and h == 8: sim.set_down('EPI-01', False)
        sim.run(60)
    df, k = sim.frame(), sim.kpi()
    with c2:
        m = st.columns(5)
        m[0].metric('累計用電', f"{k['累計用電_kWh']:,.0f} kWh"); m[1].metric('範疇二排放', f"{k['範疇二排放_kg']:,.0f} kg")
        m[2].metric('回收氫氣', f"{k['回收氫氣_kg']:,.1f} kg"); m[3].metric('送焚燒', f"{k['送焚燒_kg']:,.1f} kg"); m[4].metric('避免排放', f"{k['避免排放_kg']:,.0f} kg")
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08, subplot_titles=['總功率 kW', '餘氫流量與回收量 L/min', '純化器純度 %'])
        fig.add_trace(go.Scatter(x=df.time, y=df.kw, line=dict(color='#1d64c8'), name='功率'), 1, 1)
        fig.add_trace(go.Scatter(x=df.time, y=df.h2_lpm, line=dict(color='#9aa5b1'), name='餘氫'), 2, 1)
        fig.add_trace(go.Scatter(x=df.time, y=df.rec_kg / K['H2_DENSITY'] * 1000, line=dict(color='#0f766e'), name='回收'), 2, 1)
        fig.add_trace(go.Scatter(x=df.time, y=df.purity, line=dict(color='#d97706'), name='純度'), 3, 1)
        fig.add_hline(y=99.99, line_dash='dash', line_color='#dc2626', row=3, col=1)
        fig.update_layout(height=620, font=FONT, showlegend=False)
        fig.update_xaxes(nticks=12)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(sim.event_log().query('腳本 != "B.1／A.1"'), hide_index=True, use_container_width=True)
        st.download_button('下載模擬資料 CSV', df.to_csv(index=False).encode('utf-8-sig'), 'simulation.csv')

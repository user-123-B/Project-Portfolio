"""產生分析表格（CSV）與圖表（PNG）：python scripts/make_report.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from esg.constants import ENERGY, K
from esg.model import RecoveryInput, recovery, sensitivity, grid_scenarios, electrolysis_ef, break_even_grid
from esg.simulation import FabSimulator

matplotlib.rcParams['font.sans-serif'] = ['Microsoft JhengHei', 'Noto Sans CJK TC', 'DejaVu Sans']; matplotlib.rcParams['axes.unicode_minus'] = False
FIG, DATA = os.path.join(ROOT, 'figures'), os.path.join(ROOT, 'data')
os.makedirs(FIG, exist_ok=True); os.makedirs(DATA, exist_ok=True)
COL = {'非再生': '#9aa5b1', '生質': '#b45309', '再生': '#0f766e'}

# 1. 能源生命週期排放
e = ENERGY.sort_values('中位數')
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(e['能源'], e['中位數'], color=[COL[c] for c in e['類別']])
ax.errorbar(e['中位數'], e['能源'], xerr=[e['中位數'] - e['最小'], e['最大'] - e['中位數']], fmt='none', ecolor='#333', capsize=3)
ax.axvline(K['GRID_EF_ALL'] * 1000, color='#dc2626', ls='--'); ax.text(K['GRID_EF_ALL'] * 1000 + 8, 0, '台電 114 年 467', color='#dc2626')
ax.set_xlabel('g CO2e/kWh（IPCC AR5 中位數，誤差線為最小–最大）'); ax.set_title('各能源生命週期排放')
fig.savefig(os.path.join(FIG, '1_energy.png'), dpi=150, bbox_inches='tight')

# 2. 電力排碳係數 vs. 電解氫排放
g = np.linspace(0, 0.7, 50)
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(g, electrolysis_ef(g), color='#1d64c8', label='電網電解氫（55 kWh/kg）')
ax.axhspan(10, 12, color='#9aa5b1', alpha=.35, label='灰氫 10–12')
ax.axvline(break_even_grid(), color='#0f766e', ls='--', label=f'損益平衡 {break_even_grid():.2f} kg/kWh')
ax.axvline(K['GRID_EF'], color='#dc2626', ls=':', label=f'台灣 114 年 {K["GRID_EF"]}')
ax.set_xlabel('電力排碳係數（kg CO2e/kWh）'); ax.set_ylabel('kg CO2e / kg H2'); ax.legend(); ax.set_title('電解氫何時比灰氫低碳？')
fig.savefig(os.path.join(FIG, '2_breakeven.png'), dpi=150, bbox_inches='tight')

# 3. 敏感度（龍捲風圖）
s = sensitivity()
fig, ax = plt.subplots(figsize=(8, 4))
base = s.attrs['base']
for i, r in s.iterrows():
    lo, hi = sorted([r['低值結果'], r['高值結果']])
    ax.barh(i, hi - lo, left=lo, color='#1d64c8')
    ax.text(hi + 300, i, f"{r['低值']:g} ～ {r['高值']:g}", va='center', fontsize=8)
ax.set_xlim(s[['低值結果', '高值結果']].min().min() * 0.95, s[['低值結果', '高值結果']].max().max() * 1.12)
ax.axvline(base, color='#333'); ax.set_yticks(range(len(s))); ax.set_yticklabels(s['參數'])
ax.set_xlabel('回用製程年減碳量（公噸 CO2e）'); ax.set_title(f'敏感度分析（基準 {base:,.0f} 公噸）')
fig.savefig(os.path.join(FIG, '3_sensitivity.png'), dpi=150, bbox_inches='tight')
s.to_csv(os.path.join(DATA, 'sensitivity.csv'), index=False, encoding='utf-8-sig')

# 4. 電網低碳化情境
gs = grid_scenarios(); gs.to_csv(os.path.join(DATA, 'grid_scenarios.csv'), index=False, encoding='utf-8-sig')
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(gs)); w = 0.38
ax.bar(x - w / 2, gs['回用製程減碳_t'], w, label='回用製程', color='#0f766e'); ax.bar(x + w / 2, gs['燃料電池發電減碳_t'], w, label='燃料電池發電', color='#1d64c8')
ax.set_xticks(x); ax.set_xticklabels([f'{v:g}' for v in gs['電力排碳係數']]); ax.set_xlabel('電力排碳係數（kg CO2e/kWh）')
ax.set_ylabel('年減碳量（公噸）'); ax.legend(); ax.set_title('電網越乾淨，餘氫拿去發電的價值越低')
fig.savefig(os.path.join(FIG, '4_grid_scenarios.png'), dpi=150, bbox_inches='tight')

# 5. 一天的工廠模擬（10:00 注入純化器故障、14:00 EPI-01 保養）
sim = FabSimulator(seed=7)
sim.run(120); sim.inject_fault(30); sim.run(240); sim.set_down('EPI-01'); sim.run(120); sim.set_down('EPI-01', False); sim.run(240)
df = sim.frame(); df.to_csv(os.path.join(DATA, 'simulation_12h.csv'), index=False, encoding='utf-8-sig')
sim.event_log().to_csv(os.path.join(DATA, 'simulation_events.csv'), index=False, encoding='utf-8-sig')
fig, axs = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
axs[0].plot(df.minute / 60, df.kw, color='#1d64c8'); axs[0].set_ylabel('總功率 kW'); axs[0].set_title('12 小時監測模擬：10:00 純化器故障 30 分鐘、14:00 EPI-01 保養 2 小時')
axs[1].plot(df.minute / 60, df.h2_lpm, color='#9aa5b1', label='餘氫流量'); axs[1].plot(df.minute / 60, df.rec_kg / K['H2_DENSITY'] * 1000, color='#0f766e', label='回收量')
axs[1].set_ylabel('L/min'); axs[1].set_xlabel('時刻（時）'); axs[1].legend()
fig.savefig(os.path.join(FIG, '5_simulation.png'), dpi=150, bbox_inches='tight')

r = recovery(RecoveryInput())
print(f"預設情境：年回收 {r['kg'] / 1000:,.0f} 公噸氫；回用減碳 {r['reuse_co2'] / 1000:,.0f} 公噸、發電減碳 {r['power_co2'] / 1000:,.0f} 公噸（{r['reuse_co2'] / r['power_co2']:.2f} 倍）")
print('模擬 KPI：', {k: round(v, 2) for k, v in sim.kpi().items()})
print(s.to_string(index=False))

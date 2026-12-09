"""計算模型：電解製氫排放、損益平衡電力係數、餘氫回收試算、敏感度分析"""
from dataclasses import dataclass, asdict, replace
import pandas as pd
from .constants import K


def electrolysis_ef(grid_ef: float, kwh_per_kg: float = K['ELECTROLYSIS_KWH']) -> float:
    """電網電解製氫排放 = 耗電 × 電力排碳係數（kg CO2e/kg H2）"""
    return grid_ef * kwh_per_kg


def break_even_grid(kwh_per_kg: float = K['ELECTROLYSIS_KWH'], grey: float = K['GREY_H2']) -> float:
    """電力排碳係數低於此值時，電解氫才比灰氫低碳"""
    return grey / kwh_per_kg


@dataclass(frozen=True)
class RecoveryInput:
    flow_lpm: float = 280_000      # 餘氫流量（標準公升／分）
    recovery: float = 0.80         # 回收率
    uptime: float = 0.95           # 年運轉率
    purify_kwh: float = K['PURIFY_KWH']
    fc_eff: float = K['FC_EFF']
    grid_ef: float = K['GRID_EF']
    grey: float = K['GREY_H2']


def recovery(p: RecoveryInput) -> dict:
    """每年可回收的氫氣，以及「回用製程」與「燃料電池發電」兩種用途的減碳量（kg CO2e）"""
    minutes = 525_600 * p.uptime
    kg_raw = p.flow_lpm / 1000 * K['H2_DENSITY'] * minutes
    kg = kg_raw * p.recovery
    purify_kwh = kg * p.purify_kwh
    purify_co2 = purify_kwh * p.grid_ef
    reuse_co2 = kg * p.grey - purify_co2                 # 回用：少買等量灰氫
    fc_kwh = kg * K['H2_LHV'] * p.fc_eff
    power_co2 = fc_kwh * p.grid_ef - purify_co2           # 發電：替代電網用電
    return dict(kg_raw=kg_raw, kg=kg, purify_kwh=purify_kwh, purify_co2=purify_co2,
                reuse_co2=reuse_co2, fc_kwh=fc_kwh, power_co2=power_co2)


SENS_RANGES = {   # 參數: (低, 高, 中文名稱)
    'flow_lpm': (200_000, 300_000, '餘氫流量'),
    'recovery': (0.6, 0.95, '回收率'),
    'uptime': (0.85, 0.99, '年運轉率'),
    'purify_kwh': (0.5, 5.0, '純化耗電'),
    'grid_ef': (0.3, 0.6, '電力排碳係數'),
    'grey': (10.0, 12.0, '灰氫排放強度'),
}


def sensitivity(base: RecoveryInput = RecoveryInput(), target: str = 'reuse_co2') -> pd.DataFrame:
    """單一參數敏感度（龍捲風圖資料）：每次只改一個參數到上下限，其他維持基準值"""
    b = recovery(base)[target]
    rows = []
    for k, (lo, hi, name) in SENS_RANGES.items():
        vlo = recovery(replace(base, **{k: lo}))[target]
        vhi = recovery(replace(base, **{k: hi}))[target]
        rows.append(dict(參數=name, 低值=lo, 高值=hi, 低值結果=vlo / 1000, 高值結果=vhi / 1000, 影響幅度=abs(vhi - vlo) / 1000))
    df = pd.DataFrame(rows).sort_values('影響幅度', ascending=True).reset_index(drop=True)
    df.attrs['base'] = b / 1000
    return df


def grid_scenarios(grid_values=(0.6, 0.466, 0.3, 0.1, 0.0), base: RecoveryInput = RecoveryInput()) -> pd.DataFrame:
    """電網逐年低碳化時，回用 vs. 發電的減碳量（公噸）"""
    rows = []
    for g in grid_values:
        r = recovery(replace(base, grid_ef=g))
        rows.append(dict(電力排碳係數=g, 電解氫排放=electrolysis_ef(g), 回用製程減碳_t=r['reuse_co2'] / 1000, 燃料電池發電減碳_t=r['power_co2'] / 1000))
    return pd.DataFrame(rows)

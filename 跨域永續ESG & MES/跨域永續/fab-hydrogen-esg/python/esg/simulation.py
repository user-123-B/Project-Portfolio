"""智慧工廠監測模擬：機台 → 資料收集器（佇列）→ MES／雲端服務 → ESG 指標
每一步代表 1 分鐘，收集器每 5 分鐘批次上傳；純化器故障時純度下降，不合格氫氣改送焚燒。"""
from collections import deque
from dataclasses import dataclass, field
import numpy as np
import pandas as pd
from .constants import K


@dataclass
class Machine:
    id: str
    type: str
    kw: float
    h2_lpm: float
    collector: int
    down: bool = False


DEFAULT_MACHINES = [
    Machine('CVD-01', '製程機台（CVD）', 85, 420, 1), Machine('CVD-02', '製程機台（CVD）', 85, 420, 1),
    Machine('MET-01', '量測機台', 15, 0, 1), Machine('EPI-01', '製程機台（磊晶）', 120, 900, 2),
    Machine('MET-02', '量測機台', 15, 0, 2),
]


@dataclass
class FabSimulator:
    seed: int = 0
    mode: str = 'reuse'                       # reuse：回用製程；power：燃料電池發電
    start_minute: int = 8 * 60
    machines: list = field(default_factory=lambda: [Machine(**vars(m)) for m in DEFAULT_MACHINES])

    def __post_init__(self):
        self.rng = np.random.default_rng(self.seed)
        self.t = self.start_minute
        self.queues = {1: deque(), 2: deque()}
        self.fault_left = 0
        self.records, self.events = [], []
        self.mes_rows = 0

    def clock(self):
        return f'{self.t // 60 % 24:02d}:{self.t % 60:02d}'

    def inject_fault(self, minutes=15):
        self.fault_left = minutes
        self.events.append((self.clock(), 'A.0', '注入故障：純化器吸附塔飽和，純度下降'))

    def set_down(self, mid, down=True):
        for m in self.machines:
            if m.id == mid:
                m.down = down
        self.events.append((self.clock(), 'B.0', f'{mid} {"進入保養停機" if down else "恢復運轉"}'))

    def step(self):
        self.t += 1
        kw = h2 = 0.0
        for m in self.machines:                                   # 機台資料進入收集器佇列
            r_kw = 2.0 if m.down else m.kw * (1 + (self.rng.random() - 0.5) * 0.12)
            r_h2 = 0.0 if m.down else m.h2_lpm * (1 + (self.rng.random() - 0.5) * 0.15)
            self.queues[m.collector].append((self.t, m.id, r_kw, r_h2))
            kw += r_kw; h2 += r_h2
        if self.fault_left > 0:
            self.fault_left -= 1
            purity = 99.95 + self.rng.random() * 0.02
            if self.fault_left == 0:
                self.events.append((self.clock(), 'A.0', '純化器恢復正常'))
        else:
            purity = 99.999 - self.rng.random() * 0.0005
        ok = purity >= 99.99
        kg_in = h2 / 1000 * K['H2_DENSITY']
        kg_rec = kg_in * 0.8 if ok else 0.0
        avoided = (kg_rec * K['GREY_H2'] if self.mode == 'reuse' else kg_rec * K['H2_LHV'] * K['FC_EFF'] * K['GRID_EF'])
        self.records.append(dict(time=self.clock(), minute=self.t, kw=kw, h2_lpm=h2, purity=purity, ok=ok,
                                 kwh=kw / 60, scope2=kw / 60 * K['GRID_EF'], h2_kg=kg_in, rec_kg=kg_rec,
                                 burn_kg=0.0 if ok else kg_in, avoided=avoided))
        if not ok and self.fault_left % 5 == 4:
            self.events.append((self.clock(), 'A.3', f'純度 {purity:.3f}% 低於 99.99%，改送焚燒並告警'))
        if self.t % 5 == 0:                                       # 每 5 分鐘批次上傳
            n1, n2 = len(self.queues[1]), len(self.queues[2])
            self.queues[1].clear(); self.queues[2].clear()
            self.mes_rows += n1 + n2
            self.events.append((self.clock(), 'B.1／A.1', f'收集器 1 上傳 {n1} 筆、收集器 2 上傳 {n2} 筆'))

    def run(self, minutes):
        for _ in range(minutes):
            self.step()
        return self

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def kpi(self) -> dict:
        df = self.frame()
        return dict(累計用電_kWh=df.kwh.sum(), 範疇二排放_kg=df.scope2.sum(), 回收氫氣_kg=df.rec_kg.sum(),
                    送焚燒_kg=df.burn_kg.sum(), 避免排放_kg=df.avoided.sum(), 回收率=df.rec_kg.sum() / df.h2_kg.sum(),
                    MES已接收筆數=self.mes_rows)

    def event_log(self) -> pd.DataFrame:
        return pd.DataFrame(self.events, columns=['時間', '腳本', '事件'])

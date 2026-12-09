"""單元測試：python tests/test_model.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import math
from esg.model import electrolysis_ef, break_even_grid, recovery, RecoveryInput, sensitivity, grid_scenarios
from esg.simulation import FabSimulator

ok = total = 0
def check(name, cond):
    global ok, total
    total += 1; ok += bool(cond); print(('PASS ' if cond else 'FAIL ') + name)

check('台灣電網電解氫 0.466 × 55 = 25.63 kg/kg（高於灰氫 11）', math.isclose(electrolysis_ef(0.466), 25.63) and electrolysis_ef(0.466) > 11)
check('損益平衡電力係數 = 11 / 55 = 0.2', math.isclose(break_even_grid(), 0.2))
r = recovery(RecoveryInput())
check('預設情境年回收量 ≈ 1.006 萬公噸', abs(r['kg'] / 1e3 - 10_055.7) < 1)
check('回用製程減碳 > 燃料電池發電', r['reuse_co2'] > r['power_co2'])
check('回收率 0 時沒有任何減碳', recovery(RecoveryInput(recovery=0))['reuse_co2'] == 0)
r0 = recovery(RecoveryInput(grid_ef=0))
check('電網零碳時發電不減碳、回用仍減碳', r0['power_co2'] == 0 and r0['reuse_co2'] > 0)
s = sensitivity()
check('敏感度：影響最大的是餘氫流量或回收率', s.iloc[-1]['參數'] in ('餘氫流量', '回收率'))
check('電網情境表 5 列', len(grid_scenarios()) == 5)
sim = FabSimulator(seed=1).run(60); sim.inject_fault(15); sim.run(30)
k = sim.kpi()
check('模擬：故障期間有氫氣送焚燒', k['送焚燒_kg'] > 0)
check('模擬：90 分鐘 × 5 台 = 450 筆中已上傳 450 筆', k['MES已接收筆數'] == 450)
print(f'{ok}/{total} 項測試通過'); sys.exit(0 if ok == total else 1)

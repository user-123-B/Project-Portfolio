"""3. 梯度確認：反向傳播 vs. 數值微分（誤差應在 1e-7 以下），並比較計算時間"""
from _common import ROOT
import time
import numpy as np
from nn.data import load_digits_data
from nn.network import TwoLayerNet

x, t, _, _, _ = load_digits_data()
net = TwoLayerNet(64, 20, 10, seed=1)
xb, tb = x[:5], t[:5]
t0 = time.perf_counter(); g_num = net.numerical_gradient(xb, tb); t_num = time.perf_counter() - t0
t0 = time.perf_counter(); g_bp = net.gradient(xb, tb); t_bp = time.perf_counter() - t0
print(f'{"參數":<4}{"形狀":<12}{"平均絕對誤差":>14}')
for k in g_num:
    print(f'{k:<4}{str(g_num[k].shape):<12}{np.abs(g_num[k] - g_bp[k]).mean():>14.2e}')
print(f'數值微分 {t_num * 1000:.1f} ms，反向傳播 {t_bp * 1000:.3f} ms，約快 {t_num / t_bp:,.0f} 倍')

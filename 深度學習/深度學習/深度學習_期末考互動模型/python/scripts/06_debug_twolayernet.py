"""6. 期末考程式除錯：重現兩個錯誤並與修正版比較"""
from _common import ROOT
import numpy as np
from nn.network import TwoLayerNet

net = TwoLayerNet(784, 50, 10, seed=0)
x = np.random.default_rng(0).random((3, 784)); t = np.eye(10)[[1, 4, 7]]
W1, b1 = net.params['W1'], net.params['b1']

print('錯誤 1：a1 = x + W1 + b1')
try:
    x + W1 + b1
except ValueError as e:
    print('  ValueError:', e)
print('  修正：a1 = np.dot(x, W1) + b1 →', (np.dot(x, W1) + b1).shape)

print('錯誤 2：loss() 裡寫成 y = self.predict(t)')
try:
    net.predict(t)
except ValueError as e:
    print('  ValueError:', str(e).splitlines()[0])
print('  修正：y = self.predict(x) → loss =', round(net.loss(x, t), 4))

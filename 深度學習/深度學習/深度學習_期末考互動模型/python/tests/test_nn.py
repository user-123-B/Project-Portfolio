"""單元測試：python tests/test_nn.py（每一層的反向傳播都和數值微分比對）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from nn.functions import softmax, cross_entropy_error, mean_squared_error
from nn.gradient import numerical_gradient
from nn.layers import Affine, Relu, Sigmoid, SoftmaxWithLoss, MulLayer
from nn.network import TwoLayerNet

rng = np.random.default_rng(0)
ok = total = 0
def check(name, cond):
    global ok, total
    total += 1; ok += bool(cond)
    print(('PASS ' if cond else 'FAIL ') + name)

# 函式
check('softmax 總和為 1 且不溢位', np.allclose(softmax(np.array([[1000., 1001, 1002]])).sum(), 1))
check('填空 10：MSE([0.1,0.9],[0,1]) = 0.01', np.isclose(mean_squared_error(np.array([.1, .9]), np.array([0, 1])), 0.01))
check('交叉熵 −log(0.9) ≈ 0.105', np.isclose(cross_entropy_error(np.array([.1, .9]), np.array([0, 1])), 0.10536, atol=1e-4))

# 每一層：反向傳播 vs. 數值微分
def layer_check(layer, x):
    dout = rng.standard_normal(layer.forward(x).shape)
    f = lambda _: float((layer.forward(x) * dout).sum())
    dx = layer.backward(dout)
    return np.abs(numerical_gradient(f, x) - dx).max()
check('Relu 反向傳播', layer_check(Relu(), rng.standard_normal((4, 5)) + 0.01) < 1e-6)
check('Sigmoid 反向傳播', layer_check(Sigmoid(), rng.standard_normal((4, 5))) < 1e-6)
check('Affine 反向傳播（對 x）', layer_check(Affine(rng.standard_normal((5, 3)), rng.standard_normal(3)), rng.standard_normal((4, 5))) < 1e-6)

# Softmax-with-Loss 的梯度為 (y − t) / N
s = SoftmaxWithLoss(); x = np.array([[0.3, 0.2, 0.5]]); t = np.array([[0, 1, 0]])
s.forward(x, t)
check('Softmax-with-Loss 梯度 = y − t', np.allclose(s.backward(), softmax(x) - t))

# 計算圖：蘋果
m1, m2 = MulLayer(), MulLayer(); m2.forward(m1.forward(100, 2), 1.1)
da, dtax = m2.backward(1); dapple, dnum = m1.backward(da)
check('蘋果：∂/∂稅=200、∂/∂價格=2.2、∂/∂數量=110', np.isclose(dtax, 200) and np.isclose(dapple, 2.2) and np.isclose(dnum, 110))

# 整個網路
net = TwoLayerNet(6, 4, 3, seed=2); xb = rng.random((5, 6)); tb = np.array([0, 2, 1, 1, 0])
gn, gb = net.numerical_gradient(xb, tb), net.gradient(xb, tb)
check('TwoLayerNet 梯度確認（最大誤差 < 1e-5）', max(np.abs(gn[k] - gb[k]).max() for k in gn) < 1e-5)

print(f'{ok}/{total} 項測試通過')
sys.exit(0 if ok == total else 1)

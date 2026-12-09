"""兩層神經網路 TwoLayerNet：Affine → ReLU → Affine → SoftmaxWithLoss"""
from collections import OrderedDict
import numpy as np
from .layers import Affine, Relu, SoftmaxWithLoss
from .gradient import numerical_gradient


class TwoLayerNet:
    def __init__(self, input_size, hidden_size, output_size, weight_init_std=None, seed=0):
        rng = np.random.default_rng(seed)
        s1 = weight_init_std or np.sqrt(2.0 / input_size)     # He 初始值（適合 ReLU）
        s2 = weight_init_std or np.sqrt(2.0 / hidden_size)
        self.params = {
            'W1': s1 * rng.standard_normal((input_size, hidden_size)), 'b1': np.zeros(hidden_size),
            'W2': s2 * rng.standard_normal((hidden_size, output_size)), 'b2': np.zeros(output_size),
        }
        self.layers = OrderedDict()
        self.layers['Affine1'] = Affine(self.params['W1'], self.params['b1'])
        self.layers['Relu1'] = Relu()
        self.layers['Affine2'] = Affine(self.params['W2'], self.params['b2'])
        self.last = SoftmaxWithLoss()

    def predict(self, x):
        for layer in self.layers.values():
            x = layer.forward(x)
        return x

    def loss(self, x, t):
        return self.last.forward(self.predict(x), t)          # 用 x 預測，再和 t 比較

    def accuracy(self, x, t):
        y = self.predict(x).argmax(axis=1)
        if t.ndim != 1:
            t = t.argmax(axis=1)
        return float((y == t).mean())

    def gradient(self, x, t):
        """誤差反向傳播：一次正向 + 一次反向就得到所有參數的梯度"""
        self.loss(x, t)
        dout = self.last.backward(1)
        for layer in reversed(list(self.layers.values())):
            dout = layer.backward(dout)
        a1, a2 = self.layers['Affine1'], self.layers['Affine2']
        return {'W1': a1.dW, 'b1': a1.db, 'W2': a2.dW, 'b2': a2.db}

    def numerical_gradient(self, x, t):
        """數值微分版本：每個參數都要重算兩次損失，只用來驗證"""
        f = lambda _: self.loss(x, t)
        return {k: numerical_gradient(f, self.params[k]) for k in self.params}

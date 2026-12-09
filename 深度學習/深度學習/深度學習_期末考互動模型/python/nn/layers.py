"""計算圖的各種層：每一層都有 forward（正向傳播）與 backward（反向傳播）"""
import numpy as np
from .functions import softmax, cross_entropy_error


class MulLayer:
    """乘法節點：反向時把上游梯度乘上「另一個輸入」"""
    def forward(self, x, y):
        self.x, self.y = x, y
        return x * y

    def backward(self, dout):
        return dout * self.y, dout * self.x


class AddLayer:
    """加法節點：反向時上游梯度原封不動傳給兩個輸入"""
    def forward(self, x, y):
        return x + y

    def backward(self, dout):
        return dout, dout


class Relu:
    def forward(self, x):
        self.mask = x <= 0
        out = x.copy(); out[self.mask] = 0
        return out

    def backward(self, dout):
        dout = dout.copy(); dout[self.mask] = 0
        return dout


class Sigmoid:
    def forward(self, x):
        self.out = 1 / (1 + np.exp(-x))
        return self.out

    def backward(self, dout):
        return dout * self.out * (1 - self.out)


class Affine:
    """全連接層 Y = XW + B"""
    def __init__(self, W, b):
        self.W, self.b = W, b
        self.dW = self.db = None

    def forward(self, x):
        self.x = x
        return x @ self.W + self.b

    def backward(self, dout):
        self.dW = self.x.T @ dout
        self.db = dout.sum(axis=0)
        return dout @ self.W.T


class SoftmaxWithLoss:
    """Softmax + 交叉熵；反向傳回 (y − t) / N"""
    def forward(self, x, t):
        self.y = softmax(x)
        self.t = t
        return cross_entropy_error(self.y, t)

    def backward(self, dout=1):
        n = self.y.shape[0]
        if self.t.size == self.y.size:
            dx = (self.y - self.t) / n
        else:
            dx = self.y.copy(); dx[np.arange(n), self.t] -= 1; dx /= n
        return dx * dout

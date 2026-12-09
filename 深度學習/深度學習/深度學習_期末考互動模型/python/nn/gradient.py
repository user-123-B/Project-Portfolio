"""數值微分（中央差分），用來驗證反向傳播是否正確"""
import numpy as np


def numerical_diff(f, x, h=1e-4):
    return (f(x + h) - f(x - h)) / (2 * h)


def numerical_gradient(f, x, h=1e-4):
    """對 x 的每個元素做中央差分；x 會被暫時修改後還原"""
    grad = np.zeros_like(x, dtype=float)
    it = np.nditer(x, flags=['multi_index'], op_flags=[['readwrite']])
    while not it.finished:
        i = it.multi_index
        old = x[i]
        x[i] = old + h; f1 = f(x)
        x[i] = old - h; f2 = f(x)
        grad[i] = (f1 - f2) / (2 * h)
        x[i] = old
        it.iternext()
    return grad


def gradient_descent(f, x0, lr=0.1, steps=100):
    """回傳每一步的座標，供畫出下降路徑"""
    x = np.array(x0, dtype=float)
    path = [x.copy()]
    for _ in range(steps):
        x -= lr * numerical_gradient(f, x)
        path.append(x.copy())
    return np.array(path)

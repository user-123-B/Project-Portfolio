"""資料集：預設使用 scikit-learn 內建的 8×8 手寫數字（不需下載）
可選 MNIST（28×28，需網路下載一次）。scikit-learn 只用來讀取資料，模型全部自己實作。"""
import numpy as np


def load_digits_data(test_ratio=0.2, seed=0):
    from sklearn.datasets import load_digits
    d = load_digits()
    x = d.data.astype(float) / 16.0            # 正規化到 0–1
    t = d.target.astype(int)
    return _split(x, t, test_ratio, seed) + ((8, 8),)


def load_mnist_data(test_ratio=1 / 7, seed=0):
    from sklearn.datasets import fetch_openml
    x, t = fetch_openml('mnist_784', version=1, return_X_y=True, as_frame=False)
    return _split(x.astype(float) / 255.0, t.astype(int), test_ratio, seed) + ((28, 28),)


def _split(x, t, test_ratio, seed):
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(x))
    n_test = int(len(x) * test_ratio)
    te, tr = idx[:n_test], idx[n_test:]
    return x[tr], t[tr], x[te], t[te]

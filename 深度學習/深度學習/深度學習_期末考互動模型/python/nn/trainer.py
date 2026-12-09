"""小批次訓練迴圈"""
import numpy as np
from .network import TwoLayerNet
from .optimizers import OPTIMIZERS


def train(x_train, t_train, x_test, t_test, hidden=64, optimizer='Adam', lr=None, epochs=30, batch=64, seed=0, callback=None):
    net = TwoLayerNet(x_train.shape[1], hidden, int(t_train.max()) + 1, seed=seed)
    opt_cls = OPTIMIZERS[optimizer]
    opt = opt_cls(lr) if lr else opt_cls()
    rng = np.random.default_rng(seed)
    hist = {'loss': [], 'train_acc': [], 'test_acc': []}
    n = len(x_train)
    for ep in range(1, epochs + 1):
        idx = rng.permutation(n)
        losses = []
        for i in range(0, n, batch):
            b = idx[i:i + batch]
            grads = net.gradient(x_train[b], t_train[b])
            opt.update(net.params, grads)
            losses.append(net.last.forward(net.predict(x_train[b]), t_train[b]))
        hist['loss'].append(float(np.mean(losses)))
        hist['train_acc'].append(net.accuracy(x_train, t_train))
        hist['test_acc'].append(net.accuracy(x_test, t_test))
        if callback:
            callback(ep, hist)
    return net, hist

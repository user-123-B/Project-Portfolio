"""perceptron.py — 感知機核心（全部自行實作，未使用任何機器學習函式庫）

依課本第 2 章：x0 = -1 為偏置輸入，w0 為閾值
  x ∈ C1：期望 wᵀx ≥ 0 ；x ∈ C2：期望 wᵀx < 0          (2.6)
  分錯時：屬 C2 卻 ≥ 0 → w ← w − ηx；屬 C1 卻 < 0 → w ← w + ηx   (2.8)
多類別（K > 2）採 One-vs-Rest：K 個感知機，取 wₖᵀx 最大者
"""
import math


# ---------- 可重現的亂數（mulberry32） ----------
class Rng:
    def __init__(self, seed):
        self.a = int(seed) & 0xFFFFFFFF

    @staticmethod
    def _imul(a, b):
        return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF

    def __call__(self):
        self.a = (self.a + 0x6D2B79F5) & 0xFFFFFFFF
        t = self._imul(self.a ^ (self.a >> 15), 1 | self.a)
        t = ((t + self._imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296


def shuffle(arr, rng):
    for i in range(len(arr) - 1, 0, -1):
        j = int(rng() * (i + 1))
        arr[i], arr[j] = arr[j], arr[i]
    return arr


# ---------- 讀檔：前幾欄為輸入，最後一欄為期望輸出（任意類別值） ----------
class Dataset:
    def __init__(self, name, X, y, classes):
        self.name, self.X, self.y, self.classes = name, X, y, classes
        self.n, self.d = len(X), len(X[0])


def parse(text, name='未命名'):
    X, raw = [], []
    for line in text.splitlines():
        t = [s for s in line.replace(',', ' ').split() if s]
        if len(t) < 2:
            continue
        try:
            v = [float(s) for s in t]
        except ValueError:
            continue
        X.append(v[:-1]); raw.append(v[-1])
    if not X:
        raise ValueError('檔案內沒有可讀取的數值資料')
    d = len(X[0])
    if any(len(r) != d for r in X):
        raise ValueError('每一列的欄位數不一致')
    classes = sorted(set(raw))                       # 例：1、2、4 或 1.0、2.0
    y = [classes.index(v) for v in raw]
    return Dataset(name, X, y, classes)


def load(path, name=None):
    with open(path, encoding='utf-8', errors='ignore') as f:
        return parse(f.read(), name or path.replace('\\', '/').split('/')[-1])


# ---------- 隨機切分：2/3 訓練、1/3 測試（各類別分層抽樣）；≤4 筆全部當訓練 ----------
def split(ds, rng):
    idx = list(range(ds.n))
    if ds.n <= 4:
        return idx, []
    tr, te = [], []
    for k in range(len(ds.classes)):
        g = shuffle([i for i in idx if ds.y[i] == k], rng)
        n_tr = max(1, round_half_up(len(g) * 2 / 3))
        for j, i in enumerate(g):
            (tr if j < n_tr else te).append(i)
    return shuffle(tr, rng), shuffle(te, rng)


def round_half_up(v):
    return int(math.floor(v + 0.5))


# ---------- Z-score 正規化（僅用訓練資料統計量） ----------
def stats(X, idx, d, on):
    mu, sd = [0.0] * d, [1.0] * d
    if not on:
        return mu, sd
    for i in idx:
        for j in range(d):
            mu[j] += X[i][j]
    mu = [m / len(idx) for m in mu]
    s2 = [0.0] * d
    for i in idx:
        for j in range(d):
            s2[j] += (X[i][j] - mu[j]) ** 2
    sd = [math.sqrt(v / len(idx)) or 1.0 for v in s2]
    return mu, sd


def augment(x, st):
    """擴增輸入向量 x̃ = (−1, x1, …, xd)"""
    mu, sd = st
    return [-1.0] + [(x[j] - mu[j]) / sd[j] for j in range(len(x))]


def dot(w, x):
    s = 0.0
    for i in range(len(w)):
        s += w[i] * x[i]
    return s


def predict_aug(W, xa):
    """二類用 sign，多類取 wₖᵀx 最大者"""
    if len(W) == 1:
        return 0 if dot(W[0], xa) >= 0 else 1
    best, bv = 0, -math.inf
    for k, w in enumerate(W):
        s = dot(w, xa)
        if s > bv:
            bv, best = s, k
    return best


def accuracy(W, XA, Y):
    if not XA:
        return float('nan')
    return sum(1 for x, y in zip(XA, Y) if predict_aug(W, x) == y) / len(XA)


# ---------- 訓練 ----------
def train(XA, Y, K, lr, max_epoch, target_acc, algo, rng, progress=None):
    """回傳 dict：W, W0, epochs, converged, history, snaps, updates, pocket_epoch, pocket_acc"""
    D, M = len(XA[0]), (1 if K == 2 else K)
    # 1. 初始化鍵結值：[-0.5, 0.5] 均勻亂數
    W = [[rng() - 0.5 for _ in range(D)] for _ in range(M)]
    W0 = [r[:] for r in W]
    best, best_acc, best_ep = [r[:] for r in W], accuracy(W, XA, Y), 0
    history = [dict(epoch=0, acc=best_acc, updates=0)]
    snap_every = max(1, math.ceil(max_epoch / 300))
    snaps = [dict(epoch=0, W=[r[:] for r in W])]
    order = list(range(len(XA)))
    epoch, converged, total = 0, best_acc >= target_acc, 0
    while not converged and epoch < max_epoch:
        epoch += 1
        shuffle(order, rng)
        upd = 0
        for i in order:
            x = XA[i]
            for m in range(M):
                in_c1 = (Y[i] == 0) if M == 1 else (Y[i] == m)
                w = W[m]
                s = 0.0                                   # 2. 計算輸出 v = wᵀx
                for j in range(D):
                    s += w[j] * x[j]
                if in_c1 and s < 0:                       # 3. 修正鍵結值 (2.8)
                    for j in range(D):
                        w[j] += lr * x[j]
                    upd += 1
                elif not in_c1 and s >= 0:
                    for j in range(D):
                        w[j] -= lr * x[j]
                    upd += 1
        total += upd
        acc = accuracy(W, XA, Y)
        if acc > best_acc:
            best_acc, best, best_ep = acc, [r[:] for r in W], epoch
        history.append(dict(epoch=epoch, acc=acc, updates=upd))
        if epoch % snap_every == 0:
            snaps.append(dict(epoch=epoch, W=[r[:] for r in W]))
        # 4. 判斷收斂：目標 100% 時要求整個回合沒有任何修正，否則看訓練辨識率
        if (upd == 0) if target_acc >= 1 else (acc >= target_acc):
            converged = True
        if progress and epoch % 10 == 0:
            progress(epoch, max_epoch)
    final = best if algo == 'pocket' else W
    snaps.append(dict(epoch=epoch, W=[r[:] for r in final]))
    return dict(W=final, W0=W0, epochs=epoch, converged=converged, history=history, snaps=snaps,
                updates=total, pocket_epoch=best_ep, pocket_acc=best_acc)


def boundary(w, st):
    """正規化空間的鍵結值 → 原始座標的超平面 a·x = c"""
    mu, sd = st
    a, c = [], w[0]
    for j in range(len(w) - 1):
        a.append(w[j + 1] / sd[j])
        c += w[j + 1] * mu[j] / sd[j]
    return a, c


def confusion(W, XA, Y, K):
    m = [[0] * K for _ in range(K)]
    for x, y in zip(XA, Y):
        m[y][predict_aug(W, x)] += 1
    return m


# ---------- PCA（冪次法），四維以上資料投影到二維顯示 ----------
def pca2(X):
    n, d = len(X), len(X[0])
    mu = [sum(r[j] for r in X) / n for j in range(d)]
    var = [sum((r[j] - mu[j]) ** 2 for r in X) / n for j in range(d)]
    Z = [[(r[j] - mu[j]) / (math.sqrt(var[j]) or 1) for j in range(d)] for r in X]
    C = [[sum(z[a] * z[b] for z in Z) / n for b in range(d)] for a in range(d)]
    vecs, vals = [], []
    for _ in range(min(2, d)):
        v = [1 + i * 0.1 for i in range(d)]
        lam = 0
        for _ in range(200):
            nv = [dot(row, v) for row in C]
            lam = math.sqrt(sum(t * t for t in nv)) or 1
            v = [t / lam for t in nv]
        vecs.append(v); vals.append(lam)
        for a in range(d):
            for b in range(d):
                C[a][b] -= lam * v[a] * v[b]
    P = [[dot(z, vecs[0]), dot(z, vecs[1]) if len(vecs) > 1 else 0] for z in Z]
    return P, [v / d for v in vals]


def header_text(ds, W, st, info):
    """匯出 C 標頭檔，供 MCU 邊緣推論使用"""
    arr = lambda v: '{ ' + ', '.join(f'{x:.6f}f' for x in v) + ' }'
    M = len(W)
    return f"""/* perceptron_model.h — 由 PerceptEdge 自動產生
 * 資料集：{ds.name}｜維度 {ds.d}｜類別 {', '.join(fmt_cls(c) for c in ds.classes)}
 * {info}
 * 用法：int cls = pe_predict(features);  回傳原始類別值 */
#ifndef PERCEPTRON_MODEL_H
#define PERCEPTRON_MODEL_H
#define PE_DIM {ds.d}
#define PE_OUT {M}
static const float PE_MU[PE_DIM] = {arr(st[0])};
static const float PE_SD[PE_DIM] = {arr(st[1])};
static const float PE_W[PE_OUT][PE_DIM + 1] = {{
""" + ',\n'.join('  ' + arr(w) for w in W) + f"""
}};
static const int PE_CLASS[{len(ds.classes)}] = {{ {', '.join(fmt_cls(c) for c in ds.classes)} }};
static inline int pe_predict(const float *x) {{
  int best = 0; float bv = -1e30f;
  for (int k = 0; k < PE_OUT; k++) {{
    float s = -PE_W[k][0];                       /* x0 = -1 */
    for (int j = 0; j < PE_DIM; j++) s += PE_W[k][j + 1] * (x[j] - PE_MU[j]) / PE_SD[j];
    if (PE_OUT == 1) return s >= 0 ? PE_CLASS[0] : PE_CLASS[1];
    if (s > bv) {{ bv = s; best = k; }}
  }}
  return PE_CLASS[best];
}}
#endif
"""


def fmt_cls(c):
    return str(int(c)) if float(c).is_integer() else str(c)

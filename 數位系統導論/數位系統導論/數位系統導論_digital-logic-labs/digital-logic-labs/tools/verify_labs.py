"""以 Python 重新推導各實驗的真值表／狀態序列，並畫出時序圖。
用法：python tools/verify_labs.py   （需要 matplotlib）
電路接法取自 Tinkercad 原始設計的接線（netlist），見 README。
"""
from itertools import product
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from matplotlib import font_manager
_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Microsoft JhengHei", "Noto Sans CJK TC", "Noto Sans CJK HK", "PingFang TC") if f in _have] or ["sans-serif"]


def lab1_or_xor():
    """Lab1：X = S1+S2（紅）、Y = S3+S4（黃）、Z = X⊕Y（藍）"""
    rows = []
    for s1, s2, s3, s4 in product([0, 1], repeat=4):
        x, y = s1 | s2, s3 | s4
        rows.append((s1, s2, s3, s4, x, y, x ^ y))
    return rows


# CD4511：BCD → 七段（a..g，1 = 該段輸出 HIGH）；輸入 ≥ 10 時遮沒（全部 LOW）
SEG = {0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg",
       6: "cdefg", 7: "abc", 8: "abcdefg", 9: "abcfg"}


def lab2_cd4511():
    rows = []
    for v in range(16):
        on = SEG.get(v, "")
        rows.append((v, f"{v:04b}", "".join("1" if s in on else "0" for s in "abcdefg")))
    return rows


def jk(q, j, k):
    """JK 正反器特性方程式：Q+ = J·Q̄ + K̄·Q"""
    return (j & (1 - q)) | ((1 - k) & q)


def lab3_dff(d_seq):
    """Lab3：J = D、K = NOT D（74HC00 兩輸入接在一起當反相器）→ Q+ = D"""
    q, out = 0, []
    for d in d_seq:
        q = jk(q, d, 1 - d)
        out.append(q)
    return out


def lab4_counter(n=16):
    """Lab4：FF0 T=1、FF1 T=Q0、FF2 T=Q0·Q1 → 3 位元同步上數計數器"""
    q0 = q1 = q2 = 0
    seq = []
    for _ in range(n):
        seq.append((q2, q1, q0))
        t0, t1, t2 = 1, q0, q0 & q1
        q0, q1, q2 = jk(q0, t0, t0), jk(q1, t1, t1), jk(q2, t2, t2)
    return seq


def plot_waves(path_dff, path_cnt):
    d = [0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 0]
    q = lab3_dff(d)
    fig, ax = plt.subplots(3, 1, figsize=(7.2, 2.6), sharex=True)
    t = range(len(d))
    for a, (name, sig) in zip(ax, [("CLK", None), ("D", d), ("Q", q)]):
        if sig is None:
            xs, ys = [], []
            for i in range(len(d)):
                xs += [i, i + .5, i + .5, i + 1]; ys += [1, 1, 0, 0]
            a.plot(xs, ys, c="#555")
        else:
            a.step(([0] + [i + .2 for i in range(1, len(d))]) if name == "D" else ([0] + [i + .5 for i in t]), sig if name == "D" else ([0] + sig), where="post", c="#1d6fd6" if name == "D" else "#d64545", lw=2)
        a.set_yticks([]); a.set_ylabel(name, rotation=0, ha="right", va="center"); a.set_ylim(-.2, 1.3)
        for s in ("top", "right", "left"): a.spines[s].set_visible(False)
    ax[-1].set_xlabel("時脈週期：D 在時脈為高時改變，Q 在下一個下降緣才跟上（74HC73 負緣觸發）")
    plt.tight_layout(); plt.savefig(path_dff, dpi=180); plt.close()

    seq = lab4_counter(17)
    fig, ax = plt.subplots(4, 1, figsize=(7.2, 3.0), sharex=True)
    for a, (name, idx, col) in zip(ax, [("CLK", None, "#555"), ("Q0", 2, "#e07b39"), ("Q1", 1, "#888"), ("Q2", 0, "#2a9d5b")]):
        if idx is None:
            xs, ys = [], []
            for i in range(16):
                xs += [i, i + .5, i + .5, i + 1]; ys += [1, 1, 0, 0]
            a.plot(xs, ys, c=col)
        else:
            v = [s[idx] for s in seq]
            a.step([0] + [i + .5 for i in range(16)], [0] + v[1:17], where="post", c=col, lw=2)
        a.set_yticks([]); a.set_ylabel(name, rotation=0, ha="right", va="center"); a.set_ylim(-.2, 1.3)
        for s in ("top", "right", "left"): a.spines[s].set_visible(False)
    for i, s in enumerate(seq[:16]):
        ax[0].text(i + 1, 1.35, str((s[0] * 4 + s[1] * 2 + s[2] + 1) % 8), ha="center", fontsize=8)
    ax[-1].set_xlabel("時脈週期（上方數字＝計數值 Q2Q1Q0）")
    plt.tight_layout(); plt.savefig(path_cnt, dpi=180); plt.close()


if __name__ == "__main__":
    print("Lab1  S1 S2 S3 S4 | X Y Z")
    for r in lab1_or_xor():
        print("       " + "  ".join(map(str, r[:4])) + " | " + " ".join(map(str, r[4:])))
    print("\nLab2  輸入 BCD → abcdefg")
    for v, b, seg in lab2_cd4511():
        print(f"      {v:2d} {b} → {seg}{'（≥10 遮沒）' if v >= 10 else ''}")
    print("\nLab4  計數序列:", [s[0] * 4 + s[1] * 2 + s[2] for s in lab4_counter(10)])
    plot_waves("images/lab3_timing.png", "images/lab4_timing.png")
    print("時序圖已輸出到 images/")

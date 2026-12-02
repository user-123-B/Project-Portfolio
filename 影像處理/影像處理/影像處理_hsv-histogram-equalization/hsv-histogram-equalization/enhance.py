"""低光影像增強比較：RGB 各通道等化 vs HSV-V 直方圖等化 vs HSV-V CLAHE

用法
    python enhance.py images/cave_original.jpg            # 單張：輸出比較圖、直方圖、指標
    python enhance.py 資料夾/ --batch                      # 批次：整個資料夾（例如專題的魚塭截圖）
輸出放在 results/<檔名>/ 底下，並在終端機印出指標表。
"""
import argparse
import csv
import sys
from pathlib import Path

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Microsoft JhengHei", "Noto Sans CJK TC", "Noto Sans CJK HK", "PingFang TC") if f in _have] or ["sans-serif"]


# ---------------------------------------------------------------- 四種方法
def rgb_equalize(bgr):
    """反例：B、G、R 三通道各自等化 —— 各通道被拉伸的幅度不同，色相會跑掉"""
    return cv2.merge([cv2.equalizeHist(c) for c in cv2.split(bgr)])


def hsv_v_equalize(bgr):
    """作業方法：只對 HSV 的 V（亮度）做全域直方圖等化，H、S 不動"""
    h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
    return cv2.cvtColor(cv2.merge([h, s, cv2.equalizeHist(v)]), cv2.COLOR_HSV2BGR)


def hsv_v_clahe(bgr, clip=2.0, tiles=8):
    """改良：對 V 做 CLAHE —— 影像切成 tiles×tiles 區塊各自等化，並以 clip 限制對比放大倍數"""
    h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
    v2 = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tiles, tiles)).apply(v)
    return cv2.cvtColor(cv2.merge([h, s, v2]), cv2.COLOR_HSV2BGR)


METHODS = {
    "原圖": lambda x: x,
    "RGB 三通道等化": rgb_equalize,
    "HSV-V 全域等化": hsv_v_equalize,
    "HSV-V CLAHE": hsv_v_clahe,
}


# ---------------------------------------------------------------- 指標
def metrics(orig, img):
    v = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 2].astype(np.float64)
    h0 = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)[:, :, 0].astype(np.float64)
    h1 = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 0].astype(np.float64)
    s0 = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)[:, :, 1]
    mask = s0 > 40                                   # 只在原本有顏色的像素比較色相
    dh = np.abs(h0 - h1)
    dh = np.minimum(dh, 180 - dh)                    # OpenCV 色相 0–179，取環狀距離
    hist = np.bincount(v.astype(np.uint8).ravel(), minlength=256) / v.size
    nz = hist[hist > 0]
    return {
        "平均亮度": v.mean(),
        "標準差(對比)": v.std(),
        "暗部比例 V<64 (%)": (v < 64).mean() * 100,
        "過曝比例 V>250 (%)": (v > 250).mean() * 100,
        "亮度熵 (bits)": float(-(nz * np.log2(nz)).sum()),
        "色相平均偏移 (度)": float(dh[mask].mean() * 2) if mask.any() else 0.0,   # ×2 換成 0–360 度
    }


# ---------------------------------------------------------------- 主流程
def process(path: Path, outdir: Path):
    bgr = cv2.imread(str(path))
    if bgr is None:
        print(f"讀不到影像：{path}", file=sys.stderr)
        return None
    outdir.mkdir(parents=True, exist_ok=True)
    results = {name: f(bgr) for name, f in METHODS.items()}
    rows = []
    for i, (name, img) in enumerate(results.items()):
        cv2.imwrite(str(outdir / f"{i}_{name.replace(' ', '_')}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append({"方法": name, **metrics(bgr, img)})

    # 2×2 比較圖
    fig, ax = plt.subplots(2, 2, figsize=(10, 8.2))
    for a, (name, img) in zip(ax.ravel(), results.items()):
        a.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); a.set_title(name, fontsize=13); a.axis("off")
    plt.tight_layout(); plt.savefig(outdir / "compare.jpg", dpi=130); plt.close()

    # V 通道直方圖＋累積分布
    fig, ax = plt.subplots(1, 4, figsize=(14, 3.0), sharey=True)
    for a, (name, img) in zip(ax, results.items()):
        v = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 2]
        hist = cv2.calcHist([v], [0], None, [256], [0, 256]).ravel()
        a.bar(range(256), hist / hist.sum() * 100, width=1, color="#3b6fb6")
        a2 = a.twinx(); a2.plot(np.cumsum(hist) / hist.sum(), c="#d64545", lw=1.5); a2.set_ylim(0, 1.02)
        a2.set_yticks([] if name != "HSV-V CLAHE" else [0, .5, 1])
        a.set_title(name, fontsize=11); a.set_xlim(0, 255); a.set_xlabel("V（亮度）")
    ax[0].set_ylabel("像素比例 (%)")
    plt.tight_layout(); plt.savefig(outdir / "histograms.png", dpi=150); plt.close()

    with open(outdir / "metrics.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return rows


def print_table(rows):
    keys = list(rows[0].keys())
    print(" | ".join(keys))
    for r in rows:
        print(" | ".join(r[k] if isinstance(r[k], str) else f"{r[k]:.2f}" for k in keys))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="HSV 直方圖等化與 CLAHE 比較")
    ap.add_argument("path", help="影像檔或資料夾")
    ap.add_argument("--batch", action="store_true", help="處理資料夾內所有 jpg/png")
    ap.add_argument("--out", default="results", help="輸出資料夾")
    a = ap.parse_args()
    p = Path(a.path)
    files = sorted([*p.glob("*.jpg"), *p.glob("*.jpeg"), *p.glob("*.png")]) if a.batch else [p]
    for f in files:
        rows = process(f, Path(a.out) / f.stem)
        if rows:
            print(f"\n== {f.name}"); print_table(rows)

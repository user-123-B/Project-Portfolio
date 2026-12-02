"""補充實驗：局部放大比較、CLAHE clipLimit 參數掃描（輸出到 results/experiments/）"""
from pathlib import Path
import cv2
import matplotlib.pyplot as plt
from enhance import METHODS, hsv_v_clahe, metrics  # 會一併套用中文字型設定

src = Path("images/cave_original.jpg"); out = Path("results/experiments"); out.mkdir(parents=True, exist_ok=True)
bgr = cv2.imread(str(src)); H, W = bgr.shape[:2]
res = {k: f(bgr) for k, f in METHODS.items()}

# 1) 局部放大：左側霧氣光源（易過曝）與洞頂暗部（易有雜訊）
crops = {"左側光源與霧氣": (0, int(H * .45), int(W * .35), int(H * .75)), "洞頂暗部": (int(W * .35), 0, int(W * .75), int(H * .3))}
fig, ax = plt.subplots(2, 4, figsize=(14, 5.6))
for r, (cname, (x0, y0, x1, y1)) in enumerate(crops.items()):
    for c, (m, img) in enumerate(res.items()):
        ax[r, c].imshow(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)); ax[r, c].axis("off")
        if r == 0: ax[r, c].set_title(m, fontsize=12)
    ax[r, 0].text(-0.04, .5, cname, transform=ax[r, 0].transAxes, rotation=90, va="center", ha="right", fontsize=12)
plt.tight_layout(); plt.savefig(out / "zoom.jpg", dpi=120); plt.close()

# 2) CLAHE clipLimit 掃描
clips = [1.0, 2.0, 3.0, 4.0, 6.0]
rows = []
fig, ax = plt.subplots(1, len(clips), figsize=(15, 2.8))
for a, cl in zip(ax, clips):
    img = hsv_v_clahe(bgr, clip=cl); m = metrics(bgr, img); rows.append((cl, m))
    a.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); a.axis("off"); a.set_title(f"clip={cl}\n平均 {m['平均亮度']:.0f}／熵 {m['亮度熵 (bits)']:.2f}", fontsize=10)
plt.tight_layout(); plt.savefig(out / "clahe_sweep.jpg", dpi=120); plt.close()
for cl, m in rows:
    print(f"clip={cl}: " + "  ".join(f"{k}={v:.2f}" for k, v in m.items()))

"""重現實驗：兩組特徵 × 四種模型，輸出比較表與圖片到 figures/"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from admitml import core

OUT = Path(__file__).resolve().parent.parent / "figures"
OUT.mkdir(exist_ok=True)
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Microsoft JhengHei", "Noto Sans CJK TC", "Noto Sans CJK JP") if f in have] or ["sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

df = core.load()
print(f"資料 {df.shape[0]} 筆，錄取比例 {df[core.TARGET].mean():.1%}\n")
all_rows = []
for fs, feats in core.FEATURE_SETS.items():
    res, models, (Xte, yte) = core.evaluate(df, feats)
    res.insert(0, "特徵組", fs)
    all_rows.append(res)
    print(f"== {fs}")
    print(res.drop(columns="特徵組").round(4).to_string(index=False), "\n")
    if fs.startswith("模型二"):
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
        for n, m in models.items():
            fpr, tpr = core.roc(m, Xte, yte)
            ax[0].plot(fpr, tpr, label=f"{n}（AUC {res.set_index('演算法').loc[n, 'AUC']:.3f}）")
        ax[0].plot([0, 1], [0, 1], "--", c="#9ca3af"); ax[0].set_xlabel("偽陽性率"); ax[0].set_ylabel("真陽性率")
        ax[0].set_title("ROC 曲線（模型二）"); ax[0].legend(fontsize=8)
        imp = core.importance(models["SVM (RBF)"], Xte, yte)
        ax[1].barh([core.ZH[i] for i in imp.index][::-1], imp.values[::-1], color="#2563eb")
        ax[1].set_title("SVM 排列重要性（準確率下降量）")
        plt.tight_layout(); plt.savefig(OUT / "roc_importance.png", dpi=150); plt.close()

        fig, axs = plt.subplots(1, 4, figsize=(14, 3.4))
        for a, (n, m) in zip(axs, models.items()):
            cm = core.confusion(m, Xte, yte)
            a.imshow(cm, cmap="Blues")
            for i in range(2):
                for j in range(2):
                    a.text(j, i, cm[i, j], ha="center", va="center", fontsize=14, color="white" if cm[i, j] > cm.max() / 2 else "black")
            a.set_xticks([0, 1], ["未錄取", "錄取"]); a.set_yticks([0, 1], ["未錄取", "錄取"])
            a.set_title(n, fontsize=10); a.set_xlabel("預測")
        axs[0].set_ylabel("實際")
        plt.tight_layout(); plt.savefig(OUT / "confusion.png", dpi=150); plt.close()

import pandas as pd
table = pd.concat(all_rows)
table.round(4).to_csv(OUT / "results.csv", index=False, encoding="utf-8-sig")
fig, ax = plt.subplots(figsize=(10, 4))
piv = table.pivot(index="演算法", columns="特徵組", values="Accuracy")
piv.plot.bar(ax=ax, rot=0, color=["#94a3b8", "#2563eb"])
for c in ax.containers: ax.bar_label(c, fmt="%.3f", fontsize=8)
ax.set_ylim(0.75, 1.0); ax.set_ylabel("測試集準確率"); ax.set_title("兩組特徵 × 四種模型")
plt.tight_layout(); plt.savefig(OUT / "comparison.png", dpi=150); plt.close()

res, models, _ = core.evaluate(df, core.FEATURE_SETS["模型二（4 個特徵）"])
app = {"GRE Score": 321, "TOEFL Score": 109, "CGPA": 8.68, "LOR": 4}
print("指定申請者（GRE 321、TOEFL 109、CGPA 8.68、LOR 4）錄取機率：")
for n, p in core.predict(models, app, core.FEATURE_SETS["模型二（4 個特徵）"]).items():
    print(f"  {n:20s} {p:.1%}")

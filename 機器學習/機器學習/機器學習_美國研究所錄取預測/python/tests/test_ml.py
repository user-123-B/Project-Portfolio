"""單元測試：python tests/test_ml.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from admitml import core

ok = 0
def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1
    print("PASS", msg)

df = core.load()
check(df.shape == (400, 10) and df.isnull().sum().sum() == 0, "資料 400 筆、10 欄、無缺失值")
res, models, (Xte, yte) = core.evaluate(df, core.FEATURE_SETS["模型二（4 個特徵）"])
r = res.set_index("演算法")
check(abs(r.loc["SVM (RBF)", "Accuracy"] - 0.95) < 1e-9, "重現 notebook：模型二 SVM 準確率 0.95")
check(r["Accuracy"].idxmax() == "SVM (RBF)", "模型二以 SVM 最佳")
check(r.loc["Decision Tree", "Precision"] < r.loc["SVM (RBF)", "Precision"], "Decision Tree 偽陽性較多（Precision 較低）")
check((r["AUC"] > 0.85).all(), "四種模型 AUC 都大於 0.85")
p = core.predict(models, {"GRE Score": 340, "TOEFL Score": 120, "CGPA": 9.9, "LOR": 5}, core.FEATURE_SETS["模型二（4 個特徵）"])
q = core.predict(models, {"GRE Score": 295, "TOEFL Score": 95, "CGPA": 7.0, "LOR": 1.5}, core.FEATURE_SETS["模型二（4 個特徵）"])
check(all(p[n] > q[n] for n in p), "條件較好的申請者錄取機率較高（單調性檢查）")
imp = core.importance(models["SVM (RBF)"], Xte, yte)
check(imp.index[0] in ("CGPA", "GRE Score", "TOEFL Score"), f"最重要特徵為 {imp.index[0]}")
print(f"{ok}/{ok} 項測試通過")

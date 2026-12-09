"""資料讀取、模型定義、評估與預測"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score, recall_score,
                             roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore", category=FutureWarning)   # SVC(probability=True) 在新版 sklearn 的提示

DATA = Path(__file__).resolve().parent.parent / "data" / "admit_predict.csv"
TARGET = "Admit"
FEATURE_SETS = {
    "模型一（7 個特徵）": ["GRE Score", "TOEFL Score", "University Rating", "SOP", "LOR", "CGPA", "Research"],
    "模型二（4 個特徵）": ["GRE Score", "TOEFL Score", "CGPA", "LOR"],
}
ZH = {"GRE Score": "GRE", "TOEFL Score": "TOEFL", "University Rating": "學校評等", "SOP": "讀書計畫 SOP",
      "LOR": "推薦信 LOR", "CGPA": "CGPA", "Research": "研究經驗"}


def load(path=DATA):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    return df


def make_models(seed=42):
    """與原 notebook 相同的四種模型；需要標準化的模型改用 Pipeline，避免資料洩漏"""
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "Decision Tree": DecisionTreeClassifier(random_state=seed),
        "Random Forest": RandomForestClassifier(random_state=seed),
        "SVM (RBF)": make_pipeline(StandardScaler(), SVC(probability=True, random_state=seed)),
    }


def split(df, features, seed=42):
    return train_test_split(df[features], df[TARGET], test_size=0.2, random_state=seed)


def evaluate(df, features, seed=42):
    """回傳 (結果表, 已訓練模型, 測試資料)"""
    Xtr, Xte, ytr, yte = split(df, features, seed)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    rows, fitted = [], {}
    for name, model in make_models(seed).items():
        cvs = cross_val_score(model, df[features], df[TARGET], cv=cv)
        model.fit(Xtr, ytr)
        p = model.predict(Xte)
        prob = model.predict_proba(Xte)[:, 1]
        rows.append({"演算法": name, "Accuracy": accuracy_score(yte, p), "Precision": precision_score(yte, p),
                     "Recall": recall_score(yte, p), "F1": f1_score(yte, p), "AUC": roc_auc_score(yte, prob),
                     "5 折 CV 平均": cvs.mean(), "5 折 CV 標準差": cvs.std()})
        fitted[name] = model
    return pd.DataFrame(rows), fitted, (Xte, yte)


def confusion(model, Xte, yte):
    return confusion_matrix(yte, model.predict(Xte))


def roc(model, Xte, yte):
    fpr, tpr, _ = roc_curve(yte, model.predict_proba(Xte)[:, 1])
    return fpr, tpr


def importance(model, Xte, yte, seed=42):
    """排列重要性：把某個特徵打亂後準確率下降多少（適用所有模型）"""
    r = permutation_importance(model, Xte, yte, n_repeats=20, random_state=seed)
    return pd.Series(r.importances_mean, index=Xte.columns).sort_values(ascending=False)


def predict(models, applicant: dict, features):
    x = pd.DataFrame([[applicant[f] for f in features]], columns=features)
    return {n: float(m.predict_proba(x)[0, 1]) for n, m in models.items()}

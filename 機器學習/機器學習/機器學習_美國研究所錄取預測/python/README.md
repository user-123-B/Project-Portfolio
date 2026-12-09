# 美國研究所錄取預測（Python + scikit-learn + Streamlit）

以 Kaggle Graduate Admission 資料集（400 筆）比較四種分類器，並做成可互動的預測介面。
錄取標記：Chance of Admit ≥ 0.75 視為錄取（約 45%）。

## 執行
```bash
pip install -r requirements.txt
python scripts/train_all.py      # 重新訓練、輸出 figures/ 與 results.csv
python tests/test_ml.py          # 7 項測試
streamlit run app.py             # 或雙擊 run_app.bat
```

## 結果（測試集 80/20，random_state=42）
| 模型 | 模型一（7 特徵） | 模型二（GRE、TOEFL、CGPA、LOR） |
|---|---|---|
| Logistic Regression | 0.9125 | 0.9375 |
| Decision Tree | 0.8625 | 0.8500 |
| Random Forest | 0.9125 | 0.9250 |
| SVM (RBF) | 0.9375 | **0.9500** |

- 只用 4 個特徵的模型二不比 7 特徵差：CGPA、GRE、TOEFL 彼此高度相關，多餘特徵只增加雜訊。
- Decision Tree 未剪枝，偽陽性多、只能輸出 0/100% 機率，是過度擬合的典型例子。
- 排列重要性：CGPA 最重要。

## 介面
| 錄取預測 | 模型比較 | 資料探索 |
|---|---|---|
| ![](figures/app_predict.png) | ![](figures/app_compare.png) | ![](figures/app_explore.png) |

## 結構
```
admitml/core.py      資料載入、模型建立、評估、ROC、排列重要性、預測
scripts/train_all.py 批次訓練與輸出圖表
tests/test_ml.py     重現 notebook 數據與單調性檢查
app.py               Streamlit + Plotly 介面
```

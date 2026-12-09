# 半導體廠餘氫回收與低碳能源評估（Python 版）

本資料夾是 `fab-hydrogen-esg` 的 **Python 計算核心與分析**。網頁版（上一層 `index.html`）負責展示；所有碳排計算、敏感度分析與工廠監測模擬都以這裡的 Python 程式為準，並用 Streamlit + Plotly 做成互動儀表板。

## 主要結論（預設參數）

| 項目 | 結果 |
|---|---|
| 台灣電網（0.466 kg/kWh）電解製氫排放 | 25.6 kg CO2e/kg，**高於**灰氫 11；電力係數需低於 0.20 才比灰氫低碳 |
| 餘氫流量 280,000 L/min、回收率 80%、運轉率 95% | 每年可回收約 10,055 公噸氫氣 |
| 回收後回用製程 vs. 燃料電池發電 | 減碳 101,235 vs. 68,645 公噸 CO2e，回用約為發電的 1.47 倍 |
| 敏感度分析 | 影響最大的是**回收率**與**餘氫流量**；電力排碳係數影響最小 |
| 電網低碳化情境 | 電網越乾淨，餘氫拿去發電的減碳價值越低；電網零碳時只剩回用有效益 |

![能源比較](figures/1_energy.png)
![損益平衡](figures/2_breakeven.png)
![敏感度](figures/3_sensitivity.png)
![電網情境](figures/4_grid_scenarios.png)
![工廠模擬](figures/5_simulation.png)

## 程式架構

```
esg/
├─ constants.py   常數與資料來源（IPCC AR5、IEA 2024、經濟部能源署 114 年電力排碳係數）
├─ model.py       電解製氫排放、損益平衡電力係數、餘氫回收試算（dataclass 參數）、敏感度分析、電網情境
└─ simulation.py  智慧工廠監測模擬：5 台機台 → 2 個資料收集器（佇列、每 5 分鐘批次上傳）→ MES／雲端
                  → ESG 指標；可注入純化器故障（純度 < 99.99% 時改送焚燒並告警）與機台保養停機
scripts/make_report.py  產生 figures/*.png 與 data/*.csv（敏感度、電網情境、12 小時模擬資料與事件紀錄）
tests/test_model.py     10 項單元測試
app.py                  Streamlit 儀表板：能源比較、製氫途徑、回收試算與敏感度、工廠監測模擬
```

## 執行

```bash
pip install -r requirements.txt
python tests/test_model.py
python scripts/make_report.py
streamlit run app.py          # 或雙擊 run_app.bat
```

## 儀表板畫面

![回收試算與敏感度](figures/app_calc.png)
![工廠監測模擬](figures/app_monitor.png)

## 資料來源

- IPCC AR5 WG3 Annex III：各發電技術生命週期排放中位數與範圍
- IEA Global Hydrogen Review 2024：灰氫 10–12、燃煤氣化 22–26 kg CO2e/kg H2
- 經濟部能源署：114 年度產業電力排碳係數 0.466、公用售電業 0.467 kg CO2e/kWh
- 電解耗電 55 kWh/kg、燃料電池效率 50%、純化耗電 2 kWh/kg 為假設值，可在儀表板調整

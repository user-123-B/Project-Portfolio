# 物流工廠出貨資料庫系統（SQL Server → SQLite＋Python 前端）

資料庫系統期末報告。原版以 Microsoft SQL Server（T-SQL）實作，本資料夾把同一套資料庫移植到 SQLite，
並加上 Streamlit 操作介面，不需安裝 SQL Server 就能執行、展示。

## 執行
```bash
pip install -r requirements.txt
python tests/test_db.py     # 22 項測試
streamlit run app.py        # 或雙擊 run_app.bat，瀏覽器開 http://localhost:8501
```

## 內容
| 分頁 | 功能 |
|---|---|
| 營運總覽 | 出貨數、準時率、狀態分布、區域金額、車輛裝載率（Q4）、`v_出貨總覽` 檢視表 |
| 查詢 Q1–Q9 | 可調參數執行九題查詢，T-SQL 原文與 SQLite 版並排，附移植說明 |
| 出貨作業 | 派車（檢查車輛可用、載重、當日占用、司機在職）與出貨狀態機 |
| 新增訂單 | 訂單、明細、出貨單在同一交易內寫入，任一步失敗整筆回復 |
| 資料表與 ER 圖 | 8 張表的關聯圖與資料瀏覽 |

| 營運總覽 | 查詢對照 | 出貨作業 |
|---|---|---|
| ![](images/app_overview.png) | ![](images/app_query.png) | ![](images/app_ship.png) |

## T-SQL → SQLite 主要差異
| T-SQL | SQLite |
|---|---|
| `TOP 10` | `LIMIT 10` |
| `DECLARE @x` | 具名參數 `:x` |
| `ISNULL` | `IFNULL` |
| `DATEDIFF(DAY, a, b)`、`DATEADD` | `julianday(b) - julianday(a)`、`date(d, '+1 day')` |
| `STRING_AGG ... WITHIN GROUP (ORDER BY)` | 子查詢先排序再 `group_concat` |
| 遞迴 CTE＋`OPTION (MAXRECURSION)` | `WITH RECURSIVE` |
| `N'中文'` | `'中文'`（SQLite 一律 UTF-8） |

`tools_convert.py` 會把 `sql/sqlserver/01、02` 自動轉成 `sql/sqlite/`；查詢則逐題手動改寫於 `logistics/queries.py`。

## 結構
```
sql/sqlserver/          原版 T-SQL（01 建表、02 測試資料、03 查詢 Q1–Q9）
sql/sqlite/             SQLite 版建表與資料
logistics/db.py         連線、派車檢查、出貨狀態機、新增訂單交易
logistics/queries.py    Q1–Q9 SQLite 版與移植說明
app.py                  Streamlit 介面
tests/test_db.py        筆數、九題查詢、CHECK／FK 約束、狀態機、交易回復
```

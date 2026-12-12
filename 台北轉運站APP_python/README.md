# 台北轉運站 APP 系統（Python 實作）

「系統分析與設計」課程（洪敏雄 教授）作業 1～4 以「台北轉運站 APP 系統」為目標系統，依序完成需求擷取、
使用案例模型、物件導向分析模型與設計模型。本專案把這些模型實作成可以操作的 APP：

- **後端 Python**（Flask＋SQLite）：照分析模型的 **邊界－控制－實體（BCE）** 分層撰寫，控制類別名稱對應作業 3、4 的強韌圖與設計類別圖。
- **前端 HTML／CSS／JavaScript**：手機 APP 介面（桌機瀏覽時顯示在手機框中），支援 **繁體中文、English、日本語**，會員的語言偏好會存在資料庫。
- **客運業者後台**：模擬外部動作者「客運公司」登錄延誤、取消、換月台，系統即時推播給已購票會員。

| 語言 | 行數 | 用途 |
|---|---|---|
| Python | 約 1,560（64%） | 控制類別、REST API、資料庫、外部服務模擬、測試、架構圖產生 |
| JavaScript | 約 660 | APP 畫面、路由、三國語言字典 |
| HTML／CSS | 約 220 | 版面與樣式 |

## 執行

```bat
run_app.bat        :: 安裝 flask、segno 後啟動，並自動開啟瀏覽器
```
或 `pip install -r requirements.txt` 後執行 `python app.py`。
- APP：http://127.0.0.1:5803
- 客運業者後台：http://127.0.0.1:5803/operator
- `python app.py --reset` 清除資料，重新產生今天起 8 天的班次
- `python tests/test_tbs.py`（或 `run_tests.bat`）：13 項測試

示範用資料：簡訊驗證碼會直接顯示在畫面上（模擬簡訊）；測試信用卡 `4111 1111 1111 1111` 付款成功、`4000 0000 0000 0002` 模擬餘額不足（替代流程 4a）。

## 九個使用案例的實作

| 使用案例（作業 2） | 控制類別 | 實作重點 |
|---|---|---|
| 註冊會員 | MemberControl | 手機格式檢查、6 碼簡訊驗證碼（5 分鐘、錯 5 次鎖定）、PBKDF2 密碼雜湊 |
| 登入系統 | MemberControl | Token 工作階段（7 天），個人資料、常用乘客、語言偏好 |
| 查班次資訊 | SearchControl、TripInfoControl | 出發地／目的地／日期，依時間、票價、剩餘座位排序，業者篩選；查無班次顯示替代流程 2a |
| 預約座位 | CartControl | 座位圖選位，加入購物車即鎖定 10 分鐘；交易內檢查，多人同時搶同一座位只有一人成功 |
| 執行付款交易 | TransactionControl、OrderStatusControl | 信用卡（Luhn、效期、CVV、分期）、超商代碼（24 小時）、LINE Pay／Apple Pay／街口；失敗可重新付款或取消，逾時自動取消並釋放座位 |
| 產生電子票券 | TicketControl | QR Code（segno 產生 SVG）或超商取票代碼 |
| 通知班次異動 | OperatorControl、NotificationControl | 業者登錄延誤／取消／換月台 → 推播已購票會員；出發前 30 分鐘候車提醒 |
| 辦理退票、改票 | RefundChangeControl | 出發前 24 小時以上手續費 10%、24 小時內 20%、30 分鐘內不可退；業者取消全額退費；改票限同路線、出發前 1 小時 |
| 查詢紀錄、客服回饋 | HistoryControl、FeedbackControl | 即將出發／歷史車票、訂單紀錄、客服表單 |

## 畫面

| 查班次 | 選座位 | 購物車 | 付款失敗（替代流程） |
|---|---|---|---|
| ![](images/03_results.png) | ![](images/04_seats.png) | ![](images/05_cart.png) | ![](images/07_pay_fail.png) |
| **電子票券** | **退票試算** | **異動通知** | **日本語介面** |
| ![](images/10_ticket_qr.png) | ![](images/11_refund.png) | ![](images/12_notes.png) | ![](images/13_ja.png) |

客運業者後台：

![](images/14_operator.png)

## 系統架構

![](images/architecture.png)

運作腳本圖（A 查班次訂位、B 執行付款交易、C 班次異動通知）：

![](images/scenario.png)

draw.io 原始檔在 `docs/`，可用 `python tools_diagram.py docs` 重新產生。

## 檔案結構

```
app.py               啟動伺服器、組裝控制類別
tbs/boundary.py      邊界類別：REST API
tbs/control.py       控制類別：查詢、座位鎖定、交易、票券、訂單狀態、退改票、通知、客服、業者
tbs/db.py            實體資料表（SQLite）與班次種子資料（5 家業者、8 個站、去回程）
tbs/services.py      外部動作者模擬：簡訊閘道、銀行／第三方支付、通知服務
static/              APP 介面（index.html、app.js、i18n.js、style.css）與業者後台 operator.html
tests/test_tbs.py    13 項測試（主流程、替代流程、併發搶位、退票規則、API 端到端）
docs/                系統架構圖與運作腳本圖（draw.io）
```

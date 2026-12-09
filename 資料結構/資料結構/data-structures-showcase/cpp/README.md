# 資料結構實作（C++17）：停車場計費 × 自動販賣機 × 運算式轉換

> 中國文化大學 資訊工程學系　張育嘉（B2202803）
> 資料結構課程作業延伸｜C++17、CMake，未使用 STL 演算法實作核心結構

同資料夾的 `data-structures-showcase` 是網頁版的互動展示；本專案用 **C++ 從頭實作** 同一套系統背後的資料結構，並加上單元測試與效能實測，用數據驗證課堂上的時間複雜度。

## 實作內容

| 資料結構／演算法 | 檔案 | 用在哪裡 | 時間複雜度 |
|---|---|---|---|
| 環狀佇列 `Queue<T>`（自動擴容） | `containers.hpp` | 停車場入口排隊 | enqueue／dequeue 攤銷 O(1) |
| 固定長度環狀紀錄 `RingLog<T>` | `containers.hpp` | 販賣機保留最近 8 筆交易 | O(1) |
| 堆疊 `Stack<T>` | `containers.hpp` | 調度場演算法、後序求值 | O(1) |
| 最小堆積 `MinHeap<T, Cmp>` | `containers.hpp` | 取得離入口最近的空車位 | push／pop O(log n) |
| 雜湊表 `HashTable<V>`（鏈結法、負載因子 > 0.75 重新雜湊） | `containers.hpp` | 以車牌查入場紀錄、月租會員 | 平均 O(1) |
| 有限硬幣找零：貪婪法 vs 動態規劃 | `algorithms.cpp` | 販賣機判斷能否找零 | DP：O(金額 × 硬幣總數) |
| 調度場演算法：中序 → 後序／前序、後序求值 | `algorithms.cpp` | 運算式轉換 | O(n) |
| 有限狀態機 `VendingMachine` | `systems.cpp` | 販賣機：待機 → 已投幣 → 出貨 | — |

## 編譯與執行

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
./build/ds_demo          # 互動選單（Windows：build\Release\ds_demo.exe）
./build/ds_demo --demo   # 自動示範全部功能
./build/ds_tests         # 單元測試
```

沒有 CMake 時也可以直接用 g++：

```bash
g++ -std=c++17 -O2 -Iinclude src/*.cpp -o ds_demo
```

## 執行畫面

### 停車場：雜湊表 × 最小堆積 × 佇列

10 個車位停滿後，第 11、12 台車進入佇列；有車離場時，車位放回最小堆積，再由佇列中的車依序入場。月租車（MBR-0001）停車費為 0；停超過一天時，每 24 小時上限 300 元。

![停車場](images/demo_parking.png)

### 自動販賣機：有限狀態機 × 動態規劃找零

每次出貨前，先用動態規劃確認機器內的零錢湊得出找零金額，湊不出來就退款，避免「收了錢卻找不開」。

![販賣機](images/demo_vending.png)

### 運算式轉換：調度場演算法

逐步列出每個符號讀入時堆疊與輸出的變化；`^` 為右結合，所以 `2 ^ 3` 不會先被彈出。

![運算式](images/demo_expr.png)

### 找零：貪婪法為什麼不夠

硬幣數量有限時，貪婪法可能「有解卻找不開」：找 60 元、機器只有 50 元×1 與 20 元×3 時，貪婪法先拿 50 元，剩下的 10 元找不開；動態規劃會改用 20 元×3。

![找零](images/demo_change.png)

## 效能實測

在 n 筆資料中查詢 2000 次（雜湊表 vs 線性搜尋），以及做 200 次「取最小值再放回」（最小堆積 vs 每次重新排序）：

![效能](images/demo_bench.png)

- **線性搜尋**：耗時隨 n 線性成長，n 從 1,000 增加到 50,000 時，耗時大約增加 100 倍。**雜湊表**幾乎不受 n 影響，符合平均 O(1)。
- **每次重新排序**：耗時隨 n log n 成長。**堆積**每次只需 O(log n)，在 n = 50,000 時快了將近 100 倍。

（`./build/ds_demo --bench` 會額外輸出 CSV，可以貼到試算表畫圖。實際數字依電腦而異。）

## 單元測試

共 92 項檢查，包括：佇列擴容與環狀繞回、500 筆隨機資料驗證堆積排序、雜湊表重新雜湊後的負載因子、以暴力法驗證 DP 找零在 200 組隨機庫存下都是最少枚數、右結合運算子、括號不成對與除以零的例外處理、停車費邊界（15、16 分鐘、超過一天）、販賣機零錢不足與售完。

![測試](images/tests.png)

## 檔案結構

```
include/ds/containers.hpp   Queue、RingLog、Stack、MinHeap、HashTable（樣板類別）
include/ds/algorithms.hpp   找零、運算式、停車費的介面
include/ds/systems.hpp      ParkingLot、VendingMachine 類別
src/algorithms.cpp          演算法實作
src/systems.cpp             應用系統實作
src/main.cpp                主控台互動介面（ANSI 彩色、中文寬度對齊）
tests/test_main.cpp         單元測試
CMakeLists.txt
```

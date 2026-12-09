# 虛擬寵物（C++17 物件導向版）

> 中國文化大學 資訊工程學系　張育嘉（B2202803）
> 物件導向課程作品延伸｜C++17、CMake

原作品 `virtual_pet.html` 是網頁版的養寵物遊戲。本專案用 **C++ 重新設計類別架構**，把網頁版裡散在各處的邏輯整理成抽象類別、繼承與多型，並補上單元測試。

## 物件導向設計重點

![UML 類別圖](images/class_diagram.png)

| 概念 | 在本專案的實作 |
|---|---|
| **抽象類別、純虛擬函式** | `Pet` 宣告 `species()`、`toys()`、`traits()`、`speak()`、`art()` 為純虛擬函式，不能直接建立 `Pet` 物件 |
| **繼承** | `Cat`、`Dog`、`Rabbit` 繼承 `Pet`；`LivingRoom`、`Bedroom`、`Park` 繼承 `Place` |
| **多型** | `Game::tick()` 透過 `Pet&` 呼叫 `tick()`，貓、狗、兔子依各自的 `traits()` 以不同速度變餓、變累 |
| **覆寫（override）** | `Dog::onPlay()` 先呼叫 `Pet::onPlay()`，再額外扣飽食度（狗玩完會餓）；`Cat`、`Dog` 覆寫 `placePreference()`，貓在公園會不開心、狗會開心 |
| **樣板方法模式** | `Pet::play()` 固定「檢查狀態 → 取得玩具 → 呼叫 `onPlay()`」的流程，細節交給衍生類別 |
| **封裝** | 狀態欄位設為 `protected`／`private`，只能透過 `feed()`、`play()` 等方法修改，並一律限制在 0–100 |
| **組合與智慧指標** | `Game` 以 `std::vector<std::unique_ptr<Pet>>` 擁有多隻寵物，離開時自動釋放 |
| **觀察者模式** | `Game` 發生事件時通知所有 `Observer`；`ConsoleLogger` 負責顯示，`AchievementTracker` 負責判斷成就，兩者互不相干 |
| **工廠函式** | `makePet("Dog", "旺財")` 依字串建立正確的衍生類別；讀檔時也靠它重建物件 |
| **例外處理** | 自訂 `PetError`（睡覺時餵食、體力不足、未知種類），`Game` 捕捉後轉成警告事件，程式不會中止 |

## 編譯與執行

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
./build/virtual_pet          # 互動遊戲（Windows：build\Release\virtual_pet.exe）
./build/virtual_pet --demo   # 自動示範
./build/pet_tests            # 單元測試
```

遊戲指令：`feed 0-2`、`play 0-1`、`clean`、`sleep`、`wait 回合數`、`go Park`、`rain`／`sun`、`adopt Dog 旺財`、`pets`、`pick 編號`、`save`、`load`、`achieve`、`q`。離開時會自動存檔。

## 執行畫面

### 多型：同樣經過 15 回合，三種寵物的變化不同

在下雨的公園待 15 回合後，狗餓得最快，但因為喜歡公園，快樂度仍有 62；貓不喜歡公園，快樂度掉到 29，並觸發「不開心」警告。

![多型](images/demo_1.png)

### 照顧寵物與例外處理

吃太飽、睡覺時餵食、已經在睡又叫牠睡，都會丟出 `PetError`。`Game` 捕捉例外後改發警告事件，遊戲繼續進行。

![照顧](images/demo_2.png)

### 存檔讀檔與成就

讀檔時依存檔裡的種類字串，由工廠重新建立 `Cat`／`Dog`／`Rabbit` 物件。成就系統是另一個觀察者，不需要修改 `Game` 的程式就能加入。

![存檔與成就](images/demo_3.png)

## 單元測試

測試項目包括：透過基底類別指標呼叫得到不同實作、狗比貓餓得快、`Dog::onPlay` 的覆寫效果、地點偏好、數值上下限、各種例外、睡飽自動醒來、升級、觀察者收到的事件數量、存檔後讀回的資料一致。

![測試](images/tests.png)

## 檔案結構

```
include/pet/Pet.hpp          Pet 抽象類別、Cat／Dog／Rabbit、PetError、工廠
include/pet/Environment.hpp  Place 抽象類別與三個地點、天氣
include/pet/Game.hpp         Game、Observer、AchievementTracker
src/Pet.cpp  src/Game.cpp    實作
src/main.cpp                 主控台介面（ANSI 彩色狀態列、ASCII 寵物圖）
tests/test_main.cpp          單元測試
docs/class_diagram.dot       UML 類別圖原始檔（Graphviz）
```

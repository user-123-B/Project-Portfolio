# 數位系統導論實作｜從邏輯閘到微控制器

> 中國文化大學 資訊工程學系　張育嘉（B2202803）
> 工具：Tinkercad Circuits（74HC 系列 CMOS 邏輯 IC、CD4511、Arduino UNO）、Python（真值表與時序驗證）

這個專案整理我在「數位系統導論」課程完成的 Tinkercad 電路實作。內容由淺入深：開關與 LED → 組合邏輯 → BCD 解碼 → 正反器 → 同步計數器，最後延伸到 Arduino 微控制器。
每個實作都附上 **Tinkercad 線上連結（可直接開啟並按「開始模擬」）**、邏輯圖、真值表或時序圖，以及我在整理時發現的設計檢討。

| # | 實作 | 主要元件 | 數位概念 | 線上模擬 |
|---|---|---|---|---|
| 0 | [DIP 開關與 LED](#lab0) | DIP 開關、LED | 低態動作（active-low）輸入 | [開啟](https://www.tinkercad.com/things/iB36xnbLFvf) |
| 1 | [OR／XOR 組合邏輯](#lab1) | 74HC32、74HC86 | 布林代數、真值表 | [開啟](https://www.tinkercad.com/things/7WfUmaej4pr) |
| 2 | [CD4511 七段顯示器](#lab2) | CD4511、七段顯示器 | BCD 解碼、遮沒 | [開啟](https://www.tinkercad.com/things/hR5Pon4czOO) |
| 3 | [JK 正反器組成 D 型正反器](#lab3) | 74HC73、74HC00、函數產生器 | 正反器特性方程式、邊緣觸發 | [開啟](https://www.tinkercad.com/things/2YMJLjFaXDr) |
| 4 | [3 位元同步計數器](#lab4) | 74HC73 ×2、74HC08 | 同步計數器設計 | [開啟](https://www.tinkercad.com/things/3nQfTkvd8kv) |
| E1 | [按鈕控制 PMOS＋繼電器](#ext1) | Arduino、PMOS、繼電器、二極體 | 高側開關、飛輪二極體 | [開啟](https://www.tinkercad.com/things/bEgcpwpUn8G) |
| E2 | [光敏電阻與 PWM 燈控](#ext2) | Arduino、LDR、電位器、9 LED | ADC、PWM、非阻塞計時 | [開啟](https://www.tinkercad.com/things/dYOJaBjNGFr) |

```
digital-logic-labs/
├─ README.md               ← 本文件（各實作說明）
├─ docs/數位系統導論_實作整理.pdf
├─ images/                 ← Tinkercad 截圖、邏輯圖、時序圖
├─ arduino/                ← E1、E2 的 Arduino 程式（可直接貼到 Tinkercad 或 Arduino IDE）
└─ tools/verify_labs.py    ← 用 Python 重新推導真值表／計數序列並畫時序圖
```

> 各實作的接線是從 Tinkercad 原始設計逐一讀出元件接腳與網路（netlist）後整理，邏輯式與真值表都可用 `python tools/verify_labs.py` 重現。

---

<a id="lab0"></a>
## Lab 0｜DIP 開關與 LED

![DIP 開關與 LED](images/lab0_dip_led.jpg)

- 1.5 V 電池正極接到四顆 LED 的陽極，每顆 LED 的陰極各經過 DIP 開關的一路再接到負極。
- 開關 ON 時迴路接通、LED 亮；這是後面所有實驗「用開關產生 0／1 輸入」的基礎。
- **檢討**：實體電路中 1.5 V 低於白、藍光 LED 的順向電壓（約 2.8–3.2 V），且沒有限流電阻；實作時應改用 5 V 並串聯 220 Ω–1 kΩ 電阻。

---

<a id="lab1"></a>
## Lab 1｜OR／XOR 組合邏輯

![OR XOR 電路](images/lab1_or_xor.jpg)

![邏輯圖](images/lab1_logic.png)

四個 DIP 開關 S1–S4 一端接 5 V，另一端接到閘的輸入：

- **X = S1 + S2**（74HC32 第 1 組 OR）→ 紅燈
- **Y = S3 + S4**（74HC32 第 4 組 OR）→ 黃燈
- **Z = X ⊕ Y = (S1 + S2) ⊕ (S3 + S4)**（74HC86 第 4 組 XOR）→ 藍燈

| S1 S2 | S3 S4 | X（紅） | Y（黃） | Z（藍） |
|:-:|:-:|:-:|:-:|:-:|
| 00 | 00 | 0 | 0 | 0 |
| 有任一為 1 | 00 | 1 | 0 | **1** |
| 00 | 有任一為 1 | 0 | 1 | **1** |
| 有任一為 1 | 有任一為 1 | 1 | 1 | 0 |

意義：藍燈代表「**恰好只有一組**開關被打開」——兩組都沒開或兩組都開時藍燈熄滅。完整 16 列真值表見 `tools/verify_labs.py` 的輸出。

**檢討**：開關 OFF 時閘的輸入是懸空的，Tinkercad 會把它當成 0，但實體 CMOS 輸入懸空會隨雜訊亂跳，應在每個輸入加 10 kΩ 下拉電阻。

---

<a id="lab2"></a>
## Lab 2｜CD4511 BCD 對七段顯示器解碼

![CD4511](images/lab2_cd4511.jpg)

- DIP 開關 1–4 依序接到 CD4511 的 **D（MSB）、C、B、A（LSB）**，形成 4 位元 BCD 輸入。
- CD4511 內含鎖存器、解碼器與驅動器；本電路 LE 接地（不鎖存，輸入直接通過）、LT 與 BI 接 5 V（不測試、不遮沒）。
- 七個輸出 a–g 各串 1 kΩ 電阻驅動七段顯示器。

| 輸入 DCBA | 0000 | 0001 | 0010 | 0011 | 0100 | 0101 | 0110 | 0111 | 1000 | 1001 | 1010–1111 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 顯示 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 遮沒（全暗） |

**檢討（整理時發現）**：CD4511 的輸出為**高態驅動**，應搭配**共陰極**七段顯示器；但 Tinkercad 中的顯示器被設定為**共陽極**、COM 接 5 V。這會讓亮暗相反：輸入 0–9 時應亮的段反而熄滅；而輸入 ≥ 10 時 CD4511 遮沒（a–g 全為 LOW），在共陽極接法下反而七段全亮，看起來像「8」。原截圖中開關全部 ON（輸入 1111）、電流約 22 mA、顯示器全亮，正好符合這個推論。修正方式：把顯示器改為共陰極、COM 改接 GND。另外 DCBA 四個輸入也應加下拉電阻。

---

<a id="lab3"></a>
## Lab 3｜用 JK 正反器組成 D 型正反器

![D 型正反器](images/lab3_d_ff.jpg)

![邏輯圖](images/lab3_logic.png)

- 開關輸出當作 **D**，直接接 74HC73 的 **J**；同時送進 74HC00 的一個 NAND 閘（兩輸入接在一起當反相器）得到 **D̄**，接到 **K**。
- 代入 JK 特性方程式 Q⁺ = J·Q̄ + K̄·Q，令 J = D、K = D̄：Q⁺ = D·Q̄ + D·Q = **D**。
- 時脈來自函數產生器（1.1 kHz）；Q 接紅燈、Q̄ 接綠燈，兩燈永遠一亮一暗。R̄（清除）接 5 V 保持不清除。

![D 型正反器時序](images/lab3_timing.png)

**檢討**：函數產生器設定為三角波，Tinkercad 會依門檻轉成數位時脈，但實體電路緩慢的邊緣容易造成多次觸發，應改用方波（或加施密特觸發器 74HC14）。

---

<a id="lab4"></a>
## Lab 4｜3 位元同步二進位計數器

![同步計數器](images/lab4_counter.jpg)

![邏輯圖](images/lab4_logic.png)

用三個 JK 正反器（兩顆 74HC73）與一個 AND 閘（74HC08）設計，所有正反器**共用同一個時脈**（同步）：

| 正反器 | J = K（T 輸入） | 何時翻轉 |
|---|---|---|
| FF0（Q0，橘燈） | 1（接 5 V） | 每個時脈都翻轉 |
| FF1（Q1，白燈） | Q0 | Q0 = 1 時翻轉 |
| FF2（Q2，綠燈） | Q0 · Q1 | Q0 = Q1 = 1 時翻轉 |

計數序列：000 → 001 → 010 → … → 111 → 000（模 8 上數）。

![計數器時序](images/lab4_timing.png)

**檢討**：Tinkercad 中時脈設為 20 kHz，LED 閃得太快肉眼只看得到「半亮」，展示時建議把頻率降到 1–2 Hz 才看得出二進位計數；也可以把 Q2Q1Q0 接到 Lab 2 的 CD4511，直接顯示 0–7。

---

<a id="ext1"></a>
## 延伸 E1｜Arduino 按鈕控制 PMOS 與繼電器

![繼電器](images/ext1_relay.jpg)

程式：[`arduino/relay_pushbutton/relay_pushbutton.ino`](arduino/relay_pushbutton/relay_pushbutton.ino)

- 按鈕一端接 D4（以 10 kΩ 上拉到 5 V）、另一端接地，平時讀到 HIGH，按下時讀到 LOW。
- D12 驅動 **P 通道 MOSFET 高側開關**：閘極以 10 kΩ 上拉到 5 V（預設關閉），D12 輸出 LOW 時 PMOS 導通、繼電器線圈通電，9 V 電池經繼電器接點點亮燈泡。
- 線圈並聯**飛輪二極體**，吸收線圈斷電時的反向電動勢，保護 MOSFET。
- 指示 LED 陽極經 150 Ω 接 5 V、陰極接 D12，因此 D12 = LOW（繼電器動作）時同步亮起。

這一題把前面「0／1 邏輯準位」連到實際功率元件：微控制器的 5 V 小電流訊號，透過電晶體與繼電器控制另一組電源。

---

<a id="ext2"></a>
## 延伸 E2｜光敏電阻偵測與 PWM 燈控

![LDR PWM](images/ext2_ldr_pwm.jpg)

程式：[`arduino/ldr_pwm_leds/ldr_pwm_leds.ino`](arduino/ldr_pwm_leds/ldr_pwm_leds.ino)

- 光敏電阻與 10 kΩ 組成分壓電路接 A0；電位器接 A1。
- A1 讀值（0–1023）以 `map()` 轉成 PWM（0–255）控制 D9 那顆 LED 的亮度（程式註解寫「藍色 LED」，實際接在 D9 的是橘色 LED）。
- 依 A0 判斷明暗（門檻 500）：亮環境時 8 顆 LED 跑**流水燈**，暗環境時切換為**呼吸燈**；以 `millis()` 做非阻塞計時，並每 0.5 秒輸出序列埠資訊。

**檢討**：呼吸燈模式對 D2、D4、D7、D8 呼叫 `analogWrite()`，但 UNO 只有 D3、D5、D6、D9、D10、D11 支援 PWM，其他腳位只會全亮或全滅，所以 8 顆裡只有 4 顆真正在「呼吸」。改進方式是把 LED 移到 PWM 腳位，或改用軟體 PWM。

---

## 學到的事

1. **布林式要能對到實體接腳**：整理時我從 Tinkercad 讀出每個 IC 接腳的連線，再反推出布林式，才發現 Lab 2 共陽／共陰的問題。
2. **模擬器會原諒的事，實體電路不會**：懸空輸入、三角波時脈、缺少限流電阻，在 Tinkercad 都能「正常」運作，但實際接線時都會出問題。
3. **從邏輯到韌體**：正反器、計數器是微控制器內部暫存器與計時器的基礎；延伸題中的上拉電阻、PWM、非阻塞計時，正是我之後走韌體方向會天天用到的概念。

## 授權

課程作業整理，僅供學習與作品集展示使用。

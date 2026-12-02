/*
  工業物聯網期末專題：機台健康監測節點（IIoT Machine Health Node）
  平台：Tinkercad Circuits（Arduino UNO R3）／Arduino IDE
  作者：張育嘉 B2202803

  功能
  1. 每秒取樣：馬達溫度（TMP36）、振動速度（可變電阻模擬，0–10 mm/s）、馬達電流（可變電阻模擬，0–5 A）
  2. 移動平均濾波（5 點），降低雜訊
  3. 預測性維護：以最近 20 筆振動值做線性迴歸，估算「幾秒後超過警報門檻」（ETA）
  4. 狀態判斷：NORMAL → PREDICT（預警）→ WARNING → ALARM，以綠／黃／紅 LED、蜂鳴器與 LCD 顯示
  5. 每秒以 JSON 輸出一筆資料（與 MQTT payload 相同格式），課堂 ESP32 版本可直接改為 MQTT 發布
  6. 按鈕：確認告警（關閉蜂鳴器）；長按 2 秒重設統計

  接腳
  A0  TMP36 溫度感測器（Vout）
  A1  可變電阻 1：振動速度（mm/s）
  A2  可變電阻 2：馬達電流（A）
  D2  按鈕（另一腳接 GND，使用內建上拉）
  D5  綠色 LED（正常）       D6  黃色 LED（預警／警告）   D7  紅色 LED（警報）
  D8  蜂鳴器（Piezo）
  A4/A5  LCD 16x2（I2C，位址 0x20，Tinkercad 預設）
*/
#include <Adafruit_LiquidCrystal.h>

// ---------------- 接腳
const uint8_t PIN_TEMP = A0, PIN_VIB = A1, PIN_CUR = A2;
const uint8_t PIN_BTN = 2, LED_G = 5, LED_Y = 6, LED_R = 7, PIN_BUZ = 8;

// ---------------- 門檻（振動參考 ISO 10816-3 中型機台分區：2.3／4.5／7.1 mm/s）
const float VIB_WARN = 4.5, VIB_ALARM = 7.1;
const float TEMP_WARN = 60.0, TEMP_ALARM = 75.0;
const float CUR_WARN = 3.5, CUR_ALARM = 4.5;
const int   ETA_PREDICT = 60;          // 預估 60 秒內會超過警報門檻 → 預警
const unsigned long PERIOD = 1000;     // 取樣週期 1 秒

// ---------------- 濾波與趨勢
const uint8_t AVG_N = 5, TREND_N = 20;
float bufT[AVG_N], bufV[AVG_N], bufI[AVG_N];
float trend[TREND_N];
uint8_t avgIdx = 0, avgCnt = 0, trCnt = 0;

enum State { NORMAL, PREDICT, WARNING, ALARM };
const char *STATE_NAME[] = {"NORMAL", "PREDICT", "WARNING", "ALARM"};
State state = NORMAL;
bool acked = false;
unsigned long lastSample = 0, seq = 0, btnDown = 0, alarmCount = 0;

Adafruit_LiquidCrystal lcd(0);

float avgOf(float *b) {
  float s = 0;
  for (uint8_t i = 0; i < avgCnt; i++) s += b[i];
  return s / avgCnt;
}

// 最小平方法：回傳每秒斜率
float slopeOf(float *y, uint8_t n) {
  if (n < 5) return 0;
  float sx = 0, sy = 0, sxy = 0, sxx = 0;
  for (uint8_t i = 0; i < n; i++) { sx += i; sy += y[i]; sxy += i * y[i]; sxx += (float)i * i; }
  float d = n * sxx - sx * sx;
  return d == 0 ? 0 : (n * sxy - sx * sy) / d;
}

void pushTrend(float v) {
  if (trCnt < TREND_N) trend[trCnt++] = v;
  else { for (uint8_t i = 1; i < TREND_N; i++) trend[i - 1] = trend[i]; trend[TREND_N - 1] = v; }
}

void setOutputs(int s) {   // 用 int：避免 Arduino 自動產生函式原型時 State 尚未宣告
  digitalWrite(LED_G, s == NORMAL);
  digitalWrite(LED_Y, s == PREDICT || s == WARNING);
  digitalWrite(LED_R, s == ALARM);
  if (s == ALARM && !acked) tone(PIN_BUZ, 1000, 300);
  else if (s == WARNING && !acked) tone(PIN_BUZ, 600, 80);
}

void setup() {
  Serial.begin(9600);
  pinMode(PIN_BTN, INPUT_PULLUP);
  pinMode(LED_G, OUTPUT); pinMode(LED_Y, OUTPUT); pinMode(LED_R, OUTPUT); pinMode(PIN_BUZ, OUTPUT);
  lcd.begin(16, 2);
  lcd.setBacklight(1);
  lcd.print("IIoT Node M1");
  lcd.setCursor(0, 1);
  lcd.print("Booting...");
  Serial.println(F("{\"node\":\"M1\",\"event\":\"boot\",\"topic\":\"factory/line1/M1/telemetry\"}"));
}

void loop() {
  // ---- 按鈕：短按確認告警，長按 2 秒重設
  bool pressed = digitalRead(PIN_BTN) == LOW;
  if (pressed && btnDown == 0) btnDown = millis();
  if (!pressed && btnDown) {
    unsigned long held = millis() - btnDown;
    btnDown = 0;
    if (held >= 2000) { trCnt = 0; alarmCount = 0; acked = false; Serial.println(F("{\"node\":\"M1\",\"event\":\"reset\"}")); }
    else if (state >= WARNING) { acked = true; noTone(PIN_BUZ); Serial.println(F("{\"node\":\"M1\",\"event\":\"ack\"}")); }
  }

  if (millis() - lastSample < PERIOD) return;
  lastSample = millis();

  // ---- 取樣與換算
  float tempC = (analogRead(PIN_TEMP) * 5.0 / 1023.0 - 0.5) * 100.0;   // TMP36：10 mV/°C，0.5 V 偏移
  float vib = analogRead(PIN_VIB) * 10.0 / 1023.0;                       // 0–10 mm/s
  float cur = analogRead(PIN_CUR) * 5.0 / 1023.0;                        // 0–5 A

  bufT[avgIdx] = tempC; bufV[avgIdx] = vib; bufI[avgIdx] = cur;
  avgIdx = (avgIdx + 1) % AVG_N;
  if (avgCnt < AVG_N) avgCnt++;
  float t = avgOf(bufT), v = avgOf(bufV), i = avgOf(bufI);

  // ---- 預測性維護：振動趨勢與剩餘時間
  pushTrend(v);
  float slope = slopeOf(trend, trCnt);                 // mm/s 每秒
  int eta = -1;                                        // -1 表示沒有上升趨勢
  if (slope > 0.005 && v < VIB_ALARM) eta = (int)((VIB_ALARM - v) / slope);

  // ---- 狀態判斷（取最嚴重者）
  State s = NORMAL;
  if (eta >= 0 && eta <= ETA_PREDICT) s = PREDICT;
  if (v >= VIB_WARN || t >= TEMP_WARN || i >= CUR_WARN) s = WARNING;
  if (v >= VIB_ALARM || t >= TEMP_ALARM || i >= CUR_ALARM) s = ALARM;
  if (s != state) {
    if (s == ALARM) alarmCount++;
    if (s > state || s < WARNING) acked = false;   // 狀態升級或解除時，重新啟用蜂鳴器
    state = s;
  }
  setOutputs(state);

  // ---- JSON（等同 MQTT 主題 factory/line1/M1/telemetry 的 payload）
  seq++;
  Serial.print(F("{\"node\":\"M1\",\"seq\":")); Serial.print(seq);
  Serial.print(F(",\"temp\":")); Serial.print(t, 1);
  Serial.print(F(",\"vib\":")); Serial.print(v, 2);
  Serial.print(F(",\"cur\":")); Serial.print(i, 2);
  Serial.print(F(",\"slope\":")); Serial.print(slope, 3);
  Serial.print(F(",\"eta\":")); Serial.print(eta);
  Serial.print(F(",\"state\":\"")); Serial.print(STATE_NAME[state]);
  Serial.print(F("\",\"alarms\":")); Serial.print(alarmCount);
  Serial.println(F("}"));

  // ---- LCD
  lcd.setCursor(0, 0);
  lcd.print("T"); lcd.print(t, 0); lcd.print(" V"); lcd.print(v, 1); lcd.print(" I"); lcd.print(i, 1); lcd.print("   ");
  lcd.setCursor(0, 1);
  lcd.print(STATE_NAME[state]);
  if (eta >= 0) { lcd.print(" ETA "); lcd.print(eta); lcd.print("s"); }
  lcd.print("                ");   // 補滿 16 格，清除上一筆殘字
}

/*
 * 光强侦测与LED亮度调节系统 - 修正版，含中英文說明
 */
// LED連接腳位陣列，控制8顆LED
const int ledPins[] = {2, 3, 4, 5, 6, 7, 8, 10};
// PWM LED腳位，單獨控制亮度的藍色LED
const int pwmLED = 9;
// 光敏電阻連接到A0，偵測環境光強
const int ldrPin = A0;
// 可調電位計連接到A1，作為PWM輸入控制
const int potPin = A1;
// 變數區
int ldrValue = 0;            // 儲存光敏電阻讀取值
int potValue = 0;            // 儲存電位計讀取值
int pwmValue = 0;            // 計算後的PWM輸出（0~255）
bool isDark = false;         // 記錄目前是否處於暗環境
unsigned long previousMillis = 0; // 用於millis()非阻塞計時
int ledPattern = 0;          // LED流水燈模式下目前亮的編號

const int LIGHT_THRESHOLD = 500; // 光敏電阻明暗閾值

void setup() {
  Serial.begin(9600);             // 初始化序列監控，波特率9600
  delay(1000);                    // 稍作延遲保證串口穩定

  for (int i = 0; i < 8; i++) {   // 將8個LED腳位都設為輸出
    pinMode(ledPins[i], OUTPUT);
  }
  pinMode(pwmLED, OUTPUT);        // 設定PWM LED腳位為輸出

  Serial.flush();                 // 清空序列緩衝區

  // 輸出英文字串，確保監控資訊無亂碼
  Serial.println("=== Light Sensing and LED Control System ===");
  Serial.println("LDR\tStatus\tPot\tPWM");
  Serial.println("----------------------------------------");
}
void loop() {
  ldrValue = analogRead(ldrPin);       // 讀取光敏電阻（類比值0~1023）
  potValue = analogRead(potPin);       // 讀取可調電位計（類比值0~1023）
  pwmValue = map(potValue, 0, 1023, 0, 255); // 映射至PWM範圍
  analogWrite(pwmLED, pwmValue);       // 藍色LED進行PWM亮度控制

  // 判斷目前是否小於閾值（暗環境）
  bool currentDark = (ldrValue < LIGHT_THRESHOLD);

  // 當環境狀態有切換時（亮→暗或暗→亮）輸出提示
  if (currentDark != isDark) {
    isDark = currentDark;
    if (isDark) {
      Serial.println("Switch to Pattern B (Dark)");   // 進入暗模式
    } else {
      Serial.println("Switch to Pattern A (Light)"); // 進入亮模式
    }
  }
  // 依不同光線狀態執行不同LED模式
  if (isDark) {
    patternB();     // 呼吸燈模式
  } else {
    patternA();     // 流水燈模式
  }

  // 每0.5秒輸出一次序列監控資訊
  static unsigned long lastPrint = 0;
  if (millis() - lastPrint > 500) {
    Serial.print(ldrValue);                       // 光敏電阻值
    Serial.print("\t");
    Serial.print(isDark ? "Dark" : "Light");      // 狀態（暗／亮）
    Serial.print("\t");
    Serial.print(potValue);                       // 電位計值
    Serial.print("\t");
    Serial.println(pwmValue);                     // PWM值
    lastPrint = millis();
  }
}
// 明亮模式A：依序點亮LED（流水燈）
void patternA() {
  unsigned long currentMillis = millis();                   // 取得現在時間
  if (currentMillis - previousMillis >= 150) {              // 每150毫秒切換一次
    previousMillis = currentMillis;
    for (int i = 0; i < 8; i++) {
      digitalWrite(ledPins[i], LOW);                        // 先將所有LED熄滅
    }
    digitalWrite(ledPins[ledPattern], HIGH);                // 目前指定編號LED點亮
    ledPattern = (ledPattern + 1) % 8;                      // 下一顆（循環）
  }
}
// 昏暗模式B：8顆LED同時呼吸（PWM亮度漸變）
void patternB() {
  unsigned long currentMillis = millis();                   // 取得現在時間
  if (currentMillis - previousMillis >= 20) {               // 每20毫秒更新一次
    previousMillis = currentMillis;

    int brightness = (currentMillis / 10) % 512;            // 亮度值計算（週期512）
    if (brightness > 255) {
      brightness = 511 - brightness;                        // 形成先增後減的波型
    }
    for (int i = 0; i < 8; i++) {
      analogWrite(ledPins[i], brightness);                  // 8顆LED同時以PWM呼吸
    }
  }
}

// 引入必要的程式庫
#include <Servo.h>                 // 伺服馬達控制庫
#include <Wire.h>                  // I2C通訊庫
#include <LiquidCrystal_I2C.h>     // I2C LCD控制庫

// PIN 腳位定義 (依據 KTduino V2.1 開發板)
#define DIP_SWITCH_1 8    // 指撥開關1 (二進制最低有效位 LSB)
#define DIP_SWITCH_2 9    // 指撥開關2
#define DIP_SWITCH_3 10   // 指撥開關3 (二進制最高有效位 MSB)
#define IR_SENSOR A3      // 紅外線感測器 (類比輸入)
#define TRIG_PIN 12       // 超音波模組觸發腳位 (Trig)
#define ECHO_PIN 11       // 超音波模組回聲腳位 (Echo)
#define DHT_PIN 7         // DHT11溫濕度感測器資料腳位

#define JOYSTICK_X A0     // 搖桿 X 軸 (類比輸入)
#define JOYSTICK_Y A1     // 搖桿 Y 軸 (類比輸入)

#define SERVO_X_PIN 3     // 連接水平方向伺服馬達的數位腳位
#define SERVO_Y_PIN 5     // 連接垂直方向伺服馬達的數位腳位

// 建立伺服馬達控制物件
Servo servoX;    // 控制X軸（水平）伺服馬達
Servo servoY;    // 控制Y軸（垂直）伺服馬達

// 建立LCD顯示器物件 (I2C位址0x27, 16字元寬, 2行顯示)
LiquidCrystal_I2C lcd(0x27, 16, 2);

int mode = 1;  // 儲存當前運作模式的變數，初始值為模式1

// DHT11溫濕度感測器讀取函數（不依賴外部函式庫，直接實作通訊協定）
bool readDHT11(int pin, int* temperature, int* humidity) {
  byte data[5] = {0};  // 儲存從DHT11讀取的5個位元組資料（濕度整數、小數、溫度整數、小數、檢查碼）
  
  // 發送開始訊號：將腳位拉低至少18ms後拉高
  pinMode(pin, OUTPUT);        // 設置為輸出模式
  digitalWrite(pin, LOW);      // 拉低腳位
  delay(18);                   // 保持低電位18ms
  digitalWrite(pin, HIGH);     // 拉高腳位
  delayMicroseconds(40);       // 保持高電位40µs
  pinMode(pin, INPUT);         // 切換為輸入模式準備接收資料
  
  // 等待DHT11回應：確認DHT11拉低腳位作為回應訊號
  unsigned long timeout = micros() + 1000;  // 設定1ms超時時間
  while(digitalRead(pin) == HIGH) {         // 等待DHT11拉低
    if(micros() > timeout) return false;    // 超時則回傳失敗
  }
  timeout = micros() + 1000;                // 重新設定超時時間
  while(digitalRead(pin) == LOW) {          // 等待DHT11拉高（回應訊號結束）
    if(micros() > timeout) return false;    // 超時則回傳失敗
  }
  timeout = micros() + 1000;                // 重新設定超時時間
  while(digitalRead(pin) == HIGH) {         // 等待DHT11再次拉低（開始傳輸資料）
    if(micros() > timeout) return false;    // 超時則回傳失敗
  }
  
  // 讀取40位元資料（5位元組 × 8位元 = 40位元）
  for(int i=0; i<40; i++) {
    timeout = micros() + 1000;              // 設定1ms超時時間
    while(digitalRead(pin) == LOW) {        // 等待每個位元開始的低電位脈衝
      if(micros() > timeout) return false;  // 超時則回傳失敗
    }
    
    unsigned long t = micros();             // 記錄脈衝開始時間
    timeout = micros() + 1000;              // 重新設定超時時間
    while(digitalRead(pin) == HIGH) {       // 測量高電位脈衝持續時間
      if(micros() > timeout) return false;  // 超時則回傳失敗
    }
    
    // 根據高電位脈衝長度判斷是位元0還是位元1
    // 26-28µs表示位元0，70µs表示位元1
    if((micros() - t) > 40) {               // 脈衝時間大於40µs表示位元1
      data[i/8] |= (1 << (7-(i%8)));        // 將對應位元設為1
    }
  }
  
  // 檢查校驗和：第5個位元組應等於前4個位元組之和的低8位元
  if(data[4] != (data[0] + data[1] + data[2] + data[3])) {
    return false;  // 校驗和錯誤，回傳失敗
  }
  
  // 提取溫濕度資料：data[0]=濕度整數，data[2]=溫度整數
  *humidity = data[0];     // 將濕度值存入指標變數
  *temperature = data[2];  // 將溫度值存入指標變數
  return true;             // 讀取成功，回傳true
}

// 讀取指撥開關狀態並計算對應模式的函數
int readDIPSwitchMode() {
  // 讀取三個指撥開關狀態 (注意：開關ON時為低電位0，OFF時為高電位1)
  int sw1 = digitalRead(DIP_SWITCH_1);  // 讀取開關1狀態
  int sw2 = digitalRead(DIP_SWITCH_2);  // 讀取開關2狀態
  int sw3 = digitalRead(DIP_SWITCH_3);  // 讀取開關3狀態
  
  // 將開關狀態轉換為二進制數值：
  // 開關ON(低電位0)代表二進制1，OFF(高電位1)代表二進制0
  // 將三個開關狀態組合成3位元二進制數 (sw3為最高位，sw1為最低位)
  int binaryValue = ((sw3 == LOW ? 0 : 1) << 2) |  // 開關3狀態移到第3位元
                    ((sw2 == LOW ? 0 : 1) << 1) |  // 開關2狀態移到第2位元
                    (sw1 == LOW ? 0 : 1);          // 開關1狀態放在第1位元
  
  // 根據二進制數值決定運作模式：
  // 000 (全部ON) = 模式1
  // 001 (僅SW1 OFF) = 模式2
  // 010 (僅SW2 OFF) = 模式3
  // 其他組合 = 模式1 (預設模式)
  
  int newMode = 1; // 預設模式為1
  
  switch(binaryValue) {           // 根據二進制數值選擇模式
    case 0b000:                   // 全部ON：二進制000
      newMode = 1;                // 設定為模式1
      break;
    case 0b001:                   // SW1 OFF：二進制001
      newMode = 2;                // 設定為模式2
      break;
    case 0b010:                   // SW2 OFF：二進制010
      newMode = 3;                // 設定為模式3
      break;
    case 0b100:                   // SW3 OFF：二進制100
      newMode = 1;                // 保留給其他用途，目前設為模式1
      break;
    default:                      // 其他未定義的開關組合
      newMode = 1;                // 預設為模式1
      break;
  }
  
  // 串口輸出調試信息，方便監控開關狀態與模式對應
  Serial.print("DIP Switches: SW1=");           // 顯示開關1狀態
  Serial.print(sw1 == LOW ? "ON " : "OFF");     // 轉換為ON/OFF文字
  Serial.print(" SW2=");                        // 顯示開關2狀態
  Serial.print(sw2 == LOW ? "ON " : "OFF");     // 轉換為ON/OFF文字
  Serial.print(" SW3=");                        // 顯示開關3狀態
  Serial.print(sw3 == LOW ? "ON " : "OFF");     // 轉換為ON/OFF文字
  Serial.print(" Binary=");                     // 顯示二進制數值
  Serial.print(binaryValue, BIN);               // 以二進制格式顯示
  Serial.print(" Mode=");                       // 顯示對應模式
  Serial.println(newMode);                      // 顯示模式編號並換行
  
  return newMode;  // 回傳計算出的模式編號
}

// Arduino初始化函數，僅在程式開始時執行一次
void setup() {
  // LCD 顯示器初始化
  lcd.init();                    // 初始化LCD
  lcd.backlight();               // 開啟背光
  lcd.clear();                   // 清除螢幕
  lcd.setCursor(0, 0);           // 將游標移到第1行第1列
  lcd.print("KTduino V2.1");     // 顯示開發板型號
  lcd.setCursor(0, 1);           // 將游標移到第2行第1列
  lcd.print("3-DIP Switch");     // 顯示功能名稱
  
  // 伺服馬達初始化
  servoX.attach(SERVO_X_PIN);    // 將X軸伺服馬達連接到指定腳位
  servoY.attach(SERVO_Y_PIN);    // 將Y軸伺服馬達連接到指定腳位
  
  // 初始化伺服馬達到中心位置 (90度)
  servoX.write(90);              // 設定X軸伺服馬達為90度
  servoY.write(90);              // 設定Y軸伺服馬達為90度
  
  // 指撥開關腳位設定 - 設置為輸入模式並啟用內部上拉電阻
  pinMode(DIP_SWITCH_1, INPUT_PULLUP);  // 開關1使用內部上拉
  pinMode(DIP_SWITCH_2, INPUT_PULLUP);  // 開關2使用內部上拉
  pinMode(DIP_SWITCH_3, INPUT_PULLUP);  // 開關3使用內部上拉
  
  // 超音波模組腳位初始化
  pinMode(TRIG_PIN, OUTPUT);     // 觸發腳位設為輸出模式
  digitalWrite(TRIG_PIN, LOW);   // 初始狀態為低電位
  pinMode(ECHO_PIN, INPUT);      // 回聲腳位設為輸入模式
  
  // DHT11溫濕度感測器腳位初始化
  pinMode(DHT_PIN, INPUT_PULLUP);  // 設為輸入模式並啟用內部上拉電阻
  
  // 搖桿按鈕腳位初始化 (注意：程式碼中未定義JOYSTICK_BUTTON，可能需要修正)
  // pinMode(JOYSTICK_BUTTON, INPUT_PULLUP);  // 此行應取消註解並確認腳位定義
  
  // 串列通訊初始化，用於調試資訊輸出
  Serial.begin(9600);            // 設定串口波特率為9600
  delay(2000);                   // 等待2秒讓所有裝置完成初始化
  
  lcd.clear();                   // 清除LCD螢幕
  Serial.println("KTduino V2.1 - 3 DIP Switch Control");  // 顯示程式標題
  Serial.println("開關組合：");                           // 顯示開關組合說明
  Serial.println("SW1 SW2 SW3 = 模式");                   // 顯示標題
  Serial.println("ON  ON  ON  = 模式1");                  // 組合1對應模式1
  Serial.println("OFF ON  ON  = 模式2");                  // 組合2對應模式2
  Serial.println("ON  OFF ON  = 模式3");                  // 組合3對應模式3
  Serial.println("==============================");       // 分隔線
}

// Arduino主循環函數，會不斷重複執行
void loop() {
  // 讀取指撥開關狀態並確定當前模式
  int newMode = readDIPSwitchMode();  // 呼叫函數取得最新模式
  
  // 檢查模式是否改變，若改變則更新顯示
  static int lastMode = 0;            // 儲存上次模式的靜態變數
  if (lastMode != newMode) {          // 如果模式發生變化
    mode = newMode;                   // 更新當前模式
    lcd.clear();                      // 清除LCD螢幕
    lcd.setCursor(0, 0);              // 將游標移到第1行第1列
    lcd.print("Mode ");               // 顯示"Mode"文字
    lcd.print(mode);                  // 顯示模式編號
    lcd.print(": ");                  // 顯示分隔冒號
    
    // 根據模式編號顯示對應的模式名稱
    switch(mode) {
      case 1:                         // 模式1
        lcd.print("Servo Control");   // 顯示"伺服控制"
        break;
      case 2:                         // 模式2
        lcd.print("IR Path Sensor");  // 顯示"紅外線路徑感測"
        break;
      case 3:                         // 模式3
        lcd.print("Distance & DHT");  // 顯示"距離與溫濕度"
        break;
    }
    
    delay(1000);                      // 顯示1秒讓使用者看清模式提示
    lcd.clear();                      // 清除螢幕準備顯示模式內容
    lastMode = mode;                  // 更新上次模式紀錄
  }
  
  // 根據當前模式執行對應的功能函數
  switch (mode) {                     // 根據模式編號選擇執行分支
    case 1:                           // 模式1
      mode1();                        // 執行搖桿控制伺服馬達功能
      break;
    case 2:                           // 模式2
      mode2();                        // 執行紅外線感測器功能
      break;
    case 3:                           // 模式3
      mode3();                        // 執行超音波與溫濕度功能
      break;
  }
  
  delay(100);  // 主循環延遲100ms，避免過快執行消耗資源
}
void mode1() {
  static unsigned long lastUpdate = 0;  // 記錄上次更新時間的靜態變數
  if (millis() - lastUpdate > 100) {// 每100毫秒更新一次，避免過快更新導致顯示閃爍
    // 讀取搖桿的X軸和Y軸類比值 (範圍0-1023)
    int xValue = analogRead(JOYSTICK_X);  // 讀取X軸數值
    int yValue = analogRead(JOYSTICK_Y);  // 讀取Y軸數值
    int xAngle = map(xValue, 0, 1023, 0, 180);    // X軸對應水平伺服 // 將類比值映射到伺服馬達角度範圍 (0-180度)
    int yAngle = map(yValue, 0, 1023, 180, 0);    // Y軸反向映射，符合直覺操作 // map(數值, 輸入最小值, 輸入最大值, 輸出最小值, 輸出最大值)
    // 控制伺服馬達轉動到對應角度
    servoX.write(xAngle);  // 設定X軸伺服角度
    servoY.write(yAngle);  // 設定Y軸伺服角度
    lcd.setCursor(0, 0);              // 游標移到第1行第1列
    lcd.print("Servo Control");       // 顯示模式名稱
    lcd.setCursor(0, 1);              // 游標移到第2行第1列
    lcd.print("X:");                  // 顯示X軸標記
    // 角度顯示對齊處理，保持固定寬度顯示
    if (xAngle < 10) {                // 如果角度小於10
      lcd.print("00");                // 補兩個零
    } else if (xAngle < 100) {        // 如果角度小於100
      lcd.print("0");    }             // 補一個零
    lcd.print(xAngle);                // 顯示X軸角度值
    lcd.print(" Y:");                 // 顯示Y軸標記
    // Y軸角度顯示對齊處理
    if (yAngle < 10) {                // 如果角度小於10
    lcd.print("00");                // 補兩個零
    } else if (yAngle < 100) {        // 如果角度小於100
      lcd.print("0");    }             // 補一個零
    lcd.print(yAngle);                // 顯示Y軸角度值
    Serial.print("Servo Angles - X: ");  // 顯示X軸角度標題
    Serial.print(xAngle);                 // 顯示X軸角度值
    Serial.print(", Y: ");                // 顯示分隔符和Y軸標題
    Serial.println(yAngle);               // 顯示Y軸角度值並換行
    lastUpdate = millis();  // 更新最後執行時間
  }
}
// 模式2：紅外線感測器路徑檢測
void mode2() {
  static unsigned long lastUpdate = 0;  // 記錄上次更新時間的靜態變數
  // 每200毫秒更新一次，避免過快更新
  if (millis() - lastUpdate > 200) {
    // 讀取紅外線感測器的類比值 (範圍0-1023)
    int irValue = analogRead(IR_SENSOR);
    String position;  // 儲存位置狀態的文字字串
    // 根據紅外線數值判斷路徑位置狀態
    // 閾值需根據實際黑膠帶反射情況調整
    if (irValue < 200) {                    // 數值很低，表示反射強（偏離路徑右側）
      position = "Right         ";          // 偏右狀態
    } else if (irValue < 400) {             // 數值較低
      position = "Slightly Right";          // 微偏右狀態
    } else if (irValue < 600) {             // 中間範圍
      position = "Normal        ";          // 位置正常（在路徑上）
    } else if (irValue < 800) {             // 數值較高
      position = "Slightly Left ";          // 微偏左狀態
    } else if (irValue < 1000) {            // 數值很高，表示反射弱（偏離路徑左側）
      position = "Left          ";          // 偏左狀態
    } else {                                // 數值極高或極低
      position = "Abnormal      ";}          // 不正常狀態（可能感測器故障或極端環境）
    lcd.setCursor(0, 0);                    // 游標移到第1行第1列
    lcd.print("IR Path Sensor");            // 顯示模式名稱
    lcd.setCursor(0, 1);                    // 游標移到第2行第1列
    lcd.print("Pos:");                      // 顯示位置標記
    // 顯示位置狀態字串（完整顯示16字元寬度）
    lcd.print(position);                    // 顯示位置狀態
    // 串口輸出用於調試，顯示詳細數值與狀態
    Serial.print("IR Value: ");             // 顯示紅外線數值標題
    Serial.print(irValue);                  // 顯示紅外線數值
    Serial.print(" - Position: ");          // 顯示位置狀態標題
    Serial.println(position);               // 顯示位置狀態並換行
    lastUpdate = millis();  // 更新最後執行時間
  }
}

// 模式3：超音波測距 + DHT11溫濕度感測
void mode3() {
  // 靜態變數，用於儲存感測器讀取值，避免頻繁讀取
  static unsigned long lastSensorRead = 0;  // 上次讀取感測器的時間
  static int lastDistance = 0;              // 上次測量的距離值
  static int lastTemp = 0;                  // 上次測量的溫度值
  static int lastHum = 0;                   // 上次測量的濕度值
  // 每1秒更新一次感測器數據，避免DHT11讀取過於頻繁
  if (millis() - lastSensorRead > 1000) {
    // 超音波測距：發送觸發脈衝並測量回聲時間
    digitalWrite(TRIG_PIN, LOW);            // 確保觸發腳位為低電位
    delayMicroseconds(2);                   // 等待2µs
    digitalWrite(TRIG_PIN, HIGH);           // 發送10µs的高脈衝觸發信號
    delayMicroseconds(10);                  // 保持10µs
    digitalWrite(TRIG_PIN, LOW);            // 結束觸發脈衝
    // 測量回聲腳位高電位持續時間（即超音波往返時間）
    // 參數30000表示30ms超時，超過則回傳0
    long duration = pulseIn(ECHO_PIN, HIGH, 30000);
    // 計算距離（聲速約340m/s，即0.034cm/µs，除以2得單程距離）
    if (duration > 0) {                     // 如果測量成功
      lastDistance = duration * 0.034 / 2;  // 計算距離（公分）
      if (lastDistance > 400 || lastDistance < 2) {  // 檢查是否在有效範圍(2-400cm)
        lastDistance = 0;                   // 無效距離設為0
      }
    } else {                                // 測量失敗（超時）
      lastDistance = 0;                     // 距離設為0表示錯誤
    }
    // 讀取DHT11溫濕度感測器數據
    int temp, hum;                          // 暫存溫濕度變數
    if (readDHT11(DHT_PIN, &temp, &hum)) {  // 呼叫讀取函數
      lastTemp = temp;                      // 更新溫度值
      lastHum = hum;                        // 更新濕度值
    } // 如果讀取失敗，保留上次的有效值
    lastSensorRead = millis();              // 更新最後讀取時間
  }
  // 實時更新顯示（每循環都執行，但感測器數據每秒才更新一次）
  lcd.setCursor(0, 0);                      // 游標移到第1行第1列
  lcd.print("Distance & DHT");              // 顯示模式名稱
  lcd.setCursor(0, 1);                      // 游標移到第2行第1列
  
  // 顯示距離數據，格式化為固定寬度
  if (lastDistance == 0) {                  // 如果距離為0（無效）
    lcd.print("D:--- ");                    // 顯示"---"表示無效
  } else {                                  // 距離有效
    lcd.print("D:");                        // 顯示距離標記
    if (lastDistance < 10) lcd.print("00"); // 個位數補兩個零
    else if (lastDistance < 100) lcd.print("0"); // 兩位數補一個零
    lcd.print(lastDistance);                // 顯示距離數值
    lcd.print("cm");                        // 顯示單位
  }
  
  // 顯示溫濕度數據（從第8列開始，避免與距離顯示重疊）
  lcd.setCursor(8, 1);                      // 游標移到第2行第9列
  lcd.print("T:");                          // 顯示溫度標記
  if (lastTemp < 10) lcd.print("0");        // 個位數溫度補零
  lcd.print(lastTemp);                      // 顯示溫度數值
  lcd.print(" H:");                         // 顯示濕度標記
  if (lastHum < 10) lcd.print("0");         // 個位數濕度補零
  lcd.print(lastHum);                       // 顯示濕度數值
  
  // 串口輸出所有感測器數據，方便遠端監控
  Serial.print("Distance: ");               // 顯示距離標題
  Serial.print(lastDistance);               // 顯示距離數值
  Serial.print("cm, Temperature: ");        // 顯示溫度標題
  Serial.print(lastTemp);                   // 顯示溫度數值
  Serial.print("C, Humidity: ");            // 顯示濕度標題
  Serial.print(lastHum);                    // 顯示濕度數值
  Serial.println("%");                      // 顯示百分比符號並換行
}

// 顯示DIP開關狀態的輔助函數（可選功能，未在主程式中呼叫）
void displayDIPStatus() {
  // 讀取三個指撥開關的當前狀態
  int sw1 = digitalRead(DIP_SWITCH_1);  // 開關1狀態
  int sw2 = digitalRead(DIP_SWITCH_2);  // 開關2狀態
  int sw3 = digitalRead(DIP_SWITCH_3);  // 開關3狀態
  
  lcd.setCursor(12, 0);                 // 游標移到第1行第13列（右上角）
  lcd.print("S:");                      // 顯示開關標記
  lcd.print(sw1 == LOW ? "1" : "0");    // 顯示開關1狀態（ON顯示1，OFF顯示0）
  lcd.print(sw2 == LOW ? "1" : "0");    // 顯示開關2狀態
  lcd.print(sw3 == LOW ? "1" : "0");    // 顯示開關3狀態
}
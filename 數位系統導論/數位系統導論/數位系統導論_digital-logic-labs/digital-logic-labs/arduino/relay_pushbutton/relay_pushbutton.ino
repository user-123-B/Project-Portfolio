/*
Hands-on-Lab4: Sketch for Hands-on Lab 4
PB: 按壓開關的讀取接腳為Pin 4
RY: 繼電器的控制接腳為Pin 12
*/

const int PB = 4;     // 按壓開關的讀取接腳為Pin 4
const int RY = 12;    // 繼電器的控制接腳為Pin 12
int val_PB = 0;       // 宣告存放按壓開關讀取值的變數

// 初始設定
void setup() {
    pinMode(PB, INPUT);      // 設定PB(按壓開關的讀取接腳)為輸入埠
    pinMode(RY, OUTPUT);     // 設定RY(繼電器的控制接腳)為輸出埠
    digitalWrite(RY, HIGH);  // 關閉繼電器
}

// 主程式
void loop() {
    val_PB = digitalRead(PB);    // 讀取PB的狀態
    
    if (val_PB == LOW) {
        digitalWrite(RY, LOW);   // 若按下開關，則啟動繼電器，燈泡亮
    } else {
        digitalWrite(RY, HIGH);  // 否則，關閉繼電器，燈泡滅
    }
}

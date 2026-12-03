package com.example.travelrhythm
// 宣告套件名稱

import android.app.Service
// 匯入 Service 類別（用於背景執行）

import android.content.Intent
// 用於接收 Activity 傳來的資料

import android.media.MediaPlayer
// 音樂播放核心類別

import android.os.IBinder
// Service 綁定用（此案例未使用）

class MusicService : Service() {

    // 宣告 MediaPlayer，用於播放音樂
    private var mediaPlayer: MediaPlayer? = null

    // 本 Service 不提供綁定功能（回傳 null）
    override fun onBind(intent: Intent?): IBinder? = null

    // Service 啟動時會呼叫此方法
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {

        // 取得從 MainActivity 傳過來的指令 (PLAY 或 STOP)
        val action = intent?.getStringExtra("ACTION")

        when (action) {

            // ===== 播放音樂 =====
            "PLAY" -> {

                // 如果還沒有建立 MediaPlayer
                if (mediaPlayer == null) {

                    // 建立 MediaPlayer 並載入 res/raw/bgm.mp3
                    mediaPlayer = MediaPlayer.create(this, R.raw.bgm)

                    // 設定為循環播放
                    mediaPlayer?.isLooping = true
                }

                // 如果目前沒有播放，則開始播放
                if (mediaPlayer?.isPlaying == false) {
                    mediaPlayer?.start()
                }
            }

            // ===== 停止音樂 =====
            "STOP" -> {

                // 停止播放
                mediaPlayer?.stop()

                // 釋放資源（非常重要，避免記憶體洩漏）
                mediaPlayer?.release()

                // 清空物件
                mediaPlayer = null
            }
        }

        // START_STICKY：
        // 當系統回收 Service 後，會嘗試重新啟動（適合音樂播放）
        return START_STICKY
    }

    // Service 被銷毀時呼叫
    override fun onDestroy() {

        // 再次確保釋放 MediaPlayer 資源
        mediaPlayer?.release()

        super.onDestroy()
    }
}
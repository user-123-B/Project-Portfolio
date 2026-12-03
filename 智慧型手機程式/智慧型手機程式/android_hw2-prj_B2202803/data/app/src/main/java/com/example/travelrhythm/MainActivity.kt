package com.example.travelrhythm

// ======================= Android 基礎套件 =======================
import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.location.Geocoder
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.widget.*
import android.net.Uri

// ======================= AndroidX UI =======================
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat

// ======================= Google Maps =======================
import com.google.android.gms.maps.*
import com.google.android.gms.maps.model.*

// ======================= 網路請求 =======================
import okhttp3.*
import org.json.JSONObject
import java.io.IOException
import java.util.*

// ======================= Polyline 解碼 =======================
import com.google.maps.android.PolyUtil

// ======================= 主畫面 =======================
class MainActivity : AppCompatActivity(), OnMapReadyCallback {

    // Google Map 物件
    private lateinit var mMap: GoogleMap

    // 定位權限請求代碼
    private val requestLocationPermission = 1

    // OkHttp 網路請求 client（用來呼叫 API）
    private val client = OkHttpClient()

    // 影片播放器
    private lateinit var videoView: VideoView

    // ======================= Activity 建立 =======================
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // 啟用沉浸式 UI
        enableEdgeToEdge()

        // 載入畫面
        setContentView(R.layout.activity_main)

        // ======================= 影片初始化 =======================
        videoView = findViewById(R.id.videoView)

        // 取得 app 內建影片資源
        val videoUri = Uri.parse("android.resource://$packageName/${R.raw.demo}")

        videoView.setVideoURI(videoUri)
        videoView.requestFocus()

        // ======================= UI 安全邊界 =======================
        val mainView = findViewById<android.view.View>(R.id.main)

        ViewCompat.setOnApplyWindowInsetsListener(mainView) { v, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }

        // ======================= Google Map 初始化 =======================
        val mapFragment = supportFragmentManager
            .findFragmentById(R.id.map) as SupportMapFragment

        mapFragment.getMapAsync(this)

        // ======================= UI 元件 =======================
        val edStart = findViewById<EditText>(R.id.edStart)
        val edEnd = findViewById<EditText>(R.id.edEnd)

        // ======================= 搜尋路線按鈕 =======================
        findViewById<Button>(R.id.btnSearch).setOnClickListener {

            val start = edStart.text.toString()
            val end = edEnd.text.toString()

            if (start.isNotEmpty() && end.isNotEmpty()) {
                searchAndDraw(start, end)
            } else {
                Toast.makeText(this, "請輸入地點", Toast.LENGTH_SHORT).show()
            }
        }

        // ======================= 音樂控制 =======================
        findViewById<Button>(R.id.btnPlay).setOnClickListener {
            startMusicService("PLAY")
        }

        findViewById<Button>(R.id.btnStop).setOnClickListener {
            startMusicService("STOP")
        }

        // ======================= 影片播放 =======================
        findViewById<Button>(R.id.btnVideoPlay).setOnClickListener {
            if (!videoView.isPlaying) videoView.start()
        }

        findViewById<Button>(R.id.btnVideoPause).setOnClickListener {
            if (videoView.isPlaying) videoView.pause()
        }
    }

    // ======================= 啟動音樂 Service =======================
    private fun startMusicService(action: String) {

        val intent = Intent(this, MusicService::class.java)

        // 傳送控制指令（PLAY / STOP）
        intent.putExtra("ACTION", action)

        startService(intent)
    }

    // ======================= Google Map 準備完成 =======================
    override fun onMapReady(googleMap: GoogleMap) {

        mMap = googleMap

        updateLocationUI()

        // 預設台北 101
        mMap.moveCamera(
            CameraUpdateFactory.newLatLngZoom(
                LatLng(25.0336, 121.5646),
                13f
            )
        )
    }

    // ======================= 路線查詢（已改：OSRM 免費 API） =======================
    private fun searchAndDraw(startName: String, endName: String) {

        val geocoder = Geocoder(this, Locale.getDefault())

        try {
            // ===== 起點轉經緯度 =====
            val startList = geocoder.getFromLocationName(startName, 1)

            // ===== 終點轉經緯度 =====
            val endList = geocoder.getFromLocationName(endName, 1)

            if (startList.isNullOrEmpty() || endList.isNullOrEmpty()) {
                Toast.makeText(this, "找不到地點", Toast.LENGTH_SHORT).show()
                return
            }

            val startPoint = LatLng(startList[0].latitude, startList[0].longitude)
            val endPoint = LatLng(endList[0].latitude, endList[0].longitude)

            // =========================================================
            // 🌍 免費 API：OSRM 路線服務（不用 API Key）
            // =========================================================
            val url =
                "https://router.project-osrm.org/route/v1/driving/" +
                        "${startPoint.longitude},${startPoint.latitude};" +
                        "${endPoint.longitude},${endPoint.latitude}" +
                        "?overview=full&geometries=polyline"

            val request = Request.Builder().url(url).build()

            client.newCall(request).enqueue(object : Callback {

                override fun onFailure(call: Call, e: IOException) {
                    runOnUiThread {
                        Toast.makeText(this@MainActivity, "網路錯誤", Toast.LENGTH_SHORT).show()
                    }
                }

                override fun onResponse(call: Call, response: Response) {

                    val body = response.body?.string()

                    if (!response.isSuccessful || body == null) {
                        runOnUiThread {
                            Toast.makeText(this@MainActivity, "API失敗", Toast.LENGTH_SHORT).show()
                        }
                        return
                    }

                    try {
                        val json = JSONObject(body)

                        // ===== 取得第一條路線 =====
                        val route = json.getJSONArray("routes").getJSONObject(0)

                        // ===== 路線編碼 =====
                        val geometry = route.getString("geometry")

                        // ===== 解碼成座標 =====
                        val decodedPath = PolyUtil.decode(geometry)

                        // ===== 距離（公尺） =====
                        val distanceMeters = route.getDouble("distance")

                        // ===== 時間（秒） =====
                        val durationSeconds = route.getDouble("duration")

                        val distanceText = String.format("%.2f km", distanceMeters / 1000)
                        val durationText = String.format("%.0f 分鐘", durationSeconds / 60)

                        runOnUiThread {

                            mMap.clear()

                            // ===== 標記起點 =====
                            mMap.addMarker(MarkerOptions().position(startPoint).title("起點"))

                            // ===== 標記終點 =====
                            mMap.addMarker(MarkerOptions().position(endPoint).title("終點"))

                            // ===== 畫路線 =====
                            mMap.addPolyline(
                                PolylineOptions()
                                    .addAll(decodedPath)
                                    .color(Color.BLUE)
                                    .width(14f)
                                    .geodesic(true)
                            )

                            // ===== 移動畫面 =====
                            mMap.moveCamera(
                                CameraUpdateFactory.newLatLngZoom(startPoint, 12f)
                            )

                            // ===== 顯示距離時間 =====
                            Toast.makeText(
                                this@MainActivity,
                                "距離：$distanceText\n時間：約 $durationText",
                                Toast.LENGTH_LONG
                            ).show()

                            // ===== 車子動畫（保留你的功能） =====
                            animateCar(decodedPath)
                        }

                    } catch (e: Exception) {
                        Log.e("API", "解析錯誤: ${e.message}")
                    }
                }
            })

        } catch (e: Exception) {
            Toast.makeText(this, "搜尋錯誤", Toast.LENGTH_SHORT).show()
        }
    }

    // ======================= 車子移動動畫 =======================
    private fun animateCar(path: List<LatLng>) {

        val marker = mMap.addMarker(
            MarkerOptions().position(path[0]).title("🚗")
        )

        val handler = Handler(Looper.getMainLooper())
        var index = 0

        handler.post(object : Runnable {
            override fun run() {

                if (index < path.size) {

                    marker?.position = path[index]

                    mMap.animateCamera(
                        CameraUpdateFactory.newLatLng(path[index])
                    )

                    index++

                    handler.postDelayed(this, 200)
                }
            }
        })
    }

    // ======================= 定位權限 =======================
    private fun updateLocationUI() {

        if (ActivityCompat.checkSelfPermission(
                this,
                Manifest.permission.ACCESS_FINE_LOCATION
            ) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(
                this,
                arrayOf(Manifest.permission.ACCESS_FINE_LOCATION),
                requestLocationPermission
            )
            return
        }

        mMap.isMyLocationEnabled = true
    }
}
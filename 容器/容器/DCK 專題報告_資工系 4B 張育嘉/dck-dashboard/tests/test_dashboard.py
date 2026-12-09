"""python tests/test_dashboard.py（DEMO 模式＋連不上資料庫兩種情境，不需要 Docker）"""
import importlib, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dashboard"))
ok = 0
def check(c, m):
    global ok
    assert c, m
    ok += 1
    print("PASS", m)

os.environ["DEMO"] = "1"
import monitor, app as appmod
cl = appmod.app.test_client()
r = cl.get("/healthz"); check(r.status_code == 200 and r.json["ok"], "/healthz 回傳 200")
r = cl.get("/api/status"); s = r.json
check([v["name"] for v in s["services"]] == ["db", "wordpress", "phpmyadmin", "dashboard"], "/api/status 列出四個服務")
check(s["wp"]["posts"] == 6 and "B2202803" in s["student"], "DEMO 資料包含 WordPress 統計與學生資訊")
r = cl.get("/"); html = r.get_data(as_text=True)
check(r.status_code == 200 and "DCK 堆疊監控儀表板" in html and "bobbq/dck-midterm:02803" in html, "首頁可渲染")
# 真實模式但服務都不存在：不能讓頁面掛掉，要顯示紅燈
os.environ.update(DEMO="0", DB_HOST="127.0.0.1", DB_PORT="1", WP_URL="http://127.0.0.1:1", PMA_URL="http://127.0.0.1:1")
importlib.reload(monitor); importlib.reload(appmod)
s = monitor.collect()
check([v["ok"] for v in s["services"]] == [False, False, False, True], "服務全部連不上時顯示紅燈，不拋例外")
check(appmod.app.test_client().get("/").status_code == 200, "服務異常時首頁仍可開啟")
print(f"{ok}/{ok} 項測試通過")

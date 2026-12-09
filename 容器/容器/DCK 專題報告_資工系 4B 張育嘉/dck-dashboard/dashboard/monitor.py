"""收集 Compose 堆疊的狀態：MySQL（WordPress 資料庫）、WordPress、phpMyAdmin

環境變數：DB_HOST、DB_PORT、DB_USER、DB_PASSWORD、DB_NAME、WP_URL、PMA_URL、DEMO=1（無 Docker 時用範例資料）
"""
import os
import time
import urllib.request
from datetime import datetime, timezone, timedelta

TPE = timezone(timedelta(hours=8))
CFG = {
    "db_host": os.getenv("DB_HOST", "db"), "db_port": int(os.getenv("DB_PORT", "3306")),
    "db_user": os.getenv("DB_USER", "admin"), "db_password": os.getenv("DB_PASSWORD", "password"),
    "db_name": os.getenv("DB_NAME", "wordpress"),
    "wp_url": os.getenv("WP_URL", "http://wordpress"), "pma_url": os.getenv("PMA_URL", "http://phpmyadmin"),
    "demo": os.getenv("DEMO", "0") == "1",
}


def _http(url, timeout=3):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read(4096).decode("utf-8", "replace")
            return {"ok": 200 <= r.status < 400, "code": r.status, "ms": round((time.perf_counter() - t) * 1000), "body": body}
    except Exception as e:  # 連不上、逾時、HTTP 錯誤
        return {"ok": False, "code": getattr(e, "code", None), "ms": round((time.perf_counter() - t) * 1000), "error": str(e)[:120]}


def _db():
    import pymysql
    t = time.perf_counter()
    try:
        conn = pymysql.connect(host=CFG["db_host"], port=CFG["db_port"], user=CFG["db_user"], password=CFG["db_password"],
                               database=CFG["db_name"], connect_timeout=3, charset="utf8mb4")
    except Exception as e:
        return {"ok": False, "ms": round((time.perf_counter() - t) * 1000), "error": str(e)[:120]}, None
    ms = round((time.perf_counter() - t) * 1000)
    with conn, conn.cursor() as c:
        c.execute("SELECT VERSION()")
        ver = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s", (CFG["db_name"],))
        ntab = c.fetchone()[0]
        wp = None
        if ntab:
            try:
                c.execute("SELECT option_name, option_value FROM wp_options WHERE option_name IN ('blogname','blogdescription','siteurl')")
                opt = dict(c.fetchall())
                c.execute("SELECT post_type, post_status, COUNT(*) FROM wp_posts GROUP BY post_type, post_status")
                counts = c.fetchall()
                c.execute("SELECT COUNT(*) FROM wp_users")
                users = c.fetchone()[0]
                c.execute("SELECT COUNT(*) FROM wp_comments WHERE comment_approved = '1'")
                comments = c.fetchone()[0]
                c.execute("""SELECT post_title, post_date FROM wp_posts WHERE post_type='post' AND post_status='publish'
                             ORDER BY post_date DESC LIMIT 5""")
                latest = [{"title": t_, "date": str(d)} for t_, d in c.fetchall()]
                c.execute("""SELECT ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) FROM information_schema.tables
                             WHERE table_schema = %s""", (CFG["db_name"],))
                size = float(c.fetchone()[0] or 0)
                wp = {"blogname": opt.get("blogname", ""), "description": opt.get("blogdescription", ""), "siteurl": opt.get("siteurl", ""),
                      "posts": sum(n for t_, s, n in counts if t_ == "post" and s == "publish"),
                      "pages": sum(n for t_, s, n in counts if t_ == "page" and s == "publish"),
                      "users": users, "comments": comments, "latest": latest, "size_mb": size}
            except Exception:  # WordPress 尚未完成安裝精靈，資料表還沒建立
                wp = None
    return {"ok": True, "ms": ms, "version": ver, "tables": ntab}, wp


def demo():
    return {
        "time": datetime.now(TPE).strftime("%Y-%m-%d %H:%M:%S"), "demo": True,
        "services": [
            {"name": "db", "image": "mysql:8.0", "port": "3306（僅內部網路）", "ok": True, "ms": 4, "detail": "MySQL 8.0.40｜12 張資料表"},
            {"name": "wordpress", "image": "bobbq/dck-midterm:02803", "port": "2803 → 80", "ok": True, "ms": 38, "detail": "HTTP 200"},
            {"name": "phpmyadmin", "image": "phpmyadmin:latest", "port": "28031 → 80", "ok": True, "ms": 21, "detail": "HTTP 200"},
            {"name": "dashboard", "image": "bobbq/dck-dashboard:02803", "port": "28032 → 8000", "ok": True, "ms": 0, "detail": "本服務"},
        ],
        "student": "Name: 張育嘉\nID: B2202803\nCreated: 2026-12-01 19:13:05",
        "wp": {"blogname": "張育嘉的容器技術部落格", "description": "1151 容器技術與 Kubernetes 期中專題", "siteurl": "http://localhost:2803",
               "posts": 6, "pages": 2, "users": 2, "comments": 9, "size_mb": 3.27,
               "latest": [{"title": t, "date": d} for t, d in [
                   ("用 Kubernetes 部署同一套 WordPress", "2026-12-08 21:10:00"), ("docker compose 的 depends_on 與 healthcheck", "2026-12-05 20:42:00"),
                   ("Volume 與 Bind Mount 的差別", "2026-12-03 22:15:00"), ("把映像檔推上 Docker Hub", "2026-12-01 19:30:00"),
                   ("Dockerfile 的 ENV 與 RUN", "2026-11-28 18:05:00")]]},
        "network": "mynet02803（bridge）", "volume": "myvolume02803",
    }


def collect():
    if CFG["demo"]:
        return demo()
    dbs, wp = _db()
    w = _http(CFG["wp_url"] + "/wp-login.php")
    p = _http(CFG["pma_url"] + "/")
    info = _http(CFG["wp_url"] + "/addinfo.txt")
    return {
        "time": datetime.now(TPE).strftime("%Y-%m-%d %H:%M:%S"), "demo": False,
        "services": [
            {"name": "db", "image": "mysql:8.0", "port": "3306（僅內部網路）", "ok": dbs["ok"], "ms": dbs["ms"],
             "detail": f"MySQL {dbs['version']}｜{dbs['tables']} 張資料表" if dbs["ok"] else dbs["error"]},
            {"name": "wordpress", "image": "bobbq/dck-midterm:02803", "port": "2803 → 80", "ok": w["ok"], "ms": w["ms"],
             "detail": f"HTTP {w['code']}" if w.get("code") else w.get("error", "")},
            {"name": "phpmyadmin", "image": "phpmyadmin:latest", "port": "28031 → 80", "ok": p["ok"], "ms": p["ms"],
             "detail": f"HTTP {p['code']}" if p.get("code") else p.get("error", "")},
            {"name": "dashboard", "image": "bobbq/dck-dashboard:02803", "port": "28032 → 8000", "ok": True, "ms": 0, "detail": "本服務"},
        ],
        "student": info.get("body", "").strip() if info["ok"] else "（讀不到 addinfo.txt）",
        "wp": wp, "network": "mynet02803（bridge）", "volume": "myvolume02803",
    }

"""python tests/test_db.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sqlite3
from logistics import db
from logistics.queries import QUERIES, BY_ID, tsql_blocks

ok = 0
def check(c, m):
    global ok
    assert c, m
    ok += 1
    print("PASS", m)

conn = db.connect()
counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in
          ["shipment_status", "staff", "vehicles", "customers", "products", "orders", "order_details", "shipments"]}
check(counts == {"shipment_status": 7, "staff": 12, "vehicles": 8, "customers": 12, "products": 15, "orders": 20,
                 "order_details": 55, "shipments": 21}, "8 張表筆數與原始 T-SQL 腳本一致")
for x in QUERIES:
    df = db.q(conn, x["sql"], x["params"])
    check(len(df) > 0, f"{x['id']} 可執行，回傳 {len(df)} 列")
check(set(tsql_blocks()) == set(BY_ID), "九題都找得到 T-SQL 原文對照")
check(len(db.q(conn, BY_ID["Q2"]["sql"])) == 10, "Q2 只回傳前十名")
check(len(db.q(conn, BY_ID["Q9"]["sql"], BY_ID["Q9"]["params"])) == 20, "Q9 遞迴 CTE 產生 20 天")
q1 = db.q(conn, BY_ID["Q1"]["sql"], BY_ID["Q1"]["params"])
check((q1["最大載重kg"] >= 3000).all() and "V04" not in q1["車輛編號"].values, "Q1 排除保養中與載重不足的車")
try:
    conn.execute("INSERT INTO staff VALUES ('E099','測試','工程師','0900','2026-01-01','在職')"); bad = False
except sqlite3.IntegrityError:
    bad = True
check(bad, "CHECK 約束擋下不合法的職位")
try:
    conn.execute("INSERT INTO orders VALUES ('SO9999999','C9999','2026-10-01','2026-10-02','月結',NULL)"); bad = False
except sqlite3.IntegrityError:
    bad = True
check(bad, "外鍵約束擋下不存在的客戶")
oid, sid = db.create_order(conn, "C0001", "2026-10-21", "2026-10-25", "月結", {"P0001": 3})
check(conn.execute("SELECT 出貨狀態編號 FROM shipments WHERE 出貨編號=?", (sid,)).fetchone()[0] == 1, f"新增訂單 {oid} 並建立待揀貨出貨單")
try:
    db.advance(conn, sid, 3); bad = False
except db.BizError:
    bad = True
check(bad, "狀態機：待揀貨不能直接跳到已出貨")
db.advance(conn, sid, 2)
try:
    db.advance(conn, sid, 3); bad = False
except db.BizError:
    bad = True
check(bad, "未派車不能出貨")
try:
    db.assign(conn, sid, "V04", "E006"); bad = False
except db.BizError:
    bad = True
check(bad, "保養中的車輛不能派")
db.assign(conn, sid, "V07", "E009")
db.advance(conn, sid, 3, "2026-10-21T09:00:00"); db.advance(conn, sid, 4, "2026-10-21T10:00:00"); db.advance(conn, sid, 5, "2026-10-22T15:00:00")
r = conn.execute("SELECT 出貨狀態編號, 實際出貨時間, 實際到貨時間 FROM shipments WHERE 出貨編號=?", (sid,)).fetchone()
check(r == (5, "2026-10-21T09:00:00", "2026-10-22T15:00:00"), "完整流程：揀貨→派車→出貨→運送→送達，自動填入時間")
try:
    db.create_order(conn, "C0001", "2026-10-21", "2026-10-25", "月結", {"P0001": 1, "PXXXX": 1}); bad = False
except db.BizError:
    bad = True
n = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
check(bad and n == 21, "交易：明細失敗時整筆訂單回復")
print(f"{ok}/{ok} 項測試通過")

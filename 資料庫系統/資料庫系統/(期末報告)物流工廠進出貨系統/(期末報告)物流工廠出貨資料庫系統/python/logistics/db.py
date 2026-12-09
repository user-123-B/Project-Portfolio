"""資料庫存取與業務規則（出貨狀態機、派車檢查、新增訂單）"""
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql" / "sqlite"

# 出貨狀態機：1 待揀貨 2 揀貨中 3 已出貨 4 運送中 5 已送達 6 配送異常 7 已取消
NEXT = {1: [2, 7], 2: [3, 6, 7], 3: [4, 6], 4: [5, 6], 6: [4, 7], 5: [], 7: []}


class BizError(Exception):
    """違反業務規則（會顯示在介面上）"""


def connect(path=":memory:", reset=False):
    new = path == ":memory:" or reset or not Path(path).exists()
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    if new:
        conn.executescript((SQL / "01_schema.sql").read_text(encoding="utf-8"))
        conn.executescript((SQL / "02_data.sql").read_text(encoding="utf-8"))
        conn.commit()
    return conn


def q(conn, sql, params=None):
    return pd.read_sql_query(sql, conn, params=params or {})


def status_names(conn):
    return dict(conn.execute("SELECT 狀態編號, 狀態名稱 FROM shipment_status").fetchall())


def shipment_weight(conn, sid):
    r = conn.execute("""SELECT SUM(od.數量 * p.單位重量kg) * s.出貨比例 FROM shipments s
                        JOIN order_details od ON s.訂單編號 = od.訂單編號 JOIN products p ON od.產品編號 = p.產品編號
                        WHERE s.出貨編號 = ?""", (sid,)).fetchone()[0]
    return float(r or 0)


def assign(conn, sid, vehicle, driver, picker=None):
    """派車：車輛須可用、載重足夠、當天未被占用；司機須在職"""
    s = conn.execute("SELECT 預計出貨日, 出貨狀態編號 FROM shipments WHERE 出貨編號 = ?", (sid,)).fetchone()
    if s is None:
        raise BizError(f"找不到出貨單 {sid}")
    day, st = s
    if st not in (1, 2):
        raise BizError("只有「待揀貨」或「揀貨中」的出貨單可以派車")
    v = conn.execute("SELECT 狀態, 最大載重kg FROM vehicles WHERE 車輛編號 = ?", (vehicle,)).fetchone()
    if v is None or v[0] != "可用":
        raise BizError(f"車輛 {vehicle} 目前不可用（{v[0] if v else '不存在'}）")
    w = shipment_weight(conn, sid)
    if w > v[1]:
        raise BizError(f"貨重 {w:,.0f} kg 超過車輛最大載重 {v[1]:,} kg")
    busy = conn.execute("""SELECT 出貨編號 FROM shipments WHERE 車輛編號 = ? AND 預計出貨日 = ?
                           AND 出貨狀態編號 <> 7 AND 出貨編號 <> ?""", (vehicle, day, sid)).fetchone()
    if busy:
        raise BizError(f"車輛 {vehicle} 在 {day} 已派給 {busy[0]}")
    d = conn.execute("SELECT 職位, 狀態 FROM staff WHERE 員工編號 = ?", (driver,)).fetchone()
    if d is None or d != ("司機", "在職"):
        raise BizError(f"{driver} 不是在職司機")
    conn.execute("UPDATE shipments SET 車輛編號 = ?, 司機編號 = ?, 揀貨員編號 = COALESCE(?, 揀貨員編號) WHERE 出貨編號 = ?",
                 (vehicle, driver, picker, sid))
    conn.commit()
    return w


def advance(conn, sid, new, when=None, note=None):
    """推進出貨狀態，並自動填入實際出貨／到貨時間"""
    row = conn.execute("SELECT 出貨狀態編號, 車輛編號, 實際出貨時間 FROM shipments WHERE 出貨編號 = ?", (sid,)).fetchone()
    if row is None:
        raise BizError(f"找不到出貨單 {sid}")
    cur, veh, shipped = row
    names = status_names(conn)
    if new not in NEXT[cur]:
        allowed = "、".join(names[n] for n in NEXT[cur]) or "（已結案）"
        raise BizError(f"不能從「{names[cur]}」改成「{names[new]}」，只能改成：{allowed}")
    if new == 3 and veh is None:
        raise BizError("尚未派車，不能出貨")
    when = when or datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    sets, args = ["出貨狀態編號 = ?"], [new]
    if new == 3:
        sets.append("實際出貨時間 = ?"); args.append(when)
    if new == 5:
        if shipped and when < shipped:
            raise BizError("到貨時間不能早於出貨時間")
        sets.append("實際到貨時間 = ?"); args.append(when)
    if note:
        sets.append("備註 = ?"); args.append(note)
    conn.execute(f"UPDATE shipments SET {', '.join(sets)} WHERE 出貨編號 = ?", (*args, sid))
    conn.commit()


def create_order(conn, customer, order_date, due, pay, items, note=None):
    """新增訂單＋明細＋一張待揀貨的出貨單（同一個交易，失敗就整筆回復）"""
    if not items:
        raise BizError("至少要有一個品項")
    if due < order_date:
        raise BizError("要求交期不能早於訂單日期")
    ym = order_date[2:4] + order_date[5:7]

    def next_id(table, col, head):
        last = conn.execute(f"SELECT MAX({col}) FROM {table} WHERE {col} LIKE ?", (head + ym + "%",)).fetchone()[0]
        return f"{head}{ym}{(int(last[-3:]) if last else 0) + 1:03d}"
    oid, sid = next_id("orders", "訂單編號", "SO"), next_id("shipments", "出貨編號", "SH")
    try:
        with conn:
            conn.execute("INSERT INTO orders VALUES (?,?,?,?,?,?)", (oid, customer, order_date, due, pay, note))
            for pid, qty in items.items():
                price = conn.execute("SELECT 單價 FROM products WHERE 產品編號 = ?", (pid,)).fetchone()
                if price is None:
                    raise BizError(f"產品 {pid} 不存在")
                conn.execute("INSERT INTO order_details VALUES (?,?,?,?)", (oid, pid, int(qty), price[0]))
            conn.execute("""INSERT INTO shipments (出貨編號, 訂單編號, 預計出貨日, 預計到貨日, 出貨狀態編號, 出貨比例)
                            VALUES (?,?,?,?,1,1.0)""", (sid, oid, order_date, due))
    except sqlite3.IntegrityError as e:
        raise BizError(f"資料庫約束拒絕：{e}") from e
    return oid, sid

"""資料庫（SQLite）：建表與種子資料

對應作業 3、4 的實體類別：會員、班次、座位鎖定（購物車）、訂單、電子票券、通知、客服回饋。
"""
import random
import sqlite3
import threading
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS carriers (id TEXT PRIMARY KEY, name_zh TEXT, name_en TEXT, name_ja TEXT, color TEXT);
CREATE TABLE IF NOT EXISTS stations (id TEXT PRIMARY KEY, name_zh TEXT, name_en TEXT, name_ja TEXT, minutes INTEGER, base_price INTEGER);
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY, carrier_id TEXT REFERENCES carriers(id), origin TEXT REFERENCES stations(id),
    dest TEXT REFERENCES stations(id), depart TEXT, arrive TEXT, price INTEGER, platform TEXT,
    status TEXT DEFAULT 'normal' CHECK (status IN ('normal', 'delayed', 'cancelled')), delay_min INTEGER DEFAULT 0,
    seat_rows INTEGER, seat_cols INTEGER);
CREATE INDEX IF NOT EXISTS ix_trips_search ON trips(origin, dest, depart);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY, name TEXT, phone TEXT UNIQUE, email TEXT, pw_hash TEXT, salt TEXT,
    lang TEXT DEFAULT 'zh', verified INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS sms_codes (phone TEXT PRIMARY KEY, code TEXT, expires TEXT, tries INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, member_id INTEGER REFERENCES members(id), expires TEXT);
CREATE TABLE IF NOT EXISTS passengers (id INTEGER PRIMARY KEY, member_id INTEGER REFERENCES members(id), name TEXT);
CREATE TABLE IF NOT EXISTS seat_locks (
    trip_id INTEGER REFERENCES trips(id), seat_no TEXT, member_id INTEGER REFERENCES members(id), until TEXT,
    PRIMARY KEY (trip_id, seat_no));
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, member_id INTEGER REFERENCES members(id), created TEXT, amount INTEGER,
    status TEXT CHECK (status IN ('pending', 'awaiting_cvs', 'paid', 'failed', 'cancelled')),
    pay_method TEXT, pay_ref TEXT, cvs_code TEXT, pickup TEXT, expires TEXT);
CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY, order_id TEXT REFERENCES orders(id), trip_id INTEGER REFERENCES trips(id), seat_no TEXT,
    passenger TEXT, price INTEGER, status TEXT CHECK (status IN ('held', 'valid', 'refunded', 'changed', 'used')),
    qr_token TEXT, pickup_code TEXT, reminded INTEGER DEFAULT 0, refund_amount INTEGER, refund_fee INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS ux_ticket_seat ON tickets(trip_id, seat_no) WHERE status IN ('held', 'valid');
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY, member_id INTEGER REFERENCES members(id), kind TEXT, params TEXT, created TEXT, read INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY, member_id INTEGER REFERENCES members(id), category TEXT, content TEXT, created TEXT,
    status TEXT DEFAULT 'received');
"""

CARRIERS = [
    ('kuokuang', '國光客運', 'Kuo-Kuang Motor', '國光客運', '#1d4ed8'),
    ('ubus', '統聯客運', 'U-Bus', '統聯客運', '#dc2626'),
    ('aloha', '阿羅哈客運', 'Aloha Bus', 'アロハバス', '#7c3aed'),
    ('hoshin', '和欣客運', 'Ho-Hsin Bus', '和欣客運', '#059669'),
    ('kamalan', '葛瑪蘭客運', 'Kamalan Bus', 'カバラン客運', '#d97706'),
]
# 站名、行車分鐘數、基本票價（示範資料）
STATIONS = [
    ('TPE', '台北轉運站', 'Taipei Bus Station', '台北バスターミナル', 0, 0),
    ('TYA', '桃園機場', 'Taoyuan Airport', '桃園空港', 55, 140),
    ('HSZ', '新竹', 'Hsinchu', '新竹', 80, 140),
    ('ILA', '宜蘭', 'Yilan', '宜蘭', 60, 140),
    ('TXG', '台中', 'Taichung', '台中', 150, 280),
    ('CYI', '嘉義', 'Chiayi', '嘉義', 210, 360),
    ('TNN', '台南', 'Tainan', '台南', 250, 410),
    ('KHH', '高雄', 'Kaohsiung', '高雄', 290, 480),
]
ROUTES = {  # 目的地：可經營的業者
    'TYA': ['kuokuang', 'ubus'], 'HSZ': ['kuokuang', 'ubus'], 'ILA': ['kamalan', 'kuokuang'],
    'TXG': ['kuokuang', 'ubus', 'aloha', 'hoshin'], 'CYI': ['kuokuang', 'ubus', 'hoshin'],
    'TNN': ['kuokuang', 'ubus', 'aloha', 'hoshin'], 'KHH': ['kuokuang', 'ubus', 'aloha', 'hoshin'],
}
PREMIUM = {'aloha': 1.25, 'hoshin': 1.2, 'kamalan': 1.0, 'kuokuang': 1.0, 'ubus': 0.95}
LAYOUT = {'aloha': (9, 3), 'hoshin': (9, 3), 'kamalan': (11, 4), 'kuokuang': (11, 4), 'ubus': (10, 4)}


class Database:
    """一個 SQLite 連線＋全域鎖；寫入集中在 transaction() 內，避免座位超賣"""

    def __init__(self, path):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute('PRAGMA foreign_keys = ON')
        self.lock = threading.RLock()
        self.conn.executescript(SCHEMA)

    def q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        r = self.q(sql, args)
        return r[0] if r else None

    def x(self, sql, args=()):
        with self.lock:
            return self.conn.execute(sql, args)

    def transaction(self):
        db = self

        class Tx:
            def __enter__(self):
                db.lock.acquire()
                db.conn.execute('BEGIN IMMEDIATE')
                return db

            def __exit__(self, et, ev, tb):
                try:
                    db.conn.execute('COMMIT' if et is None else 'ROLLBACK')
                finally:
                    db.lock.release()
                return False
        return Tx()


def seed(db, today=None, days=8, rng_seed=2803):
    """產生今天起 days 天的班次（固定亂數種子，每次結果相同）"""
    if db.one('SELECT COUNT(*) n FROM trips')['n']:
        return
    rng = random.Random(rng_seed)
    today = (today or datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0)
    with db.transaction():
        db.conn.executemany('INSERT INTO carriers VALUES (?,?,?,?,?)', CARRIERS)
        db.conn.executemany('INSERT INTO stations VALUES (?,?,?,?,?,?)', STATIONS)
        st = {s[0]: s for s in STATIONS}
        rows = []
        for d in range(days):
            day = today + timedelta(days=d)
            for dest, carriers in ROUTES.items():
                for c in carriers:
                    n = 6 if st[dest][4] < 100 else 9
                    for k in range(n):
                        h = 6 + k * (17 / n) + rng.uniform(0, 1.2)
                        dep = day + timedelta(hours=int(h), minutes=rng.choice([0, 10, 20, 30, 40, 50]))
                        dur = st[dest][4] + rng.randint(-10, 20)
                        price = int(round(st[dest][5] * PREMIUM[c] / 10) * 10)
                        r, cols = LAYOUT[c]
                        for o, t in (('TPE', dest), (dest, 'TPE')):       # 去程與回程
                            dep2 = dep if o == 'TPE' else dep + timedelta(minutes=rng.choice([20, 40, 60, 80]))
                            plat = f'{rng.randint(1, 3)}F-{rng.randint(1, 16):02d}' if o == 'TPE' else f'{rng.randint(1, 6)}'
                            rows.append((c, o, t, dep2.isoformat(timespec='minutes'),
                                         (dep2 + timedelta(minutes=dur)).isoformat(timespec='minutes'), price, plat, r, cols))
        db.conn.executemany('INSERT INTO trips (carrier_id, origin, dest, depart, arrive, price, platform, seat_rows, seat_cols) '
                            'VALUES (?,?,?,?,?,?,?,?,?)', rows)
        # 臨櫃售出的座位（讓座位圖、剩餘座位數看起來像真實情況）
        db.conn.execute("INSERT INTO members (id, name, phone, verified, created) VALUES (0, '臨櫃售票', '-', 1, ?)", (today.isoformat(),))
        db.conn.execute("INSERT INTO orders (id, member_id, created, amount, status, pay_method) VALUES ('WALKIN', 0, ?, 0, 'paid', 'counter')",
                        (today.isoformat(),))
        sold = []
        for tid, dep, r, cols, price in db.conn.execute('SELECT id, depart, seat_rows, seat_cols, price FROM trips').fetchall():
            hour = int(dep[11:13])
            rate = 0.25 + (0.45 if hour in (7, 8, 17, 18, 19) else 0.15) * rng.random() + (0.2 if dep[:10] == today.date().isoformat() else 0)
            for sn in rng.sample(seat_names(r, cols), int(r * cols * min(rate, 0.97))):
                sold.append((f'W{tid}-{sn}', 'WALKIN', tid, sn, '-', price, 'valid', '', ''))
        db.conn.executemany('INSERT INTO tickets (id, order_id, trip_id, seat_no, passenger, price, status, qr_token, pickup_code) '
                            'VALUES (?,?,?,?,?,?,?,?,?)', sold)


def seat_names(rows, cols):
    letters = 'ABCD'[:cols]
    return [f'{r}{c}' for r in range(1, rows + 1) for c in letters]

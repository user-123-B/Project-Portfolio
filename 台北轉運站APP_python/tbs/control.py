"""控制類別（Control）：對應作業 3 強韌圖與作業 4 設計類別圖

查班次資訊：執行查詢控制 SearchControl、班次資訊控制 TripInfoControl
執行付款交易：交易控制 TransactionControl、票券產生控制 TicketControl、訂單狀態控制 OrderStatusControl
其他使用案例：會員 MemberControl、座位鎖定（購物車）CartControl、退票改票 RefundChangeControl、
             通知 NotificationControl、客服回饋 FeedbackControl、客運業者後台 OperatorControl
"""
import json
import re
import secrets
from datetime import datetime, timedelta

from .db import seat_names
from .services import hash_pw

LOCK_MIN = 10            # 座位加入購物車後保留 10 分鐘
CVS_HOURS = 24           # 超商代碼繳費期限
MAX_SEATS = 6            # 每位會員購物車上限


class BizError(Exception):
    """違反業務規則；code 給前端翻譯成多國語言"""

    def __init__(self, code, **params):
        super().__init__(code)
        self.code, self.params = code, params


def iso(t):
    return t.isoformat(timespec='seconds')


class Clock:
    def __init__(self, fixed=None):
        self.fixed = fixed

    def now(self):
        return self.fixed or datetime.now().replace(microsecond=0)


# ---------------------------------------------------------------- 會員
class MemberControl:
    def __init__(self, db, sms, clock):
        self.db, self.sms, self.clock = db, sms, clock

    def request_code(self, phone):
        if not re.fullmatch(r'09\d{8}', phone or ''):
            raise BizError('phone_invalid')
        code = f'{secrets.randbelow(1_000_000):06d}'
        self.db.x('INSERT OR REPLACE INTO sms_codes VALUES (?,?,?,0)', (phone, code, iso(self.clock.now() + timedelta(minutes=5))))
        self.sms.send(phone, f'【台北轉運站】驗證碼 {code}，5 分鐘內有效。')
        return code

    def register(self, name, phone, email, password, code):
        if not name or len(name) > 30:
            raise BizError('name_invalid')
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email or ''):
            raise BizError('email_invalid')
        if len(password or '') < 8 or not re.search(r'\d', password) or not re.search(r'[A-Za-z]', password):
            raise BizError('password_weak')
        if self.db.one('SELECT id FROM members WHERE phone = ?', (phone,)):
            raise BizError('phone_taken')
        rec = self.db.one('SELECT * FROM sms_codes WHERE phone = ?', (phone,))
        if not rec or rec['expires'] < iso(self.clock.now()):
            raise BizError('code_expired')
        if rec['tries'] >= 5:
            raise BizError('code_locked')
        if rec['code'] != code:
            self.db.x('UPDATE sms_codes SET tries = tries + 1 WHERE phone = ?', (phone,))
            raise BizError('code_wrong')
        h, salt = hash_pw(password)
        cur = self.db.x('INSERT INTO members (name, phone, email, pw_hash, salt, verified, created) VALUES (?,?,?,?,?,1,?)',
                        (name, phone, email, h, salt, iso(self.clock.now())))
        self.db.x('DELETE FROM sms_codes WHERE phone = ?', (phone,))
        self.db.x('INSERT INTO passengers (member_id, name) VALUES (?,?)', (cur.lastrowid, name))
        return self.login(phone, password)

    def login(self, phone, password):
        m = self.db.one('SELECT * FROM members WHERE phone = ? AND id > 0', (phone,))
        if not m or hash_pw(password or '', m['salt'])[0] != m['pw_hash']:
            raise BizError('login_failed')
        token = secrets.token_urlsafe(24)
        self.db.x('INSERT INTO sessions VALUES (?,?,?)', (token, m['id'], iso(self.clock.now() + timedelta(days=7))))
        return {'token': token, 'member': self.profile(m['id'])}

    def logout(self, token):
        self.db.x('DELETE FROM sessions WHERE token = ?', (token,))

    def auth(self, token):
        s = self.db.one('SELECT member_id FROM sessions WHERE token = ? AND expires > ?', (token or '', iso(self.clock.now())))
        if not s:
            raise BizError('login_required')
        return s['member_id']

    def profile(self, mid):
        m = self.db.one('SELECT id, name, phone, email, lang, created FROM members WHERE id = ?', (mid,))
        m['passengers'] = self.db.q('SELECT id, name FROM passengers WHERE member_id = ? ORDER BY id', (mid,))
        return m

    def update(self, mid, name=None, email=None, lang=None):
        if name:
            self.db.x('UPDATE members SET name = ? WHERE id = ?', (name[:30], mid))
        if email:
            if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
                raise BizError('email_invalid')
            self.db.x('UPDATE members SET email = ? WHERE id = ?', (email, mid))
        if lang in ('zh', 'en', 'ja'):
            self.db.x('UPDATE members SET lang = ? WHERE id = ?', (lang, mid))
        return self.profile(mid)

    def add_passenger(self, mid, name):
        if not name or len(name) > 30:
            raise BizError('name_invalid')
        if self.db.one('SELECT COUNT(*) n FROM passengers WHERE member_id = ?', (mid,))['n'] >= 8:
            raise BizError('passenger_limit')
        self.db.x('INSERT INTO passengers (member_id, name) VALUES (?,?)', (mid, name))
        return self.profile(mid)

    def remove_passenger(self, mid, pid):
        self.db.x('DELETE FROM passengers WHERE id = ? AND member_id = ?', (pid, mid))
        return self.profile(mid)


# ---------------------------------------------------------------- 查班次資訊
class TripInfoControl:
    """班次資訊控制：剩餘座位、座位圖（已售、他人保留、自己保留）"""

    def __init__(self, db, clock):
        self.db, self.clock = db, clock

    def cleanup(self):
        self.db.x('DELETE FROM seat_locks WHERE until < ?', (iso(self.clock.now()),))

    def taken(self, trip_id):
        sold = {r['seat_no'] for r in self.db.q("SELECT seat_no FROM tickets WHERE trip_id = ? AND status IN ('held','valid')", (trip_id,))}
        locks = {r['seat_no']: r['member_id'] for r in self.db.q('SELECT seat_no, member_id FROM seat_locks WHERE trip_id = ?', (trip_id,))}
        return sold, locks

    def detail(self, trip_id, mid=None):
        self.cleanup()
        t = self.db.one(TRIP_SQL + ' WHERE t.id = ?', (trip_id,))
        if not t:
            raise BizError('trip_not_found')
        sold, locks = self.taken(trip_id)
        t['seats'] = [{'no': s, 'state': 'sold' if s in sold else ('mine' if locks.get(s) == mid and mid else
                                                                   ('locked' if s in locks else 'free'))}
                      for s in seat_names(t['seat_rows'], t['seat_cols'])]
        t['free'] = sum(1 for s in t['seats'] if s['state'] == 'free')
        return t


TRIP_SQL = """SELECT t.*, c.name_zh carrier_zh, c.name_en carrier_en, c.name_ja carrier_ja, c.color,
       o.name_zh origin_zh, o.name_en origin_en, o.name_ja origin_ja, d.name_zh dest_zh, d.name_en dest_en, d.name_ja dest_ja
FROM trips t JOIN carriers c ON t.carrier_id = c.id JOIN stations o ON t.origin = o.id JOIN stations d ON t.dest = d.id"""


class SearchControl:
    """執行查詢控制：依出發地、目的地、日期查詢，可篩選業者、排序（時間／票價／剩餘座位）"""

    def __init__(self, db, info, clock):
        self.db, self.info, self.clock = db, info, clock

    def stations(self):
        return self.db.q('SELECT * FROM stations ORDER BY minutes')

    def carriers(self):
        return self.db.q('SELECT * FROM carriers')

    def search(self, origin, dest, date, carriers=None, sort='time', max_price=None):
        if not origin or not dest or origin == dest:
            raise BizError('route_invalid')
        try:
            day = datetime.fromisoformat(date).date()
        except Exception:
            raise BizError('date_invalid')
        now = self.clock.now()
        if day < now.date() or day > (now + timedelta(days=30)).date():
            raise BizError('date_range')
        self.info.cleanup()
        rows = self.db.q(TRIP_SQL + """ WHERE t.origin = ? AND t.dest = ? AND substr(t.depart, 1, 10) = ? AND t.depart > ?
                         ORDER BY t.depart""", (origin, dest, day.isoformat(), now.isoformat(timespec='minutes')))
        if carriers:
            rows = [r for r in rows if r['carrier_id'] in carriers]
        if max_price:
            rows = [r for r in rows if r['price'] <= int(max_price)]
        for r in rows:
            used = self.db.one("""SELECT (SELECT COUNT(*) FROM tickets WHERE trip_id = ? AND status IN ('held','valid')) +
                                         (SELECT COUNT(*) FROM seat_locks WHERE trip_id = ?) n""", (r['id'], r['id']))['n']
            r['free'] = r['seat_rows'] * r['seat_cols'] - used
            r['total'] = r['seat_rows'] * r['seat_cols']
        key = {'price': lambda r: (r['price'], r['depart']), 'seats': lambda r: (-r['free'], r['depart'])}.get(sort, lambda r: r['depart'])
        rows.sort(key=key)
        return rows      # 空串列 → 前端顯示替代流程 2a「查無班次」


# ---------------------------------------------------------------- 預約座位（購物車＝座位鎖定）
class CartControl:
    def __init__(self, db, info, clock):
        self.db, self.info, self.clock = db, info, clock

    def lock(self, mid, trip_id, seats):
        now = self.clock.now()
        t = self.db.one('SELECT * FROM trips WHERE id = ?', (trip_id,))
        if not t:
            raise BizError('trip_not_found')
        if t['status'] == 'cancelled':
            raise BizError('trip_cancelled')
        if t['depart'] <= now.isoformat(timespec='minutes'):
            raise BizError('trip_departed')
        valid = set(seat_names(t['seat_rows'], t['seat_cols']))
        if not seats or any(s not in valid for s in seats):
            raise BizError('seat_invalid')
        with self.db.transaction():
            self.db.conn.execute('DELETE FROM seat_locks WHERE until < ?', (iso(now),))
            have = self.db.conn.execute('SELECT COUNT(*) FROM seat_locks WHERE member_id = ?', (mid,)).fetchone()[0]
            if have + len(seats) > MAX_SEATS:
                raise BizError('cart_full', max=MAX_SEATS)
            for s in seats:
                if self.db.conn.execute("SELECT 1 FROM tickets WHERE trip_id = ? AND seat_no = ? AND status IN ('held','valid')",
                                        (trip_id, s)).fetchone():
                    raise BizError('seat_taken', seat=s)
                row = self.db.conn.execute('SELECT member_id FROM seat_locks WHERE trip_id = ? AND seat_no = ?', (trip_id, s)).fetchone()
                if row and row[0] != mid:
                    raise BizError('seat_taken', seat=s)
                self.db.conn.execute('INSERT OR REPLACE INTO seat_locks VALUES (?,?,?,?)', (trip_id, s, mid, iso(now + timedelta(minutes=LOCK_MIN))))
        return self.cart(mid)

    def unlock(self, mid, trip_id, seat):
        self.db.x('DELETE FROM seat_locks WHERE member_id = ? AND trip_id = ? AND seat_no = ?', (mid, trip_id, seat))
        return self.cart(mid)

    def cart(self, mid):
        self.info.cleanup()
        items = self.db.q(TRIP_SQL.replace('SELECT t.*', 'SELECT l.seat_no, l.until, t.*') +
                          ' JOIN seat_locks l ON l.trip_id = t.id WHERE l.member_id = ? ORDER BY t.depart, l.seat_no', (mid,))
        return {'items': items, 'total': sum(i['price'] for i in items),
                'expires': min((i['until'] for i in items), default=None)}


# ---------------------------------------------------------------- 執行付款交易
class OrderStatusControl:
    """訂單狀態控制：pending → paid／failed／cancelled；超商代碼 awaiting_cvs → paid"""

    def __init__(self, db, clock):
        self.db, self.clock = db, clock

    def set(self, oid, status, **kw):
        sets = ', '.join(['status = ?'] + [f'{k} = ?' for k in kw])
        self.db.conn.execute(f'UPDATE orders SET {sets} WHERE id = ?', (status, *kw.values(), oid))

    def get(self, mid, oid):
        o = self.db.one('SELECT * FROM orders WHERE id = ? AND member_id = ?', (oid, mid))
        if not o:
            raise BizError('order_not_found')
        o['tickets'] = self.db.q(TRIP_SQL.replace('SELECT t.*', 'SELECT k.id ticket_id, k.seat_no, k.passenger, k.price ticket_price, '
                                                  'k.status ticket_status, t.*') + ' JOIN tickets k ON k.trip_id = t.id WHERE k.order_id = ?', (oid,))
        return o


class TicketControl:
    """票券產生控制：電子票券 QR Code 或超商取票代碼"""

    def __init__(self, db):
        self.db = db

    def issue(self, oid, pickup):
        for k in self.db.conn.execute("SELECT id FROM tickets WHERE order_id = ? AND status = 'held'", (oid,)).fetchall():
            token = 'TBS:' + k[0] + ':' + secrets.token_hex(6).upper()
            code = (secrets.token_hex(5).upper() if pickup == 'cvs' else None)
            self.db.conn.execute("UPDATE tickets SET status = 'valid', qr_token = ?, pickup_code = ? WHERE id = ?", (token, code, k[0]))


class TransactionControl:
    """交易控制：建立訂單（座位由保留轉為 held）→ 呼叫銀行／第三方支付 → 成功產生票券，失敗依替代流程 4a 可重試或取消"""

    def __init__(self, db, pay, status, tickets, notify, clock):
        self.db, self.pay, self.status, self.tickets, self.notify, self.clock = db, pay, status, tickets, notify, clock

    def create_order(self, mid, passengers):
        now = self.clock.now()
        with self.db.transaction():
            c = self.db.conn
            c.execute('DELETE FROM seat_locks WHERE until < ?', (iso(now),))
            items = c.execute('SELECT l.trip_id, l.seat_no, t.price, t.status FROM seat_locks l JOIN trips t ON t.id = l.trip_id '
                              'WHERE l.member_id = ? ORDER BY l.trip_id, l.seat_no', (mid,)).fetchall()
            if not items:
                raise BizError('cart_empty')
            if any(i[3] == 'cancelled' for i in items):
                raise BizError('trip_cancelled')
            oid = now.strftime('TB%y%m%d') + secrets.token_hex(3).upper()
            amount = sum(i[2] for i in items)
            c.execute("INSERT INTO orders (id, member_id, created, amount, status, expires) VALUES (?,?,?,?,'pending',?)",
                      (oid, mid, iso(now), amount, iso(now + timedelta(minutes=LOCK_MIN))))
            for n, (tid, seat, price, _) in enumerate(items):
                name = (passengers[n] if passengers and n < len(passengers) and passengers[n] else None) or \
                    c.execute('SELECT name FROM members WHERE id = ?', (mid,)).fetchone()[0]
                c.execute("INSERT INTO tickets (id, order_id, trip_id, seat_no, passenger, price, status) VALUES (?,?,?,?,?,?,'held')",
                          (f'{oid}-{n + 1}', oid, tid, seat, name[:30], price))
            c.execute('DELETE FROM seat_locks WHERE member_id = ?', (mid,))
        return oid

    def _order(self, mid, oid, allowed=('pending', 'failed')):
        o = self.db.one('SELECT * FROM orders WHERE id = ? AND member_id = ?', (oid, mid))
        if not o:
            raise BizError('order_not_found')
        if o['status'] not in allowed:
            raise BizError('order_state', status=o['status'])
        if o['status'] in ('pending', 'failed') and o['expires'] < iso(self.clock.now()):
            self.cancel(mid, oid, reason='timeout')
            raise BizError('order_expired')
        return o

    def pay_card(self, mid, oid, card_no, exp, cvv, installments=1, pickup='qr'):
        o = self._order(mid, oid)
        r = self.pay.charge_card(card_no, exp, cvv, o['amount'], int(installments or 1), now=self.clock.now())
        with self.db.transaction():
            if not r['ok']:
                self.status.set(oid, 'failed', pay_method='card')
                return {'ok': False, 'reason': r['reason'], 'order': oid}
            self.status.set(oid, 'paid', pay_method=f'card:{installments}', pay_ref=r['ref'], pickup=pickup)
            self.tickets.issue(oid, pickup)
        self._paid(mid, oid)
        return {'ok': True, 'order': oid, 'ref': r['ref']}

    def pay_wallet_start(self, mid, oid, provider):
        o = self._order(mid, oid)
        if provider not in ('linepay', 'applepay', 'jkopay'):
            raise BizError('provider_invalid')
        ref = self.pay.wallet_session(provider)
        with self.db.transaction():
            self.status.set(oid, 'pending', pay_method=provider, pay_ref=ref)
        return {'session': ref, 'amount': o['amount'], 'provider': provider}

    def pay_wallet_confirm(self, mid, oid, approve, pickup='qr'):
        self._order(mid, oid)
        with self.db.transaction():
            if not approve:
                self.status.set(oid, 'failed')
                return {'ok': False, 'reason': 'wallet_cancelled', 'order': oid}
            self.status.set(oid, 'paid', pickup=pickup)
            self.tickets.issue(oid, pickup)
        self._paid(mid, oid)
        return {'ok': True, 'order': oid}

    def pay_cvs(self, mid, oid, pickup='qr'):
        self._order(mid, oid)
        code = self.pay.cvs_code()
        with self.db.transaction():
            self.status.set(oid, 'awaiting_cvs', pay_method='cvs', cvs_code=code, pickup=pickup,
                            expires=iso(self.clock.now() + timedelta(hours=CVS_HOURS)))
        return {'ok': True, 'order': oid, 'cvs_code': code}

    def cvs_callback(self, oid):
        """超商收款後回呼（模擬）"""
        o = self.db.one('SELECT * FROM orders WHERE id = ?', (oid,))
        if not o or o['status'] != 'awaiting_cvs':
            raise BizError('order_state', status=o['status'] if o else '-')
        with self.db.transaction():
            self.status.set(oid, 'paid')
            self.tickets.issue(oid, o['pickup'])
        self._paid(o['member_id'], oid)
        return {'ok': True}

    def cancel(self, mid, oid, reason='user'):
        o = self.db.one('SELECT * FROM orders WHERE id = ? AND member_id = ?', (oid, mid))
        if not o or o['status'] not in ('pending', 'failed', 'awaiting_cvs'):
            raise BizError('order_state', status=o['status'] if o else '-')
        with self.db.transaction():
            self.status.set(oid, 'cancelled')
            self.db.conn.execute("UPDATE tickets SET status = 'refunded', refund_amount = 0, refund_fee = 0 WHERE order_id = ? AND status = 'held'", (oid,))
        return {'ok': True}

    def expire_stale(self):
        now = iso(self.clock.now())
        for o in self.db.q("SELECT id, member_id FROM orders WHERE status IN ('pending','failed','awaiting_cvs') AND expires < ?", (now,)):
            self.cancel(o['member_id'], o['id'], reason='timeout')

    def _paid(self, mid, oid):
        o = self.db.one('SELECT amount FROM orders WHERE id = ?', (oid,))
        self.notify.push(self.db, mid, 'paid', {'order': oid, 'amount': o['amount']}, self.clock.now())


# ---------------------------------------------------------------- 退票、改票
class RefundChangeControl:
    """退票手續費：出發前 24 小時以上 10%、24 小時內 20%、30 分鐘內不可退；改票限出發前 1 小時、同路線"""

    def __init__(self, db, notify, clock):
        self.db, self.notify, self.clock = db, notify, clock

    def _ticket(self, mid, tid):
        k = self.db.one(TRIP_SQL.replace('SELECT t.*', 'SELECT k.id ticket_id, k.order_id, k.seat_no, k.price ticket_price, k.status ticket_status, '
                                         'k.passenger, t.*') + ' JOIN tickets k ON k.trip_id = t.id JOIN orders o2 ON o2.id = k.order_id '
                                                               'WHERE k.id = ? AND o2.member_id = ?', (tid, mid))
        if not k:
            raise BizError('ticket_not_found')
        if k['ticket_status'] != 'valid':
            raise BizError('ticket_state', status=k['ticket_status'])
        return k

    def quote(self, mid, tid):
        k = self._ticket(mid, tid)
        mins = (datetime.fromisoformat(k['depart']) - self.clock.now()).total_seconds() / 60
        if k['status'] == 'cancelled':
            rate = 0.0                                    # 業者取消班次：全額退費
        elif mins < 30:
            raise BizError('refund_too_late')
        else:
            rate = 0.1 if mins >= 24 * 60 else 0.2
        fee = int(round(k['ticket_price'] * rate))
        return {'ticket': tid, 'price': k['ticket_price'], 'rate': rate, 'fee': fee, 'refund': k['ticket_price'] - fee,
                'can_change': mins >= 60 and k['status'] != 'cancelled'}

    def refund(self, mid, tid):
        q = self.quote(mid, tid)
        with self.db.transaction():
            self.db.conn.execute("UPDATE tickets SET status = 'refunded', refund_amount = ?, refund_fee = ? WHERE id = ?",
                                 (q['refund'], q['fee'], tid))
        self.notify.push(self.db, mid, 'refunded', {'ticket': tid, 'refund': q['refund'], 'fee': q['fee']}, self.clock.now())
        return q

    def change(self, mid, tid, new_trip, seat):
        k = self._ticket(mid, tid)
        q = self.quote(mid, tid)
        if not q['can_change']:
            raise BizError('change_too_late')
        n = self.db.one('SELECT * FROM trips WHERE id = ?', (new_trip,))
        if not n or n['origin'] != k['origin'] or n['dest'] != k['dest']:
            raise BizError('change_route')
        if n['status'] == 'cancelled' or n['depart'] <= self.clock.now().isoformat(timespec='minutes'):
            raise BizError('trip_departed')
        if seat not in seat_names(n['seat_rows'], n['seat_cols']):
            raise BizError('seat_invalid')
        diff = n['price'] - k['ticket_price']
        with self.db.transaction():
            c = self.db.conn
            if c.execute("SELECT 1 FROM tickets WHERE trip_id = ? AND seat_no = ? AND status IN ('held','valid')", (new_trip, seat)).fetchone() or \
                    c.execute('SELECT 1 FROM seat_locks WHERE trip_id = ? AND seat_no = ? AND member_id != ?', (new_trip, seat, mid)).fetchone():
                raise BizError('seat_taken', seat=seat)
            c.execute("UPDATE tickets SET status = 'changed' WHERE id = ?", (tid,))
            new_id = tid.split('-C')[0] + '-C' + secrets.token_hex(2).upper()
            c.execute("INSERT INTO tickets (id, order_id, trip_id, seat_no, passenger, price, status, qr_token, pickup_code) "
                      "VALUES (?,?,?,?,?,?,'valid',?,NULL)",
                      (new_id, k['order_id'], new_trip, seat, k['passenger'], n['price'], 'TBS:' + new_id + ':' + secrets.token_hex(6).upper()))
        self.notify.push(self.db, mid, 'changed', {'ticket': new_id, 'diff': diff}, self.clock.now())
        return {'ticket': new_id, 'diff': diff}


# ---------------------------------------------------------------- 票務紀錄、通知、客服
class HistoryControl:
    def __init__(self, db, clock):
        self.db, self.clock = db, clock

    def tickets(self, mid):
        rows = self.db.q(TRIP_SQL.replace('SELECT t.*', 'SELECT k.id ticket_id, k.order_id, k.seat_no, k.passenger, k.price ticket_price, '
                                          'k.status ticket_status, k.qr_token, k.pickup_code, k.refund_amount, k.refund_fee, o2.pay_method, o2.pickup, t.id trip_id, t.*') +
                         " JOIN tickets k ON k.trip_id = t.id JOIN orders o2 ON o2.id = k.order_id WHERE o2.member_id = ? AND o2.status = 'paid' "
                         'ORDER BY t.depart DESC', (mid,))
        now = self.clock.now().isoformat(timespec='minutes')
        for r in rows:
            r['upcoming'] = r['ticket_status'] == 'valid' and r['arrive'] >= now
        return rows

    def orders(self, mid):
        return self.db.q("SELECT * FROM orders WHERE member_id = ? ORDER BY created DESC", (mid,))


class NotificationControl:
    """站內推播；查詢時順便檢查「出發前 30 分鐘提醒」"""

    def __init__(self, db, notify, clock):
        self.db, self.notify, self.clock = db, notify, clock

    def remind(self):
        now = self.clock.now()
        soon = (now + timedelta(minutes=30)).isoformat(timespec='minutes')
        rows = self.db.q("""SELECT k.id, o.member_id, t.depart, t.platform, t.id trip_id FROM tickets k JOIN orders o ON o.id = k.order_id
                            JOIN trips t ON t.id = k.trip_id WHERE k.status = 'valid' AND k.reminded = 0 AND o.member_id > 0
                            AND t.status != 'cancelled' AND t.depart <= ? AND t.depart > ?""", (soon, now.isoformat(timespec='minutes')))
        for r in rows:
            self.db.x('UPDATE tickets SET reminded = 1 WHERE id = ?', (r['id'],))
            self.notify.push(self.db, r['member_id'], 'reminder', {'ticket': r['id'], 'trip': r['trip_id'], 'depart': r['depart'],
                                                                   'platform': r['platform']}, now)

    def list(self, mid):
        self.remind()
        rows = self.db.q('SELECT * FROM notifications WHERE member_id = ? ORDER BY id DESC LIMIT 50', (mid,))
        for r in rows:
            r['params'] = json.loads(r['params'])
        return {'items': rows, 'unread': sum(1 for r in rows if not r['read'])}

    def read_all(self, mid):
        self.db.x('UPDATE notifications SET read = 1 WHERE member_id = ?', (mid,))


class FeedbackControl:
    CATS = ('ticket', 'refund', 'app', 'service', 'other')

    def __init__(self, db, clock):
        self.db, self.clock = db, clock

    def submit(self, mid, category, content):
        if category not in self.CATS:
            raise BizError('category_invalid')
        if not content or len(content.strip()) < 5 or len(content) > 1000:
            raise BizError('content_length')
        cur = self.db.x('INSERT INTO feedback (member_id, category, content, created) VALUES (?,?,?,?)',
                        (mid, category, content.strip(), iso(self.clock.now())))
        return {'id': cur.lastrowid}

    def list(self, mid):
        return self.db.q('SELECT * FROM feedback WHERE member_id = ? ORDER BY id DESC', (mid,))


class OperatorControl:
    """客運公司（外部動作者）：更新班次異動 → 通知已購票旅客"""

    def __init__(self, db, notify, clock):
        self.db, self.notify, self.clock = db, notify, clock

    def trips(self, date, carrier=None):
        sql = TRIP_SQL + ' WHERE substr(t.depart, 1, 10) = ?'
        rows = self.db.q(sql + (' AND t.carrier_id = ?' if carrier else '') + ' ORDER BY t.depart', (date, carrier) if carrier else (date,))
        for r in rows:
            r['sold'] = self.db.one("SELECT COUNT(*) n FROM tickets WHERE trip_id = ? AND status = 'valid'", (r['id'],))['n']
            r['total'] = r['seat_rows'] * r['seat_cols']
        return rows

    def update(self, trip_id, status=None, delay_min=0, platform=None):
        t = self.db.one('SELECT * FROM trips WHERE id = ?', (trip_id,))
        if not t:
            raise BizError('trip_not_found')
        events = []
        if status in ('normal', 'delayed', 'cancelled') and (status != t['status'] or int(delay_min or 0) != t['delay_min']):
            self.db.x('UPDATE trips SET status = ?, delay_min = ? WHERE id = ?', (status, int(delay_min or 0) if status == 'delayed' else 0, trip_id))
            if status != 'normal':
                events.append((status, {'delay': int(delay_min or 0)}))
        if platform and platform != t['platform']:
            self.db.x('UPDATE trips SET platform = ? WHERE id = ?', (platform, trip_id))
            events.append(('platform', {'platform': platform, 'old': t['platform']}))
        members = [r['member_id'] for r in self.db.q("""SELECT DISTINCT o.member_id FROM tickets k JOIN orders o ON o.id = k.order_id
                                                        WHERE k.trip_id = ? AND k.status = 'valid' AND o.member_id > 0""", (trip_id,))]
        for kind, p in events:
            for m in members:
                self.notify.push(self.db, m, kind, {'trip': trip_id, 'depart': t['depart'], 'dest': t['dest'], **p}, self.clock.now())
        return {'notified': len(members) * len(events), 'events': [e[0] for e in events]}

    def stats(self, date):
        r = self.db.one("""SELECT COUNT(DISTINCT t.id) trips, COALESCE(SUM(CASE WHEN k.status='valid' THEN 1 END),0) sold,
                           COALESCE(SUM(CASE WHEN k.status='valid' AND o.member_id > 0 THEN k.price END),0) app_revenue,
                           COALESCE(SUM(CASE WHEN k.status='valid' AND o.member_id > 0 THEN 1 END),0) app_sold
                           FROM trips t LEFT JOIN tickets k ON k.trip_id = t.id LEFT JOIN orders o ON o.id = k.order_id
                           WHERE substr(t.depart,1,10) = ?""", (date,))
        cap = self.db.one('SELECT COALESCE(SUM(seat_rows*seat_cols),0) c FROM trips WHERE substr(depart,1,10) = ?', (date,))['c']
        r['load'] = r['sold'] / cap if cap else 0
        return r

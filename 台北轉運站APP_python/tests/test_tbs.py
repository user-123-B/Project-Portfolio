"""單元測試：python tests/test_tbs.py（也可用 pytest）
固定時鐘在 2026-12-12 09:00，涵蓋九個使用案例的主流程與替代流程。"""
import os
import sys
import threading
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import build_controls
from tbs.control import BizError, Clock
from tbs.db import Database, seed

NOW = datetime(2026, 12, 12, 9, 0)


def fresh():
    db = Database(':memory:')
    seed(db, today=NOW)
    clock = Clock(NOW)
    return build_controls(db, clock, pay_seed=1), clock


def expect(code, f, *a, **k):
    try:
        f(*a, **k)
    except BizError as e:
        assert e.code == code, (e.code, code)
        return
    raise AssertionError('應該拋出 ' + code)


def signup(c, phone='0912345678'):
    code = c.member.request_code(phone)
    return c.member.register('張育嘉', phone, 'bbq@example.com', 'abc12345', code)


def first_trip(c, dest='TXG', day=1):
    d = (NOW + timedelta(days=day)).date().isoformat()
    return c.search.search('TPE', dest, d)[0]


def free_seats(c, tid, n):
    return [s['no'] for s in c.info.detail(tid)['seats'] if s['state'] == 'free'][:n]


def buy(c, mid, tid, n=1, card='4111111111111111'):
    c.cart.lock(mid, tid, free_seats(c, tid, n))
    oid = c.trans.create_order(mid, [])
    return oid, c.trans.pay_card(mid, oid, card, '12/28', '123')


TESTS = []
test = TESTS.append


@test
def t_register_login():
    c, _ = fresh()
    expect('phone_invalid', c.member.request_code, '12345')
    code = c.member.request_code('0912345678')
    expect('code_wrong', c.member.register, 'A', '0912345678', 'a@b.co', 'abc12345', '000000' if code != '000000' else '111111')
    expect('password_weak', c.member.register, 'A', '0912345678', 'a@b.co', 'short', code)
    r = c.member.register('張育嘉', '0912345678', 'bbq@example.com', 'abc12345', code)
    assert r['member']['name'] == '張育嘉' and c.member.auth(r['token']) == r['member']['id']
    expect('phone_taken', signup, c)
    expect('login_failed', c.member.login, '0912345678', 'wrong123')
    assert any(code in txt for _, txt in c.sms.outbox)


@test
def t_search_filter_sort():
    c, _ = fresh()
    d = (NOW + timedelta(days=1)).date().isoformat()
    rows = c.search.search('TPE', 'KHH', d)
    assert rows and all(r['dest'] == 'KHH' and r['depart'][:10] == d for r in rows)
    assert [r['depart'] for r in rows] == sorted(r['depart'] for r in rows)
    p = c.search.search('TPE', 'KHH', d, sort='price')
    assert [r['price'] for r in p] == sorted(r['price'] for r in p)
    only = c.search.search('TPE', 'KHH', d, carriers=['aloha'])
    assert only and all(r['carrier_id'] == 'aloha' for r in only)
    assert c.search.search('TPE', 'KHH', d, max_price=1) == []          # 替代流程 2a：查無班次
    today = c.search.search('TPE', 'TXG', NOW.date().isoformat())
    assert all(r['depart'] > NOW.isoformat(timespec='minutes') for r in today), '已發車的班次不顯示'
    expect('route_invalid', c.search.search, 'TPE', 'TPE', d)
    expect('date_range', c.search.search, 'TPE', 'TXG', '2020-01-01')


@test
def t_seat_lock_no_oversell():
    c, clock = fresh()
    a = signup(c)['member']['id']
    b = signup(c, '0987654321')['member']['id']
    t = first_trip(c)
    s = free_seats(c, t['id'], 1)
    c.cart.lock(a, t['id'], s)
    expect('seat_taken', c.cart.lock, b, t['id'], s)
    assert c.info.detail(t['id'], b)['seats'][[x['no'] for x in c.info.detail(t['id'])['seats']].index(s[0])]['state'] == 'locked'
    clock.fixed = NOW + timedelta(minutes=11)                           # 超過 10 分鐘保留時間
    c.cart.lock(b, t['id'], s)
    assert c.cart.cart(a)['items'] == [] and len(c.cart.cart(b)['items']) == 1


@test
def t_concurrent_lock():
    c, _ = fresh()
    ids = [signup(c, f'09000000{i:02d}')['member']['id'] for i in range(8)]
    t = first_trip(c)
    s = free_seats(c, t['id'], 1)
    ok = []

    def go(m):
        try:
            c.cart.lock(m, t['id'], s)
            ok.append(m)
        except BizError:
            pass
    th = [threading.Thread(target=go, args=(m,)) for m in ids]
    [x.start() for x in th]
    [x.join() for x in th]
    assert len(ok) == 1, '8 人同時搶同一個座位，只能有 1 人成功'


@test
def t_pay_card_success_and_ticket():
    c, _ = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c)
    before = c.info.detail(t['id'])['free']
    oid, r = buy(c, m, t['id'], 2)
    assert r['ok'] and c.status.get(m, oid)['status'] == 'paid'
    ks = c.history.tickets(m)
    assert len(ks) == 2 and all(k['ticket_status'] == 'valid' and k['qr_token'].startswith('TBS:') for k in ks)
    assert c.info.detail(t['id'])['free'] == before - 2
    assert c.notes.list(m)['items'][0]['kind'] == 'paid'


@test
def t_pay_card_fail_then_retry():
    c, _ = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c)
    oid, r = buy(c, m, t['id'], 1, card='4000000000000002')            # 替代流程 4a：餘額不足
    assert not r['ok'] and r['reason'] == 'insufficient_funds' and c.status.get(m, oid)['status'] == 'failed'
    assert c.trans.pay_card(m, oid, '4111 1111 1111 1112', '12/28', '123')['reason'] == 'card_invalid'
    assert c.trans.pay_card(m, oid, '4111111111111111', '12/28', '123')['ok']     # 重新付款成功
    expect('order_state', c.trans.pay_card, m, oid, '4111111111111111', '12/28', '123')


@test
def t_cvs_and_wallet():
    c, _ = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c)
    c.cart.lock(m, t['id'], free_seats(c, t['id'], 1))
    oid = c.trans.create_order(m, ['王小明'])
    r = c.trans.pay_cvs(m, oid, pickup='cvs')
    assert r['cvs_code'].startswith('CVS') and c.status.get(m, oid)['status'] == 'awaiting_cvs'
    c.trans.cvs_callback(oid)
    k = c.history.tickets(m)[0]
    assert k['passenger'] == '王小明' and k['pickup_code'] and len(k['pickup_code']) == 10
    c.cart.lock(m, t['id'], free_seats(c, t['id'], 1))
    o2 = c.trans.create_order(m, [])
    c.trans.pay_wallet_start(m, o2, 'linepay')
    assert not c.trans.pay_wallet_confirm(m, o2, False)['ok']
    c.trans.pay_wallet_start(m, o2, 'linepay')
    assert c.trans.pay_wallet_confirm(m, o2, True)['ok']


@test
def t_order_cancel_releases_seat():
    c, clock = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c)
    s = free_seats(c, t['id'], 1)
    c.cart.lock(m, t['id'], s)
    oid = c.trans.create_order(m, [])
    assert c.info.detail(t['id'])['seats'][[x['no'] for x in c.info.detail(t['id'])['seats']].index(s[0])]['state'] == 'sold'
    clock.fixed = NOW + timedelta(minutes=15)
    expect('order_expired', c.trans.pay_card, m, oid, '4111111111111111', '12/28', '123')
    assert c.status.get(m, oid)['status'] == 'cancelled'
    assert s[0] in free_seats(c, t['id'], 999)


@test
def t_refund_fee_rules():
    c, clock = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c, day=3)
    buy(c, m, t['id'], 2)
    k1, k2 = [k['ticket_id'] for k in c.history.tickets(m)]
    q = c.refund.quote(m, k1)
    assert q['rate'] == 0.1 and q['refund'] == t['price'] - round(t['price'] * 0.1)
    c.refund.refund(m, k1)
    expect('ticket_state', c.refund.refund, m, k1)
    clock.fixed = datetime.fromisoformat(t['depart']) - timedelta(hours=2)
    assert c.refund.quote(m, k2)['rate'] == 0.2
    clock.fixed = datetime.fromisoformat(t['depart']) - timedelta(minutes=20)
    expect('refund_too_late', c.refund.quote, m, k2)


@test
def t_change_ticket():
    c, _ = fresh()
    m = signup(c)['member']['id']
    d = (NOW + timedelta(days=2)).date().isoformat()
    a, b = c.search.search('TPE', 'TNN', d)[:2]
    buy(c, m, a['id'], 1)
    k = c.history.tickets(m)[0]['ticket_id']
    seat = free_seats(c, b['id'], 1)[0]
    r = c.refund.change(m, k, b['id'], seat)
    ks = {x['ticket_id']: x for x in c.history.tickets(m)}
    assert ks[k]['ticket_status'] == 'changed' and ks[r['ticket']]['trip_id'] == b['id'] and ks[r['ticket']]['seat_no'] == seat
    other = c.search.search('TPE', 'KHH', d)[0]
    expect('change_route', c.refund.change, m, r['ticket'], other['id'], 'A1')


@test
def t_operator_notify_and_reminder():
    c, clock = fresh()
    m = signup(c)['member']['id']
    t = first_trip(c, day=0)
    buy(c, m, t['id'], 1)
    r = c.operator.update(t['id'], 'delayed', 15, '2F-08')
    assert r['notified'] == 2 and set(r['events']) == {'delayed', 'platform'}
    kinds = [n['kind'] for n in c.notes.list(m)['items']]
    assert 'delayed' in kinds and 'platform' in kinds
    clock.fixed = datetime.fromisoformat(t['depart']) - timedelta(minutes=25)
    assert c.notes.list(m)['items'][0]['kind'] == 'reminder'
    n = len(c.notes.list(m)['items'])
    assert len(c.notes.list(m)['items']) == n, '提醒只發一次'
    c.operator.update(t['id'], 'cancelled')
    k = c.history.tickets(m)[0]['ticket_id']
    assert c.refund.quote(m, k)['fee'] == 0, '業者取消班次全額退費'


@test
def t_feedback_and_history():
    c, _ = fresh()
    m = signup(c)['member']['id']
    expect('content_length', c.feedback.submit, m, 'app', 'hi')
    c.feedback.submit(m, 'refund', '請問退票款多久會退回信用卡？')
    assert c.feedback.list(m)[0]['category'] == 'refund'
    expect('category_invalid', c.feedback.submit, m, 'xx', '內容內容內容')


@test
def t_api_end_to_end():
    from app import create_app
    app = create_app(':memory:', clock=Clock(NOW))
    cl = app.test_client()
    code = cl.post('/api/sms', json={'phone': '0911222333'}).json['demo_code']
    tok = cl.post('/api/register', json={'name': 'Test', 'phone': '0911222333', 'email': 't@t.tw', 'password': 'abc12345', 'code': code}).json['token']
    h = {'X-Token': tok}
    d = (NOW + timedelta(days=1)).date().isoformat()
    tr = cl.get(f'/api/trips?origin=TPE&dest=HSZ&date={d}&sort=price').json[0]
    seat = [s['no'] for s in cl.get(f"/api/trips/{tr['id']}").json['seats'] if s['state'] == 'free'][0]
    assert cl.post('/api/cart', json={'trip_id': tr['id'], 'seats': [seat]}, headers=h).status_code == 200
    o = cl.post('/api/orders', json={}, headers=h).json
    assert cl.post(f"/api/orders/{o['id']}/pay", json={'method': 'card', 'card_no': '4111111111111111', 'exp': '12/28', 'cvv': '123'},
                   headers=h).json['ok']
    k = cl.get('/api/tickets', headers=h).json[0]
    svg = cl.get(f"/api/tickets/{k['ticket_id']}/qr.svg?t={tok}")
    assert svg.status_code == 200 and b'<svg' in svg.data
    assert cl.get('/api/tickets').status_code == 401


if __name__ == '__main__':
    for f in TESTS:
        f()
        print('PASS', f.__name__[2:])
    print(f'{len(TESTS)}/{len(TESTS)} 項測試通過')

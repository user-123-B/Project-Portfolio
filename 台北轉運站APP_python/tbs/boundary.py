"""邊界類別（Boundary）：REST API

APP 介面（static/index.html）與客運業者後台（static/operator.html）都透過這些 API 和控制類別溝通。
"""
import io
from functools import wraps

import segno
from flask import Blueprint, Response, current_app, jsonify, request

from .control import BizError

api = Blueprint('api', __name__, url_prefix='/api')


def ctl():
    return current_app.config['CTL']


def body():
    return request.get_json(silent=True) or {}


def handle(f):
    @wraps(f)
    def w(*a, **k):
        try:
            r = f(*a, **k)
            return jsonify(r if r is not None else {'ok': True})
        except BizError as e:
            return jsonify({'error': e.code, 'params': e.params}), 401 if e.code == 'login_required' else 400
    return w


def member():
    return ctl().member.auth(request.headers.get('X-Token'))


# ---------- 會員（註冊、登入、個人資料、常用乘客）
@api.post('/sms')
@handle
def sms():
    code = ctl().member.request_code(body().get('phone'))
    # 示範環境沒有真的簡訊，直接回傳驗證碼給介面以「模擬簡訊」顯示
    return {'sent': True, 'demo_code': code if current_app.config.get('DEMO_SMS', True) else None}


@api.post('/register')
@handle
def register():
    b = body()
    return ctl().member.register(b.get('name'), b.get('phone'), b.get('email'), b.get('password'), b.get('code'))


@api.post('/login')
@handle
def login():
    b = body()
    return ctl().member.login(b.get('phone'), b.get('password'))


@api.post('/logout')
@handle
def logout():
    ctl().member.logout(request.headers.get('X-Token'))


@api.get('/me')
@handle
def me():
    return ctl().member.profile(member())


@api.patch('/me')
@handle
def me_update():
    b = body()
    return ctl().member.update(member(), b.get('name'), b.get('email'), b.get('lang'))


@api.post('/passengers')
@handle
def passenger_add():
    return ctl().member.add_passenger(member(), body().get('name'))


@api.delete('/passengers/<int:pid>')
@handle
def passenger_del(pid):
    return ctl().member.remove_passenger(member(), pid)


# ---------- 查班次資訊
@api.get('/meta')
@handle
def meta():
    c = ctl()
    return {'stations': c.search.stations(), 'carriers': c.search.carriers(), 'now': c.clock.now().isoformat()}


@api.get('/trips')
@handle
def trips():
    a = request.args
    return ctl().search.search(a.get('origin'), a.get('dest'), a.get('date'), [x for x in a.get('carriers', '').split(',') if x],
                               a.get('sort', 'time'), a.get('max_price'))


@api.get('/trips/<int:tid>')
@handle
def trip(tid):
    try:
        mid = member()
    except BizError:
        mid = None
    return ctl().info.detail(tid, mid)


# ---------- 購物車（座位鎖定）
@api.get('/cart')
@handle
def cart():
    return ctl().cart.cart(member())


@api.post('/cart')
@handle
def cart_add():
    b = body()
    return ctl().cart.lock(member(), int(b.get('trip_id', 0)), b.get('seats') or [])


@api.delete('/cart/<int:tid>/<seat>')
@handle
def cart_del(tid, seat):
    return ctl().cart.unlock(member(), tid, seat)


# ---------- 執行付款交易
@api.post('/orders')
@handle
def order_create():
    oid = ctl().trans.create_order(member(), body().get('passengers') or [])
    return ctl().status.get(member(), oid)


@api.get('/orders')
@handle
def orders():
    ctl().trans.expire_stale()
    return ctl().history.orders(member())


@api.get('/orders/<oid>')
@handle
def order(oid):
    return ctl().status.get(member(), oid)


@api.post('/orders/<oid>/pay')
@handle
def pay(oid):
    b, t, mid = body(), ctl().trans, member()
    m, pickup = b.get('method'), b.get('pickup', 'qr')
    if m == 'card':
        return t.pay_card(mid, oid, b.get('card_no', ''), b.get('exp', ''), b.get('cvv', ''), b.get('installments', 1), pickup)
    if m == 'cvs':
        return t.pay_cvs(mid, oid, pickup)
    if m in ('linepay', 'applepay', 'jkopay'):
        return t.pay_wallet_start(mid, oid, m)
    raise BizError('method_invalid')


@api.post('/orders/<oid>/wallet')
@handle
def wallet(oid):
    b = body()
    return ctl().trans.pay_wallet_confirm(member(), oid, bool(b.get('approve')), b.get('pickup', 'qr'))


@api.post('/orders/<oid>/cancel')
@handle
def cancel(oid):
    return ctl().trans.cancel(member(), oid)


@api.post('/orders/<oid>/cvs-paid')
@handle
def cvs_paid(oid):
    """模擬超商收款後的回呼（示範用）"""
    member()
    return ctl().trans.cvs_callback(oid)


# ---------- 票券、退改票、紀錄
@api.get('/tickets')
@handle
def tickets():
    return ctl().history.tickets(member())


@api.get('/tickets/<tid>/qr.svg')
def qr(tid):
    try:
        mid = ctl().member.auth(request.args.get('t'))
    except BizError:
        return Response(status=401)
    k = ctl().db.one("SELECT k.qr_token FROM tickets k JOIN orders o ON o.id = k.order_id WHERE k.id = ? AND o.member_id = ?", (tid, mid))
    if not k or not k['qr_token']:
        return Response(status=404)
    buf = io.BytesIO()
    segno.make(k['qr_token'], error='m').save(buf, kind='svg', scale=6, border=2, dark='#0f172a')
    return Response(buf.getvalue(), mimetype='image/svg+xml')


@api.get('/tickets/<tid>/refund')
@handle
def refund_quote(tid):
    return ctl().refund.quote(member(), tid)


@api.post('/tickets/<tid>/refund')
@handle
def refund(tid):
    return ctl().refund.refund(member(), tid)


@api.post('/tickets/<tid>/change')
@handle
def change(tid):
    b = body()
    return ctl().refund.change(member(), tid, int(b.get('trip_id', 0)), b.get('seat', ''))


@api.get('/notifications')
@handle
def notes():
    return ctl().notes.list(member())


@api.post('/notifications/read')
@handle
def notes_read():
    ctl().notes.read_all(member())


@api.get('/feedback')
@handle
def fb_list():
    return ctl().feedback.list(member())


@api.post('/feedback')
@handle
def fb():
    b = body()
    return ctl().feedback.submit(member(), b.get('category'), b.get('content'))


# ---------- 客運業者後台（外部動作者：客運公司）
@api.get('/operator/trips')
@handle
def op_trips():
    return ctl().operator.trips(request.args.get('date'), request.args.get('carrier') or None)


@api.get('/operator/stats')
@handle
def op_stats():
    return ctl().operator.stats(request.args.get('date'))


@api.post('/operator/trips/<int:tid>')
@handle
def op_update(tid):
    b = body()
    return ctl().operator.update(tid, b.get('status'), b.get('delay_min', 0), b.get('platform'))

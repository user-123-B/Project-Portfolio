"""台北轉運站 APP 系統：啟動伺服器
執行：python app.py          → 自動開啟瀏覽器 http://127.0.0.1:5803
     python app.py --reset  → 清除資料重新產生班次
"""
import os
import sys
import threading
import webbrowser
from types import SimpleNamespace

from flask import Flask, send_from_directory

from tbs import control as C
from tbs.boundary import api
from tbs.db import Database, seed
from tbs.services import NotificationService, PaymentGateway, SmsGateway

BASE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, 'frozen', False) else __file__)), 'data')


def build_controls(db, clock=None, pay_seed=None):
    clock = clock or C.Clock()
    sms = SmsGateway()
    notify = NotificationService(sms)
    info = C.TripInfoControl(db, clock)
    status = C.OrderStatusControl(db, clock)
    tickets = C.TicketControl(db)
    return SimpleNamespace(
        db=db, clock=clock, sms=sms,
        member=C.MemberControl(db, sms, clock), info=info, search=C.SearchControl(db, info, clock),
        cart=C.CartControl(db, info, clock), status=status, tickets=tickets,
        trans=C.TransactionControl(db, PaymentGateway(pay_seed), status, tickets, notify, clock),
        refund=C.RefundChangeControl(db, notify, clock), history=C.HistoryControl(db, clock),
        notes=C.NotificationControl(db, notify, clock), feedback=C.FeedbackControl(db, clock),
        operator=C.OperatorControl(db, notify, clock))


def create_app(db_path=None, clock=None):
    app = Flask(__name__, static_folder=os.path.join(BASE, 'static'), static_url_path='/static')
    app.json.ensure_ascii = False
    if db_path is None:
        os.makedirs(DATA, exist_ok=True)
        db_path = os.path.join(DATA, 'tbs.db')
    db = Database(db_path)
    seed(db, today=clock.now() if clock else None)
    app.config['CTL'] = build_controls(db, clock)
    app.register_blueprint(api)

    @app.get('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')

    @app.get('/operator')
    def operator():
        return send_from_directory(app.static_folder, 'operator.html')

    return app


if __name__ == '__main__':
    if '--reset' in sys.argv and os.path.exists(os.path.join(DATA, 'tbs.db')):
        os.remove(os.path.join(DATA, 'tbs.db'))
    port = 5803
    if '--no-browser' not in sys.argv:
        threading.Timer(1.2, lambda: webbrowser.open(f'http://127.0.0.1:{port}/')).start()
    print(f'台北轉運站 APP：http://127.0.0.1:{port}/　客運業者後台：http://127.0.0.1:{port}/operator　（Ctrl+C 結束）')
    create_app().run(host='127.0.0.1', port=port, debug=False, threaded=True)

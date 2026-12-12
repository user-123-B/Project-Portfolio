"""外部動作者的模擬服務：簡訊閘道、銀行／第三方支付、通知服務

作業 2 的使用案例圖中，「銀行／第三方支付」與「客服中心」是外部動作者；
這裡用程式模擬它們的回應，讓主流程與替代流程（交易失敗）都能實際操作。
"""
import hashlib
import random
import secrets
import string


class SmsGateway:
    """簡訊閘道（模擬）：不真的發簡訊，把驗證碼記在 outbox，介面以提示訊息顯示"""

    def __init__(self):
        self.outbox = []

    def send(self, phone, text):
        self.outbox.append((phone, text))
        return True


def luhn_ok(num):
    digits = [int(c) for c in num if c.isdigit()]
    if len(digits) < 13:
        return False
    s = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d *= 2
            d -= 9 if d > 9 else 0
        s += d
    return s % 10 == 0


class PaymentGateway:
    """銀行／第三方支付（模擬）

    信用卡：檢查卡號（Luhn）、有效期限、CVV；卡號結尾 0002 模擬「餘額不足」、0010 模擬「需 3D 驗證失敗」，
    用來展示使用案例規格中的替代流程 4a（交易失敗）。
    超商代碼：產生 14 碼繳費代碼，繳費後由超商回呼。
    電子支付：LINE Pay／Apple Pay／街口支付，使用者在模擬授權頁按「確認」或「取消」。
    """
    DECLINE = {'0002': 'insufficient_funds', '0010': 'auth_failed'}

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def charge_card(self, card_no, exp, cvv, amount, installments=1, now=None):
        card_no = card_no.replace(' ', '').replace('-', '')
        if not luhn_ok(card_no):
            return {'ok': False, 'reason': 'card_invalid'}
        try:
            mm, yy = exp.split('/')
            mm, yy = int(mm), 2000 + int(yy)
            assert 1 <= mm <= 12
        except Exception:
            return {'ok': False, 'reason': 'exp_invalid'}
        if now and (yy, mm) < (now.year, now.month):
            return {'ok': False, 'reason': 'card_expired'}
        if not (cvv.isdigit() and len(cvv) in (3, 4)):
            return {'ok': False, 'reason': 'cvv_invalid'}
        if installments not in (1, 3, 6):
            return {'ok': False, 'reason': 'installments_invalid'}
        r = self.DECLINE.get(card_no[-4:])
        if r:
            return {'ok': False, 'reason': r}
        return {'ok': True, 'ref': 'AUTH' + ''.join(self.rng.choice(string.digits) for _ in range(8)),
                'masked': '**** ' + card_no[-4:]}

    def cvs_code(self):
        return 'CVS' + ''.join(self.rng.choice(string.digits) for _ in range(11))

    def wallet_session(self, provider):
        return provider.upper() + '-' + secrets.token_hex(4).upper()


class NotificationService:
    """通知服務：寫入站內通知（APP 推播）並模擬寄出簡訊／電子郵件"""

    def __init__(self, sms):
        self.sms = sms

    def push(self, db, member_id, kind, params, now):
        import json
        db.x('INSERT INTO notifications (member_id, kind, params, created) VALUES (?,?,?,?)',
             (member_id, kind, json.dumps(params, ensure_ascii=False), now.isoformat(timespec='seconds')))


def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    return hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), 120_000).hex(), salt

"""系統架構圖 / 運作腳本圖：同一份座標同時輸出 draw.io 檔與 SVG（供報告與簡報）"""
import html, math, sys
W, H = 1640, 1000
FONT = '標楷體'
C = {'blue': ('#DAE8FC', '#6C8EBF'), 'green': ('#D5E8D4', '#82B366'), 'orange': ('#FFE6CC', '#D79B00'),
     'purple': ('#E1D5E7', '#9673A6'), 'gray': ('#F5F5F5', '#666666'), 'yellow': ('#FFF2CC', '#D6B656'), 'red': ('#F8CECC', '#B85450')}
CONT = [
    ('L1', '使用者端', 30, 110, 300, 850, 'gray'),
    ('L2', '邊界層：REST API', 360, 110, 280, 850, 'gray'),
    ('L3', '控制層：control.py', 690, 110, 560, 850, 'gray'),
    ('L4', '實體層與外部服務', 1290, 110, 330, 850, 'gray'),
]
NODES = [
    ('user', '會員／乘客\n手機 APP', 60, 200, 240, 110, 'cube', 'blue'),
    ('op', '客運公司\n業者後台', 60, 640, 240, 110, 'cube', 'blue'),
    ('api_t', '/api/trips\n/api/cart', 385, 170, 230, 90, 'box', 'green'),
    ('api_o', '/api/orders\n/pay', 385, 330, 230, 90, 'box', 'green'),
    ('api_k', '/api/tickets\n/refund、/change', 385, 490, 230, 90, 'box', 'green'),
    ('api_n', '/api/operator\n/notifications', 385, 650, 230, 90, 'box', 'green'),
    ('api_m', '/api/register\n/login', 385, 810, 230, 90, 'box', 'green'),
    ('sc', '執行查詢控制\n班次資訊控制', 740, 170, 200, 90, 'box', 'purple'),
    ('cc', '座位鎖定控制\n（購物車）', 1030, 170, 200, 90, 'box', 'purple'),
    ('tc', '交易控制\n訂單狀態控制', 1030, 330, 200, 90, 'box', 'purple'),
    ('rc', '退票改票控制\n手續費計算', 740, 490, 200, 90, 'box', 'purple'),
    ('kc', '票券產生控制\nQR Code', 1030, 490, 200, 90, 'box', 'purple'),
    ('oc', '業者控制\n班次異動', 740, 650, 200, 90, 'box', 'purple'),
    ('nc', '通知控制\n候車提醒', 1030, 650, 200, 90, 'box', 'purple'),
    ('mc', '會員控制\n簡訊驗證', 740, 810, 200, 90, 'box', 'purple'),
    ('db', 'SQLite 資料庫\n班次、訂單、票券', 1320, 155, 270, 120, 'cyl', 'yellow'),
    ('pay', '銀行／第三方支付\n（模擬）', 1320, 320, 270, 100, 'cube', 'orange'),
    ('sms', '簡訊閘道\n（模擬）', 1320, 645, 270, 100, 'cube', 'orange'),
]
ARCH_EDGES = [('user', 'api_t', ''), ('user', 'api_o', ''), ('user', 'api_k', ''), ('user', 'api_m', ''), ('op', 'api_n', ''),
              ('api_t', 'sc', ''), ('sc', 'cc', ''), ('api_o', 'tc', ''), ('api_k', 'rc', ''), ('api_n', 'oc', ''), ('api_m', 'mc', ''),
              ('cc', 'db', ''), ('tc', 'pay', ''), ('tc', 'kc', ''), ('oc', 'nc', ''), ('nc', 'sms', ''), ('mc', 'sms', '')]
SCEN = [
    ('A.0', 'user', 'api_t', '輸入條件', '#1F6FD1'), ('A.1', 'api_t', 'sc', '查詢班次', '#1F6FD1'),
    ('A.2', 'sc', 'cc', '選位', '#1F6FD1'), ('A.3', 'cc', 'db', '鎖定', '#1F6FD1'),
    ('B.0', 'user', 'api_o', '選擇付款', '#D9480F'), ('B.1', 'api_o', 'tc', '建立訂單', '#D9480F'),
    ('B.2', 'tc', 'pay', '授權', '#D9480F'), ('B.3', 'tc', 'kc', '產生電子票券', '#D9480F'),
    ('C.0', 'op', 'api_n', '班次異動', '#2B8A3E'), ('C.1', 'api_n', 'oc', '更新班次', '#2B8A3E'),
    ('C.2', 'oc', 'nc', '通知', '#2B8A3E'), ('C.3', 'nc', 'sms', '推播', '#2B8A3E'),
]
N = {n[0]: n for n in NODES}

def center(n): return (n[2] + n[4] / 2, n[3] + n[5] / 2)
def clip(n, tx, ty):
    cx, cy = center(n); dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0: return cx, cy
    s = min((n[4] / 2 + 6) / abs(dx) if dx else 1e9, (n[5] / 2 + 6) / abs(dy) if dy else 1e9)
    return cx + dx * s, cy + dy * s

# ---------------- draw.io ----------------
def drawio(path, edges, title=None, scen=False):
    cells, k = [], 2
    def add(xml):
        nonlocal k; cells.append(xml.replace('ID', f'c{k}')); k += 1; return f'c{k-1}'
    if title:
        add(f'<mxCell id="ID" value="{html.escape(title)}" style="text;html=1;fontFamily={FONT};fontSize=28;fontStyle=1;fontColor=#C00000;align=center;verticalAlign=middle;" vertex="1" parent="1"><mxGeometry x="0" y="20" width="{W}" height="60" as="geometry"/></mxCell>')
    for cid, lab, x, y, w, h, col in CONT:
        add(f'<mxCell id="ID" value="{html.escape(lab)}" style="rounded=1;arcSize=3;whiteSpace=wrap;html=1;fillColor=#FAFAFA;strokeColor=#999999;dashed=1;verticalAlign=top;fontFamily={FONT};fontSize=20;fontStyle=1;spacingTop=8;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    ids = {}
    for nid, lab, x, y, w, h, kind, col in NODES:
        f, s = C[col]
        shape = {'cube': 'shape=cube;size=14;darkOpacity=0.08;darkOpacity2=0.2;', 'cyl': 'shape=cylinder3;boundedLbl=1;size=12;',
                 'doc': 'shape=document;boundedLbl=1;size=0.18;', 'box': 'rounded=1;arcSize=10;'}[kind]
        v = html.escape(lab).replace('\n', '&lt;br&gt;')
        ids[nid] = add(f'<mxCell id="ID" value="{v}" style="{shape}whiteSpace=wrap;html=1;fillColor={f};gradientColor=#FFFFFF;gradientDirection=north;strokeColor={s};strokeWidth=2;shadow=1;fontFamily={FONT};fontSize=20;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for e in edges:
        if scen: num, a, b, lab, col = e; text = f'{num} {lab}'; sw = 3
        else: a, b, lab = e; col = '#333333'; text = lab; sw = 2
        add(f'<mxCell id="ID" value="{html.escape(text)}" style="endArrow=block;endFill=1;html=1;strokeColor={col};strokeWidth={sw};fontFamily={FONT};fontSize=20;fontColor={col};labelBackgroundColor=#FFFFFF;fontStyle={1 if scen else 0};" edge="1" parent="1" source="{ids[a]}" target="{ids[b]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    xml = f'<mxfile host="app.diagrams.net"><diagram name="page"><mxGraphModel dx="{W}" dy="{H}" grid="1" gridSize="10" page="1" pageWidth="{W}" pageHeight="{H}"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'
    open(path, 'w', encoding='utf-8').write(xml)

# ---------------- SVG ----------------
def svg(path, edges, title=None, scen=False):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="AR PL UKai TW">',
         '<defs><filter id="sh" x="-10%" y="-10%" width="130%" height="140%"><feDropShadow dx="3" dy="4" stdDeviation="3" flood-opacity=".28"/></filter>']
    for col, (f, s) in C.items():
        o.append(f'<linearGradient id="g{col}" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{f}"/><stop offset="1" stop-color="#FFFFFF"/></linearGradient>')
    o.append('</defs><rect width="100%" height="100%" fill="#fff"/>')
    if title: o.append(f'<text x="{W/2}" y="62" font-size="28" font-weight="bold" fill="#C00000" text-anchor="middle">{html.escape(title)}</text>')
    for cid, lab, x, y, w, h, col in CONT:
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#FAFAFA" stroke="#999" stroke-dasharray="6 4"/>')
        o.append(f'<text x="{x+w/2}" y="{y+34}" font-size="20" font-weight="bold" text-anchor="middle">{html.escape(lab)}</text>')
    for nid, lab, x, y, w, h, kind, col in NODES:
        f, s = C[col]; g = f'url(#g{col})'
        if kind == 'cube':
            d = 14
            o.append(f'<g filter="url(#sh)"><path d="M{x} {y+d} L{x+d} {y} L{x+w} {y} L{x+w-d} {y+d}Z" fill="{f}" stroke="{s}" stroke-width="2" style="filter:brightness(.95)"/>'
                     f'<path d="M{x+w-d} {y+d} L{x+w} {y} L{x+w} {y+h-d} L{x+w-d} {y+h}Z" fill="{s}" fill-opacity=".45" stroke="{s}" stroke-width="2"/>'
                     f'<rect x="{x}" y="{y+d}" width="{w-d}" height="{h-d}" fill="{g}" stroke="{s}" stroke-width="2"/></g>')
            tx, ty = x + (w - d) / 2, y + d + (h - d) / 2
        elif kind == 'cyl':
            r = 12
            o.append(f'<g filter="url(#sh)"><path d="M{x} {y+r} L{x} {y+h-r} A{w/2} {r} 0 0 0 {x+w} {y+h-r} L{x+w} {y+r}" fill="{g}" stroke="{s}" stroke-width="2"/>'
                     f'<ellipse cx="{x+w/2}" cy="{y+r}" rx="{w/2}" ry="{r}" fill="{f}" stroke="{s}" stroke-width="2"/></g>')
            tx, ty = x + w / 2, y + h / 2 + r / 2
        elif kind == 'doc':
            o.append(f'<path filter="url(#sh)" d="M{x} {y} H{x+w} V{y+h*0.86} Q{x+w*0.75} {y+h*0.66} {x+w/2} {y+h*0.86} T{x} {y+h*0.86}Z" fill="{g}" stroke="{s}" stroke-width="2"/>')
            tx, ty = x + w / 2, y + h * 0.42
        else:
            o.append(f'<rect filter="url(#sh)" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{g}" stroke="{s}" stroke-width="2"/>')
            tx, ty = x + w / 2, y + h / 2
        lines = lab.split('\n')
        for i, ln in enumerate(lines):
            o.append(f'<text x="{tx}" y="{ty + (i - (len(lines)-1)/2) * 26 + 7}" font-size="20" text-anchor="middle">{html.escape(ln)}</text>')
    for e in edges:
        if scen: num, a, b, lab, col = e; text = f'{num} {lab}'; sw = 3
        else: a, b, lab = e; col = '#333333'; text = lab; sw = 2
        A, B = N[a], N[b]
        x1, y1 = clip(A, *center(B)); x2, y2 = clip(B, *center(A))
        ang = math.atan2(y2 - y1, x2 - x1); L = 14
        o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2 - L*0.8*math.cos(ang):.1f}" y2="{y2 - L*0.8*math.sin(ang):.1f}" stroke="{col}" stroke-width="{sw}"/>')
        p = [(x2, y2), (x2 - L * math.cos(ang - .4), y2 - L * math.sin(ang - .4)), (x2 - L * math.cos(ang + .4), y2 - L * math.sin(ang + .4))]
        o.append(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in p)}" fill="{col}"/>')
        if text:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            tw = len(text) * 20 * 0.78 + 12
            o.append(f'<rect x="{mx - tw/2:.1f}" y="{my - 15:.1f}" width="{tw:.1f}" height="30" rx="4" fill="#fff" fill-opacity=".92"/>')
            o.append(f'<text x="{mx:.1f}" y="{my + 7:.1f}" font-size="20" text-anchor="middle" fill="{col}" font-weight="{"bold" if scen else "normal"}">{html.escape(text)}</text>')
    o.append('</svg>')
    open(path, 'w', encoding='utf-8').write('\n'.join(o))

out = sys.argv[1]
drawio(f'{out}/台北轉運站APP_系統架構圖.drawio', ARCH_EDGES)
drawio(f'{out}/台北轉運站APP_運作腳本圖.drawio', SCEN, title='台北轉運站 APP 運作腳本圖：A 查班次訂位／B 執行付款交易／C 班次異動通知', scen=True)
svg(f'{out}/arch.svg', ARCH_EDGES)
svg(f'{out}/scen.svg', SCEN, title='台北轉運站 APP 運作腳本圖：A 查班次訂位／B 執行付款交易／C 班次異動通知', scen=True)
print('ok')

"""立體圖示（以 draw.io 內建 cube、cylinder3、矩形組合）"""
from dio import D
R, B, G, K = '#e11d1d', '#1d64c8', '#15803d', '#000000'

def server(d, cx, cy, fill='#3f4a57'):
    d.cube(cx - 24, cy - 34, 48, 68, fill, d=10)
    for i in range(3): d.rect(cx - 10, cy - 18 + i * 13, 30, 5, '#9aa5b1', 'none', 0)

def dbicon(d, cx, cy, fill='#3f5f80'):
    d.cyl(cx - 30, cy - 32, 60, 64, fill, size=18)
    d.rect(cx - 30, cy + 2, 60, 3, '#9fb3c8', 'none', 0)

def svc(d, cx, top, title, sub, icon='server', w=210, h=150):
    d.rect(cx - w / 2, top, w, h, '#fff2cc', '#333333', 1.5, 6)
    d.text(cx - w / 2, top + 6, w, 30, title, 20, bold=True)
    (server if icon == 'server' else dbicon)(d, cx, top + 78)
    d.text(cx - w / 2, top + h - 34, w, 30, sub, 20, '#333333')

def controller(d, cx, cy, label):
    d.cube(cx - 90, cy - 26, 180, 52, '#e5e7eb', d=16)
    for i in range(5): d.rect(cx - 64 + i * 18, cy, 11, 14, '#6b7280', 'none', 0)
    d.rect(cx + 40, cy + 2, 30, 8, '#22c55e', 'none', 0)
    d.text(cx - 110, cy + 30, 220, 30, label, 20, bold=True)

def camera(d, cx, top):
    d.cube(cx - 44, top, 88, 52, '#6b7280', d=12)
    d.ellipse(cx - 6, top + 18, 30, 30, '#d1d5db', '#1f2937', 2); d.ellipse(cx + 3, top + 27, 12, 12, '#111827', '#111827', 1)
    d.rect(cx - 4, top + 52, 12, 34, '#4b5563', 'none', 0); d.cube(cx - 26, top + 84, 56, 14, '#374151', d=6)

def gate(d, cx, top):
    d.cube(cx - 60, top + 4, 36, 94, '#374151', d=10)
    for i in range(6): d.rect(cx - 24 + i * 18, top + 24, 18, 13, '#ef4444' if i % 2 == 0 else '#ffffff', '#991b1b', 1)

def reader(d, cx, top):
    d.cube(cx - 32, top - 6, 64, 104, '#1f2937', d=12)
    d.rect(cx - 16, top + 14, 38, 26, '#7dd3fc', '#0c4a6e', 1); d.rect(cx - 16, top + 50, 38, 12, '#f59e0b', 'none', 0)
    d.rect(cx - 16, top + 70, 38, 16, '#4b5563', 'none', 0)

def vending(d, cx, top):
    d.cube(cx - 62, top, 124, 178, '#dc2626', d=16)
    d.rect(cx - 40, top + 30, 66, 104, '#e0f2fe', '#7f1d1d', 1.2)
    cs = ['#16a34a', '#2563eb', '#f59e0b']
    for r in range(3):
        for c in range(3): d.rect(cx - 34 + c * 21, top + 37 + r * 32, 15, 24, cs[c], 'none', 0, 2)
    d.rect(cx + 32, top + 34, 18, 14, '#111111', 'none', 0); d.rect(cx + 34, top + 56, 14, 24, '#fbbf24', 'none', 0)
    d.rect(cx - 40, top + 146, 66, 18, '#111111', 'none', 0)

def monitor(d, cx, top):
    d.cube(cx - 56, top, 96, 66, '#334155', d=10); d.rect(cx - 36, top + 18, 70, 40, '#bfdbfe', 'none', 0)
    d.rect(cx - 6, top + 66, 12, 16, '#334155', 'none', 0); d.cube(cx - 30, top + 80, 60, 12, '#334155', d=5)
    d.cube(cx + 46, top + 14, 30, 52, '#334155', d=6); d.rect(cx + 54, top + 24, 18, 36, '#bfdbfe', 'none', 0)

def tool(d, cx, top):
    d.cube(cx - 66, top, 132, 112, '#e5e7eb', d=16)
    d.rect(cx - 40, top + 30, 36, 50, '#cbd5e1', '#334155', 1.2); d.rect(cx + 8, top + 30, 36, 50, '#cbd5e1', '#334155', 1.2)
    d.rect(cx - 40, top + 88, 84, 8, '#334155', 'none', 0)

def purifier(d, cx, top):
    d.cyl(cx - 46, top, 40, 112, '#86efac', size=14, stroke='#065f46'); d.cyl(cx + 6, top, 40, 112, '#86efac', size=14, stroke='#065f46')
    d.rect(cx - 6, top + 30, 12, 6, '#065f46', 'none', 0); d.rect(cx - 6, top + 78, 12, 6, '#065f46', 'none', 0)

def fuelcell(d, cx, top):
    d.cube(cx - 60, top + 14, 120, 90, '#bfdbfe', d=16, stroke='#1e3a8a')
    for i in range(7): d.rect(cx - 36 + i * 12, top + 40, 3, 56, '#1e3a8a', 'none', 0)

def mes(d, cx, cy):
    server(d, cx - 10, cy, '#1e3a8a'); d.cyl(cx + 6, cy + 2, 36, 34, '#2563eb', size=10)

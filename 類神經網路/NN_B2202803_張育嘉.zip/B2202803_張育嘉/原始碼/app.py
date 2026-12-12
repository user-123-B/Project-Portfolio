"""PerceptEdge 感知機產線品檢分類系統 — tkinter 圖形介面
類神經網路期末報告｜資工系 4B 張育嘉 B2202803

只使用 Python 標準函式庫（tkinter 畫圖與介面），感知機訓練寫在 perceptron.py。
執行：python app.py
"""
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

import perceptron as PE

BASE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE, 'DataSet')
GROUPS = {
    '基本題': ['perceptron1.txt', 'perceptron2.txt', '2Ccircle1.txt', '2Circle1.txt', '2CloseS.txt', '2CloseS2.txt',
             '2CloseS3.txt', '2cring.txt', '2CS.txt', '2Hcircle1.txt', '2ring.txt', '5CloseS1.txt', 'xor.txt'],
    '加分：三維': ['perceptron3.txt', 'C3D.TXT'],
    '加分：多維／多類別': ['2Circle2.txt', 'perceptron4.txt', 'IRIS.TXT', '4satellite-6.txt', '8OX.TXT', 'C10D.TXT', 'wine.txt'],
}
ALL = [n for g in GROUPS.values() for n in g]
GROUP_OF = {n: g for g, v in GROUPS.items() for n in v}
COLORS = ['#2563eb', '#dc2626', '#16a34a', '#d97706', '#7c3aed', '#0891b2', '#db2777', '#4b5563']
NAVY, GRID, AXIS, INK, MUTE = '#0f2a44', '#e5e7eb', '#9ca3af', '#111827', '#6b7280'
pct = lambda v: '—' if v is None or v != v else f'{v * 100:.2f}%'


def tint(hex_color, f):
    """把顏色和白色混合，f=0 原色、f=1 白色"""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return '#%02x%02x%02x' % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def nice_ticks(lo, hi, n=5):
    span = hi - lo or 1
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    t = math.ceil(lo / step) * step
    out = []
    while t <= hi + 1e-9:
        out.append(round(t, 10))
        t += step
    return out


def fmt_num(v):
    return f'{v:.0f}' if abs(v) >= 100 or float(v).is_integer() else f'{v:.2f}'.rstrip('0').rstrip('.')


# ====================================================================== 繪圖元件
class Panel:
    """畫布上的一個座標區（左下原點），負責座標轉換與座標軸"""

    def __init__(self, cv, x, y, w, h, bounds, title='', xlabel='x₁', ylabel='x₂'):
        self.cv, self.x, self.y, self.w, self.h = cv, x, y, w, h
        self.x0, self.x1, self.y0, self.y1 = bounds
        self.title, self.xlabel, self.ylabel = title, xlabel, ylabel

    def px(self, a, b):
        return (self.x + (a - self.x0) / (self.x1 - self.x0) * self.w,
                self.y + self.h - (b - self.y0) / (self.y1 - self.y0) * self.h)

    def frame(self, font, small):
        cv = self.cv
        cv.create_rectangle(self.x, self.y, self.x + self.w, self.y + self.h, fill='white', outline='')
        for t in nice_ticks(self.x0, self.x1):
            X, _ = self.px(t, self.y0)
            cv.create_line(X, self.y, X, self.y + self.h, fill=GRID)
            cv.create_text(X, self.y + self.h + 4, text=fmt_num(t), anchor='n', font=small, fill=MUTE)
        for t in nice_ticks(self.y0, self.y1):
            _, Y = self.px(self.x0, t)
            cv.create_line(self.x, Y, self.x + self.w, Y, fill=GRID)
            cv.create_text(self.x - 4, Y, text=fmt_num(t), anchor='e', font=small, fill=MUTE)
        cv.create_text(self.x + self.w / 2, self.y + self.h + 20, text=self.xlabel, anchor='n', font=small, fill=INK)
        cv.create_text(self.x - 34, self.y + self.h / 2, text=self.ylabel, angle=90, font=small, fill=INK)
        cv.create_text(self.x + self.w / 2, self.y - 8, text=self.title, anchor='s', font=font, fill=INK)

    def border(self):
        self.cv.create_rectangle(self.x, self.y, self.x + self.w, self.y + self.h, outline=AXIS)

    def clip_line(self, a, c):
        """a1·x1 + a2·x2 = c 與座標框的交點"""
        pts = []
        if abs(a[1]) > 1e-12:
            for xv in (self.x0, self.x1):
                yv = (c - a[0] * xv) / a[1]
                if self.y0 <= yv <= self.y1:
                    pts.append((xv, yv))
        if abs(a[0]) > 1e-12:
            for yv in (self.y0, self.y1):
                xv = (c - a[1] * yv) / a[0]
                if self.x0 <= xv <= self.x1:
                    pts.append((xv, yv))
        return pts[:2] if len(pts) >= 2 else None


def marker(cv, X, Y, color, kind, r=4.2, wrong=False):
    if kind == 'tri':
        cv.create_polygon(X, Y - r * 1.25, X - r * 1.1, Y + r * 0.8, X + r * 1.1, Y + r * 0.8, fill=color, outline='white')
    else:
        cv.create_oval(X - r, Y - r, X + r, Y + r, fill=color, outline='white')
    if wrong:
        R = r + 4
        cv.create_oval(X - R, Y - R, X + R, Y + R, outline=INK, width=1.6)


class View3D:
    """簡單的三維投影：資料縮放到 [-1, 1] 立方體，繞 z 軸（方位角）與 x 軸（仰角）旋轉"""

    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi
        self.yaw, self.pitch = math.radians(-35), math.radians(18)

    def norm(self, p):
        return [2 * (p[j] - self.lo[j]) / ((self.hi[j] - self.lo[j]) or 1) - 1 for j in range(3)]

    def rot(self, u):
        cy, sy, cp, sp = math.cos(self.yaw), math.sin(self.yaw), math.cos(self.pitch), math.sin(self.pitch)
        x, y, z = u
        x, y = x * cy - y * sy, x * sy + y * cy             # 方位角
        y, z = y * cp - z * sp, y * sp + z * cp             # 仰角（y 為深度方向）
        return x, y, z

    def proj(self, u, cx, cy, s):
        x, d, z = self.rot(u)
        k = 3.4 / (3.4 + d)                                 # 輕微透視
        return cx + x * s * k, cy - z * s * k, d

    def plane_poly(self, a, c):
        """平面 a·x = c 與立方體的交集多邊形（正規化座標）"""
        half = [((self.hi[j] - self.lo[j]) or 1) / 2 for j in range(3)]
        mid = [(self.hi[j] + self.lo[j]) / 2 for j in range(3)]
        b = [a[j] * half[j] for j in range(3)]
        cc = c - sum(a[j] * mid[j] for j in range(3))
        pts = []
        for ax in range(3):
            o = [j for j in range(3) if j != ax]
            for u in (-1, 1):
                for v in (-1, 1):
                    if abs(b[ax]) < 1e-12:
                        continue
                    p = [0, 0, 0]
                    p[o[0]], p[o[1]] = u, v
                    p[ax] = (cc - b[o[0]] * u - b[o[1]] * v) / b[ax]
                    if -1 - 1e-9 <= p[ax] <= 1 + 1e-9:
                        pts.append(p)
        if len(pts) < 3:
            return None
        cen = [sum(p[j] for p in pts) / len(pts) for j in range(3)]
        n = b
        ref = [1, 0, 0] if abs(n[0]) < 0.9 * math.sqrt(sum(t * t for t in n)) else [0, 1, 0]
        e1 = [n[1] * ref[2] - n[2] * ref[1], n[2] * ref[0] - n[0] * ref[2], n[0] * ref[1] - n[1] * ref[0]]
        e2 = [n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]]
        ang = lambda p: math.atan2(sum((p[j] - cen[j]) * e2[j] for j in range(3)), sum((p[j] - cen[j]) * e1[j] for j in range(3)))
        return sorted(pts, key=ang)


# ====================================================================== 主程式
class App(tk.Tk):
    def __init__(self, opts):
        super().__init__()
        self.opts = opts
        self.title('PerceptEdge 感知機產線品檢分類系統')
        self.geometry('1440x900+0+0')
        self.minsize(1100, 700)
        if sys.platform == 'win32' and (self.winfo_screenwidth() < 1460 or self.winfo_screenheight() < 980):
            try:
                self.state('zoomed')                          # 螢幕較小（如筆電 125% 縮放）時直接最大化
            except tk.TclError:
                pass
        self.configure(bg='#f3f4f6')
        fams = set(tkfont.families())
        fam = next((f for f in ('Microsoft JhengHei UI', 'Microsoft JhengHei', 'Noto Sans CJK TC', 'Noto Sans TC') if f in fams), 'TkDefaultFont')
        self.f = tkfont.Font(family=fam, size=10)
        self.fs = tkfont.Font(family=fam, size=9)
        self.fb = tkfont.Font(family=fam, size=10, weight='bold')
        self.fh = tkfont.Font(family=fam, size=15, weight='bold')
        self.fbig = tkfont.Font(family=fam, size=17, weight='bold')
        mono = next((f for f in ('Consolas', 'DejaVu Sans Mono') if f in fams), 'TkFixedFont')
        self.fm = tkfont.Font(family=mono, size=9)
        self.option_add('*Font', self.f)
        st = ttk.Style(self)
        st.theme_use('clam')
        st.configure('.', font=self.f, background='#f3f4f6')
        st.configure('TNotebook.Tab', padding=(16, 6), font=self.fb)
        st.configure('Accent.TButton', font=self.fb, foreground='white', background='#2563eb')
        st.map('Accent.TButton', background=[('active', '#1d4ed8'), ('disabled', '#93c5fd')])
        st.configure('Card.TFrame', background='white')
        st.configure('Card.TLabel', background='white')
        st.configure('TLabelframe', background='#f3f4f6')
        st.configure('TLabelframe.Label', font=self.fb, background='#f3f4f6')

        head = tk.Frame(self, bg=NAVY, height=54)
        head.pack(fill='x')
        tk.Label(head, text='PerceptEdge', font=self.fh, fg='white', bg=NAVY).pack(side='left', padx=(16, 8), pady=8)
        tk.Label(head, text='感知機產線品檢分類系統', font=self.fb, fg='white', bg=NAVY).pack(side='left')
        tk.Label(head, text='類神經網路期末報告｜資工系 4B 張育嘉 B2202803', font=self.fs, fg='#9fb3c8', bg=NAVY).pack(side='right', padx=16)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill='both', expand=True, padx=8, pady=6)
        self.tab1, self.tab2 = ttk.Frame(self.nb), ttk.Frame(self.nb)
        self.nb.add(self.tab1, text='訓練與視覺化')
        self.nb.add(self.tab2, text='數字辨識')

        self.ds, self.model, self.view3d, self.drag = None, None, None, None
        self.q = queue.Queue()
        self.build_train_tab()
        self.build_digit_tab()
        self.load_dataset(opts.get('ds', '2CloseS3.txt'))

    # ------------------------------------------------------------------ 訓練分頁
    def build_train_tab(self):
        L = ttk.Frame(self.tab1, width=250)
        L.pack(side='left', fill='y', padx=(4, 6), pady=4)
        L.pack_propagate(False)
        R = ttk.Frame(self.tab1, width=380)
        R.pack(side='right', fill='y', padx=(6, 4), pady=4)
        R.pack_propagate(False)
        C = ttk.Frame(self.tab1)
        C.pack(side='left', fill='both', expand=True, pady=4)

        g = ttk.LabelFrame(L, text='資料集', padding=8)
        g.pack(fill='x')
        self.v_ds = tk.StringVar()
        self.cb = ttk.Combobox(g, textvariable=self.v_ds, state='readonly', height=24,
                               values=[f'{n}（{GROUP_OF[n]}）' for n in ALL])
        self.cb.pack(fill='x')
        self.cb.bind('<<ComboboxSelected>>', lambda e: self.load_dataset(ALL[self.cb.current()]))
        ttk.Button(g, text='開啟其他資料檔…', command=self.open_file).pack(fill='x', pady=(6, 0))
        self.lb_info = ttk.Label(g, text='', wraplength=220, justify='left', font=self.fs)
        self.lb_info.pack(fill='x', pady=(6, 0))

        p = ttk.LabelFrame(L, text='訓練參數', padding=8)
        p.pack(fill='x', pady=8)
        o = self.opts
        self.v_lr = tk.StringVar(value=str(o.get('lr', 0.1)))
        self.v_ep = tk.StringVar(value=str(o.get('ep', 1000)))
        self.v_acc = tk.StringVar(value=str(o.get('acc', 100)))
        self.v_seed = tk.StringVar(value=str(o.get('seed', 1)))
        rows = [('學習率 η', self.v_lr), ('收斂條件：最大訓練回合', self.v_ep),
                ('收斂條件：訓練辨識率 ≥（%）', self.v_acc), ('隨機種子', self.v_seed)]
        for lab, var in rows:
            ttk.Label(p, text=lab).pack(anchor='w')
            ttk.Entry(p, textvariable=var).pack(fill='x', pady=(1, 6))
        self.v_algo = tk.StringVar(value=o.get('algo', 'std'))
        f = ttk.Frame(p)
        f.pack(fill='x')
        ttk.Radiobutton(f, text='標準感知機', value='std', variable=self.v_algo).pack(side='left')
        ttk.Radiobutton(f, text='Pocket', value='pocket', variable=self.v_algo).pack(side='left', padx=8)
        self.v_norm = tk.BooleanVar(value=bool(o.get('norm', 0)))
        ttk.Checkbutton(p, text='Z-score 正規化', variable=self.v_norm).pack(anchor='w', pady=(6, 0))
        for v in (self.v_seed,):
            v.trace_add('write', lambda *a: self.update_info())
        self.bt_train = ttk.Button(L, text='開始訓練', style='Accent.TButton', command=self.start_train)
        self.bt_train.pack(fill='x', ipady=4)
        self.pb = ttk.Progressbar(L, mode='determinate')
        self.pb.pack(fill='x', pady=(6, 0))
        self.lb_prog = ttk.Label(L, text='', font=self.fs)
        self.lb_prog.pack(anchor='w')
        ttk.Button(L, text='匯出模型（C 標頭檔 .h）', command=self.export_header).pack(fill='x', pady=(10, 0))
        ttk.Label(L, text='● 訓練資料　▲ 測試資料\n◯ 黑框：分類錯誤\n底色：感知機劃分的決策區域\n三維圖可用滑鼠拖曳旋轉',
                  font=self.fs, foreground=MUTE, justify='left').pack(anchor='w', pady=(12, 0))

        # 中間：資料圖、回放滑桿、訓練曲線
        self.cv = tk.Canvas(C, bg='#f9fafb', height=440, highlightthickness=0)
        self.cv.pack(fill='x')
        self.cv.bind('<ButtonPress-1>', self.on_press)
        self.cv.bind('<B1-Motion>', self.on_drag)
        rp = ttk.Frame(C)
        rp.pack(fill='x', pady=(4, 0))
        ttk.Label(rp, text='訓練過程回放').pack(side='left')
        self.v_rp = tk.IntVar(value=0)
        self.sc = ttk.Scale(rp, from_=0, to=0, orient='horizontal', command=self.on_replay)
        self.sc.pack(side='left', fill='x', expand=True, padx=8)
        self.lb_rp = ttk.Label(rp, text='', width=18)
        self.lb_rp.pack(side='left')
        self.v_plane = tk.IntVar(value=-1)
        self.fr_plane = ttk.Frame(C)
        self.cv2 = tk.Canvas(C, bg='#f9fafb', height=250, highlightthickness=0)
        self.cv2.pack(fill='both', expand=True, pady=(4, 0))
        self.cv.bind('<Configure>', lambda e: self.redraw())
        self.cv2.bind('<Configure>', lambda e: self.draw_curve())

        # 右側：結果
        cards = ttk.Frame(R)
        cards.pack(fill='x')
        self.m = {}
        for i, (k, lab) in enumerate([('tr', '訓練辨識率'), ('te', '測試辨識率'), ('ep', '訓練回合')]):
            fr = ttk.Frame(cards, style='Card.TFrame', padding=(8, 6))
            fr.grid(row=0, column=i, sticky='nsew', padx=2)
            cards.columnconfigure(i, weight=1)
            ttk.Label(fr, text=lab, style='Card.TLabel', font=self.fs, foreground=MUTE).pack(anchor='w')
            self.m[k] = ttk.Label(fr, text='—', style='Card.TLabel', font=self.fbig)
            self.m[k].pack(anchor='w')
        self.lb_status = tk.Label(R, text='在左側設定參數後按「開始訓練」。', font=self.fs, bg='#f3f4f6', fg=MUTE,
                                  justify='left', anchor='w', wraplength=370)
        self.lb_status.pack(fill='x', pady=(8, 4))
        tf = ttk.Frame(R)
        tf.pack(fill='both', expand=True)
        self.txt = tk.Text(tf, font=self.fm, wrap='none', relief='flat', bg='white', padx=8, pady=6)
        ys = ttk.Scrollbar(tf, orient='vertical', command=self.txt.yview)
        xs = ttk.Scrollbar(tf, orient='horizontal', command=self.txt.xview)
        self.txt.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side='right', fill='y')
        xs.pack(side='bottom', fill='x')
        self.txt.pack(fill='both', expand=True)
        self.txt.tag_configure('h', font=self.fb, foreground=NAVY, spacing1=6, spacing3=2)
        self.txt.tag_configure('ok', foreground='#16a34a', font=self.fb)
        self.txt.tag_configure('bad', foreground='#dc2626', font=self.fb)

    # ------------------------------------------------------------------ 資料
    def load_dataset(self, name, path=None):
        try:
            self.ds = PE.load(path or os.path.join(DATA_DIR, name), name)
        except Exception as e:
            messagebox.showerror('讀檔失敗', str(e))
            return
        if name in ALL:
            self.cb.current(ALL.index(name))
        else:
            self.v_ds.set(name)
        self.model, self.view3d = None, None
        if self.ds.d == 3:
            self.view3d = View3D([min(r[j] for r in self.ds.X) for j in range(3)], [max(r[j] for r in self.ds.X) for j in range(3)])
        self.pca = PE.pca2(self.ds.X) if self.ds.d >= 4 else None
        self.update_info()
        self.build_plane_selector()
        self.show_results()
        self.sc.configure(to=0)
        self.redraw()
        self.draw_curve()

    def open_file(self):
        p = filedialog.askopenfilename(title='選擇資料檔', filetypes=[('文字檔', '*.txt *.TXT *.csv'), ('全部檔案', '*.*')])
        if p:
            self.load_dataset(os.path.basename(p), p)

    def split(self):
        try:
            seed = int(self.v_seed.get())
        except ValueError:
            seed = 1
        return PE.split(self.ds, PE.Rng(seed))

    def update_info(self):
        if not self.ds:
            return
        ds = self.ds
        tr, te = self.split()
        cnt = '、'.join(f'{PE.fmt_cls(c)}：{ds.y.count(k)}' for k, c in enumerate(ds.classes))
        self.lb_info.configure(text=f'{ds.name}\n筆數 {ds.n}｜維度 {ds.d}｜類別 {len(ds.classes)}\n各類筆數：{cnt}\n'
                                    f'訓練 {len(tr)} 筆／測試 {len(te)} 筆' + ('\n（≤4 筆，全部當訓練）' if ds.n <= 4 else ''))

    def build_plane_selector(self):
        for w in self.fr_plane.winfo_children():
            w.destroy()
        self.fr_plane.pack_forget()
        if self.ds.d == 3 and len(self.ds.classes) > 2:
            ttk.Label(self.fr_plane, text='顯示分類平面：').pack(side='left')
            ttk.Radiobutton(self.fr_plane, text='全部', value=-1, variable=self.v_plane, command=self.redraw).pack(side='left')
            for k, c in enumerate(self.ds.classes):
                ttk.Radiobutton(self.fr_plane, text=f'類別 {PE.fmt_cls(c)}', value=k, variable=self.v_plane,
                                command=self.redraw).pack(side='left', padx=4)
            self.fr_plane.pack(fill='x', before=self.cv2)
            self.v_plane.set(self.opts.get('plane', -1))

    # ------------------------------------------------------------------ 訓練（背景執行緒，介面不會卡住）
    def start_train(self):
        try:
            lr, ep, acc = float(self.v_lr.get()), int(self.v_ep.get()), float(self.v_acc.get())
            seed = int(self.v_seed.get())
            assert lr > 0 and ep > 0 and 0 < acc <= 100
        except Exception:
            messagebox.showwarning('參數錯誤', '學習率需大於 0，最大回合為正整數，辨識率介於 0～100。')
            return
        ds, algo, norm = self.ds, self.v_algo.get(), self.v_norm.get()
        tr, te = PE.split(ds, PE.Rng(seed))
        st_ = PE.stats(ds.X, tr, ds.d, norm)
        XA = [PE.augment(x, st_) for x in ds.X]
        self.bt_train.state(['disabled'])
        self.pb.configure(value=0, maximum=ep)

        def work():
            t0 = time.perf_counter()
            m = PE.train([XA[i] for i in tr], [ds.y[i] for i in tr], len(ds.classes), lr, ep, acc / 100, algo,
                         PE.Rng(seed * 7919), progress=lambda e, n: self.q.put(('p', e, n)))
            m['ms'] = (time.perf_counter() - t0) * 1000
            m.update(st=st_, XA=XA, tr=tr, te=te, algo=algo, lr=lr, max_epoch=ep, ds=ds,
                     train_acc=PE.accuracy(m['W'], [XA[i] for i in tr], [ds.y[i] for i in tr]),
                     test_acc=PE.accuracy(m['W'], [XA[i] for i in te], [ds.y[i] for i in te]))
            self.q.put(('done', m))

        threading.Thread(target=work, daemon=True).start()
        self.after(50, self.poll)

    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg[0] == 'p':
                    self.pb.configure(value=msg[1])
                    self.lb_prog.configure(text=f'訓練中… 第 {msg[1]} / {msg[2]} 回合')
                else:
                    self.finish(msg[1])
                    return
        except queue.Empty:
            pass
        self.after(50, self.poll)

    def finish(self, m):
        self.bt_train.state(['!disabled'])
        self.pb.configure(value=self.pb['maximum'])
        self.lb_prog.configure(text=f"完成，共 {m['epochs']} 回合，{m['ms']:.0f} ms")
        if m['ds'] is not self.ds:
            return
        self.model = m
        n = len(m['snaps']) - 1
        self.sc.configure(to=n)
        self.sc.set(n)
        self.show_results()
        self.redraw()
        self.draw_curve()
        if 'on_done' in self.opts:
            self.opts.pop('on_done')(self)

    def current_W(self):
        if not self.model:
            return None, '—'
        snaps = self.model['snaps']
        k = min(int(round(float(self.sc.get()))), len(snaps) - 1)
        return (self.model['W'] if k == len(snaps) - 1 else snaps[k]['W']), \
            f"第 {snaps[k]['epoch']} 回合" + ('（最終）' if k == len(snaps) - 1 else '')

    def on_replay(self, _=None):
        if self.model:
            self.redraw()

    # ------------------------------------------------------------------ 結果文字
    def show_results(self):
        t, m, ds = self.txt, self.model, self.ds
        t.configure(state='normal')
        t.delete('1.0', 'end')
        if not m:
            for k in self.m:
                self.m[k].configure(text='—')
            self.lb_status.configure(text='在左側設定參數後按「開始訓練」。', fg=MUTE)
            t.configure(state='disabled')
            return
        K = len(ds.classes)
        self.m['tr'].configure(text=pct(m['train_acc']))
        self.m['te'].configure(text=pct(m['test_acc']) if m['te'] else '無測試')
        self.m['ep'].configure(text=str(m['epochs']))
        algo = ('Pocket 感知機' if m['algo'] == 'pocket' else '標準感知機') + (f'（One-vs-Rest × {K}）' if K > 2 else '')
        self.lb_status.configure(text=f"{algo}｜η = {m['lr']:g}｜最大 {m['max_epoch']} 回合｜"
                                      + ('已收斂' if m['converged'] else '達最大回合') + f"｜共修正 {m['updates']} 次",
                                 fg='#16a34a' if m['converged'] else '#dc2626')
        t.insert('end', '鍵結值（x₀ = −1）\n', 'h')
        cols = ['w0(θ)'] + [f'w{j + 1}' for j in range(ds.d)]
        names = ['w'] if len(m['W']) == 1 else [f'類{PE.fmt_cls(c)}' for c in ds.classes]
        t.insert('end', ' ' * 5 + ''.join(f'{c:>8}' for c in cols) + '\n')
        for nm, w in zip(names, m['W']):
            t.insert('end', f'{nm:<5}' + ''.join(f'{v:>8.3f}' for v in w) + '\n')
        if ds.d <= 3:
            t.insert('end', '分類邊界（原始座標）\n', 'h')
            for k, w in enumerate(m['W']):
                a, c = PE.boundary(w, m['st'])
                terms = ''.join((' + ' if v >= 0 else ' − ') * (j > 0) + ('−' if v < 0 and j == 0 else '') + f'{abs(v):.3f}x{j + 1}'
                                for j, v in enumerate(a))
                t.insert('end', ('' if len(m['W']) == 1 else f'類 {PE.fmt_cls(ds.classes[k])}：') + f'{terms} = {c:.3f}\n')
        t.insert('end', '混淆矩陣（列＝實際、欄＝預測）\n', 'h')
        idx = m['tr'] + m['te']
        cm = PE.confusion(m['W'], [m['XA'][i] for i in idx], [ds.y[i] for i in idx], K)
        lab = [PE.fmt_cls(c) for c in ds.classes]
        t.insert('end', ' ' * 6 + ''.join(f'{x:>6}' for x in lab) + '\n')
        for x, row in zip(lab, cm):
            t.insert('end', f'{x:>5} ' + ''.join(f'{v:>6}' for v in row) + '\n')
        t.insert('end', '訓練資訊\n', 'h')
        t.insert('end', f"初始鍵結值：[-0.5, 0.5] 均勻亂數\n正規化：{'Z-score' if any(s != 1 for s in m['st'][1]) else '無'}\n"
                        f"訓練時間：{m['ms']:.0f} ms\n")
        if m['algo'] == 'pocket':
            t.insert('end', f"Pocket 最佳：第 {m['pocket_epoch']} 回合，{pct(m['pocket_acc'])}\n")
        t.configure(state='disabled')

    # ------------------------------------------------------------------ 資料圖
    def redraw(self):
        cv = self.cv
        cv.delete('all')
        if not self.ds:
            return
        W, label = self.current_W()
        self.lb_rp.configure(text=label)
        ds = self.ds
        tr, te = (self.model['tr'], self.model['te']) if self.model else self.split()
        pred = [PE.predict_aug(W, x) for x in self.model['XA']] if W else None
        cw, ch = max(cv.winfo_width(), 760), max(cv.winfo_height(), 440)
        gap, top, bot, left = 70, 58, 48, 56
        pw = (cw - left - gap - 16) / 2
        for col, (idx, kind, name) in enumerate([(tr, 'dot', '訓練資料'), (te, 'tri', '測試資料')]):
            x = left + col * (pw + gap)
            title = self.sub_title(name, idx, pred)
            if ds.d == 3:
                self.draw_3d(x, top, pw, ch - top - 20, idx, kind, W, pred, title)
            else:
                self.draw_2d(x, top, pw, ch - top - bot, idx, kind, W, pred, title)
        # 圖例
        lx = left
        for k, c in enumerate(ds.classes):
            cv.create_oval(lx, 9, lx + 10, 19, fill=COLORS[k % 8], outline='')
            t = f'類別 {PE.fmt_cls(c)}'
            cv.create_text(lx + 14, 14, text=t, anchor='w', font=self.fs)
            lx += 30 + self.fs.measure(t)
        if W and ds.d == 2:
            cv.create_line(lx, 14, lx + 22, 14, fill=INK if len(W) == 1 else MUTE, width=2, dash=() if len(W) == 1 else (5, 3))
            cv.create_text(lx + 26, 14, text='分類直線', anchor='w', font=self.fs)
            lx += 40 + self.fs.measure('分類直線')
        if W and ds.d == 3:
            cv.create_rectangle(lx, 8, lx + 18, 20, fill='#d1d5db', outline=MUTE)
            cv.create_text(lx + 24, 14, text='分類平面（拖曳旋轉）', anchor='w', font=self.fs)
        if ds.d >= 4:
            cv.create_text(cw - 16, 14, text=f'{ds.d} 維資料以 PCA 投影至兩個主成分顯示（顏色為實際類別）', anchor='e', font=self.fs, fill=MUTE)

    def sub_title(self, t, idx, pred):
        if not idx:
            return f'{t}（無資料）'
        if not pred:
            return f'{t}　{len(idx)} 筆'
        return f'{t}　{len(idx)} 筆｜辨識率 {100 * sum(pred[i] == self.ds.y[i] for i in idx) / len(idx):.2f}%'

    def bounds2d(self, pts):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        px_, py_ = (max(xs) - min(xs) or 1) * 0.08, (max(ys) - min(ys) or 1) * 0.08
        return min(xs) - px_, max(xs) + px_, min(ys) - py_, max(ys) + py_

    def draw_2d(self, x, y, w, h, idx, kind, W, pred, title):
        ds, cv = self.ds, self.cv
        if ds.d == 2:
            pts, xl, yl = ds.X, 'x₁', 'x₂'
        else:
            pts, ratio = self.pca
            xl, yl = f'PC1（{ratio[0] * 100:.1f}%）', f'PC2（{ratio[1] * 100:.1f}%）'
        P = Panel(cv, x, y, w, h, self.bounds2d(pts), title, xl, yl)
        P.frame(self.fb, self.fs)
        if W and ds.d == 2:                                   # 決策區域底色
            n, st_ = 64, self.model['st']
            cwid, chgt = w / n, h / n
            for i in range(n):
                for j in range(n):
                    a = P.x0 + (i + 0.5) / n * (P.x1 - P.x0)
                    b = P.y1 - (j + 0.5) / n * (P.y1 - P.y0)
                    k = PE.predict_aug(W, PE.augment([a, b], st_))
                    cv.create_rectangle(x + i * cwid, y + j * chgt, x + (i + 1) * cwid + 0.6, y + (j + 1) * chgt + 0.6,
                                        fill=tint(COLORS[k % 8], 0.88), outline='')
            for k, wv in enumerate(W):
                a, c = PE.boundary(wv, st_)
                seg = P.clip_line(a, c)
                if seg:
                    (X1, Y1), (X2, Y2) = P.px(*seg[0]), P.px(*seg[1])
                    if len(W) == 1:
                        cv.create_line(X1, Y1, X2, Y2, fill=INK, width=2.2)
                    else:
                        cv.create_line(X1, Y1, X2, Y2, fill=COLORS[k % 8], width=2, dash=(6, 3))
        for i in idx:
            X, Y = P.px(pts[i][0], pts[i][1])
            marker(cv, X, Y, COLORS[ds.y[i] % 8], kind, wrong=bool(pred) and pred[i] != ds.y[i])
        P.border()

    def draw_3d(self, x, y, w, h, idx, kind, W, pred, title):
        cv, ds, V = self.cv, self.ds, self.view3d
        cv.create_rectangle(x, y, x + w, y + h, fill='white', outline=AXIS)
        cv.create_text(x + w / 2, y - 8, text=title, anchor='s', font=self.fb)
        cx, cy, s = x + w / 2, y + h / 2 - 6, min(w, h) * 0.27
        P = lambda u: V.proj(u, cx, cy, s)
        corners = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        edges = [(p, q) for p in corners for q in corners if p < q and sum(abs(p[t] - q[t]) for t in range(3)) == 2]
        for p, q in edges:
            (X1, Y1, _), (X2, Y2, _) = P(p), P(q)
            cv.create_line(X1, Y1, X2, Y2, fill=GRID)
        def axes():
            for j, lab in enumerate(['x₁', 'x₂', 'x₃']):        # 座標軸
                o = [-1, -1, -1]
                e = o[:]
                e[j] = 1.25
                (X1, Y1, _), (X2, Y2, _) = P(o), P(e)
                cv.create_line(X1, Y1, X2, Y2, fill=MUTE, arrow='last', width=1.4)
                cv.create_text(X2, Y2, text=lab, anchor='s', font=self.fs)
                for tv in (-1, 1):
                    q = [-1, -1, -1]
                    q[j] = tv
                    Xq, Yq, _ = P(q)
                    real = V.lo[j] + (tv + 1) / 2 * (V.hi[j] - V.lo[j])
                    if tv == 1:
                        cv.create_text(Xq, Yq + 2, text=fmt_num(real), anchor='n', font=self.fs, fill=MUTE)

        items = []
        if W:
            sel = self.v_plane.get()
            for k, wv in enumerate(W):
                if len(W) > 1 and sel >= 0 and sel != k:
                    continue
                a, c = PE.boundary(wv, self.model['st'])
                poly = V.plane_poly(a, c)
                if poly:
                    pp = [P(u) for u in poly]
                    color = '#6b7280' if len(W) == 1 else COLORS[k % 8]
                    items.append((sum(t[2] for t in pp) / len(pp), 'plane', pp, color))
        for i in idx:
            X, Y, d = P(V.norm(ds.X[i]))
            items.append((d, 'pt', (X, Y), i))
        items.sort(key=lambda t: (t[1] == 'pt', -t[0]))        # 先畫平面，再由遠到近畫資料點
        planes = [t for t in items if t[1] == 'plane']
        for d, typ, a, b in planes:                           # 淺色填滿（遠的先畫）
            cv.create_polygon([v for t in a for v in t[:2]], fill=tint(b, 0.86), outline='')
        for d, typ, a, b in planes:                           # 外框全部畫在填色之上，重疊時仍看得到
            cv.create_polygon([v for t in a for v in t[:2]], fill='', outline=b, width=1.6)
        axes()
        for d, typ, a, b in items:
            if typ == 'plane':
                continue
            else:
                marker(cv, a[0], a[1], COLORS[ds.y[b] % 8], kind, r=4.6, wrong=bool(pred) and pred[b] != ds.y[b])

    def on_press(self, e):
        self.drag = (e.x, e.y)

    def on_drag(self, e):
        if self.view3d and self.drag:
            dx, dy = e.x - self.drag[0], e.y - self.drag[1]
            self.view3d.yaw -= dx * 0.01
            self.view3d.pitch = max(-1.4, min(1.4, self.view3d.pitch + dy * 0.01))
            self.drag = (e.x, e.y)
            self.redraw()

    # ------------------------------------------------------------------ 訓練曲線
    def draw_curve(self):
        cv = self.cv2
        cv.delete('all')
        cw, ch = max(cv.winfo_width(), 760), max(cv.winfo_height(), 240)
        x, y, w, h = 60, 30, cw - 130, ch - 68
        if not self.model:
            cv.create_text(cw / 2, ch / 2, text='訓練後顯示訓練辨識率與每回合修正次數', font=self.f, fill=MUTE)
            return
        H = self.model['history']
        E = max(1, H[-1]['epoch'])
        umax = max(1, max(t['updates'] for t in H))
        P = Panel(cv, x, y, w, h, (0, E, 0, 105), '', '訓練回合（epoch）', '訓練辨識率 %')
        P.frame(self.fb, self.fs)
        cv.create_text(x + w, 12, text=f"訓練過程：共 {self.model['epochs']} 回合", anchor='e', font=self.fb)
        for t in nice_ticks(0, umax, 4):                     # 右軸：修正次數
            Y = y + h - t / umax * h * 0.95
            cv.create_text(x + w + 6, Y, text=fmt_num(t), anchor='w', font=self.fs, fill='#d97706')
        cv.create_text(x + w + 44, y + h / 2, text='修正次數', angle=90, font=self.fs, fill='#d97706')
        step = max(1, len(H) // 900)
        sub = H[::step] + ([H[-1]] if (len(H) - 1) % step else [])
        cv.create_line(*[v for t in sub for v in (P.px(t['epoch'], 0)[0], y + h - t['updates'] / umax * h * 0.95)],
                       fill='#d97706', width=1) if len(sub) > 1 else None
        cv.create_line(*[v for t in sub for v in P.px(t['epoch'], t['acc'] * 100)], fill='#2563eb', width=2) if len(sub) > 1 else None
        if self.model['algo'] == 'pocket' and self.model['pocket_epoch']:
            X, Y = P.px(self.model['pocket_epoch'], self.model['pocket_acc'] * 100)
            cv.create_oval(X - 5, Y - 5, X + 5, Y + 5, fill='#16a34a', outline='white')
        P.border()
        lx = x
        for color, lab in [('#2563eb', '訓練辨識率 %'), ('#d97706', '每回合修正次數')] + \
                ([('#16a34a', 'Pocket 最佳')] if self.model['algo'] == 'pocket' else []):
            cv.create_line(lx, 12, lx + 20, 12, fill=color, width=3)
            cv.create_text(lx + 24, 12, text=lab, anchor='w', font=self.fs)
            lx += 40 + self.fs.measure(lab)

    # ------------------------------------------------------------------ 匯出
    def export_header(self):
        m = self.model
        if not m:
            messagebox.showinfo('尚未訓練', '請先訓練模型。')
            return
        p = filedialog.asksaveasfilename(defaultextension='.h', initialfile='perceptron_model.h', filetypes=[('C 標頭檔', '*.h')])
        if p:
            info = f"訓練辨識率 {pct(m['train_acc'])}｜測試辨識率 {pct(m['test_acc'])}｜η={m['lr']:g}｜回合 {m['epochs']}"
            with open(p, 'w', encoding='utf-8') as f:
                f.write(PE.header_text(self.ds, m['W'], m['st'], info))
            messagebox.showinfo('已匯出', p)

    # ------------------------------------------------------------------ 數字辨識分頁
    def build_digit_tab(self):
        self.dds = PE.load(os.path.join(DATA_DIR, 'Number.txt'))
        self.dst = PE.stats(self.dds.X, [], self.dds.d, False)
        XA = [PE.augment(x, self.dst) for x in self.dds.X]
        self.dm = PE.train(XA, self.dds.y, len(self.dds.classes), 0.1, 500, 1, 'std', PE.Rng(2026))
        self.dacc = PE.accuracy(self.dm['W'], XA, self.dds.y)
        self.cells = [int(v) for v in self.dds.X[self.opts.get('digit', 2)]]

        L = ttk.Frame(self.tab2, padding=12)
        L.pack(side='left', fill='y')
        ttk.Label(L, text='自訂測試圖樣（5×5，點擊格子切換）', font=self.fb).pack(anchor='w')
        self.gcv = tk.Canvas(L, width=330, height=330, bg='white', highlightthickness=1, highlightbackground=AXIS)
        self.gcv.pack(pady=8)
        self.gcv.bind('<Button-1>', self.on_cell)
        b = ttk.Frame(L)
        b.pack(fill='x')
        ttk.Label(b, text='範本：').pack(side='left')
        for k, c in enumerate(self.dds.classes):
            ttk.Button(b, text=PE.fmt_cls(c), width=4, command=lambda k=k: self.set_cells(self.dds.X[k])).pack(side='left', padx=2)
        b2 = ttk.Frame(L)
        b2.pack(fill='x', pady=6)
        self.v_flip = tk.StringVar(value='2')
        ttk.Button(b2, text='隨機翻轉', command=self.flip).pack(side='left')
        ttk.Spinbox(b2, from_=1, to=12, width=4, textvariable=self.v_flip).pack(side='left', padx=4)
        ttk.Label(b2, text='格').pack(side='left')
        ttk.Button(b2, text='清除', command=lambda: self.set_cells([0] * 25)).pack(side='left', padx=(12, 2))
        ttk.Button(b2, text='反相', command=lambda: self.set_cells([1 - v for v in self.cells])).pack(side='left', padx=2)
        ttk.Label(L, text=f"訓練資料：Number.txt（數字 0～3，各 1 筆 25 維）\n"
                          f"4 個 One-vs-Rest 感知機，η = 0.1，{self.dm['epochs']} 回合收斂，訓練辨識率 {pct(self.dacc)}",
                  font=self.fs, foreground=MUTE, justify='left').pack(anchor='w', pady=(10, 0))

        R = ttk.Frame(self.tab2, padding=12)
        R.pack(side='left', fill='both', expand=True)
        self.lb_digit = ttk.Label(R, text='', font=self.fh)
        self.lb_digit.pack(anchor='w')
        self.lb_dsub = ttk.Label(R, text='', font=self.fs, foreground=MUTE)
        self.lb_dsub.pack(anchor='w')
        self.scv = tk.Canvas(R, height=190, bg='#f9fafb', highlightthickness=0)
        self.scv.pack(fill='x', pady=6)
        ttk.Label(R, text='各感知機的 25 個鍵結值（紅＝正權重、藍＝負權重）', font=self.fb).pack(anchor='w', pady=(6, 0))
        self.hcv = tk.Canvas(R, height=190, bg='#f9fafb', highlightthickness=0)
        self.hcv.pack(fill='x', pady=4)
        nt = ttk.Frame(R)
        nt.pack(fill='x', pady=(8, 0))
        ttk.Button(nt, text='雜訊容忍度測試（每種翻轉格數 300 次）', command=self.noise_test).pack(side='left')
        self.ncv = tk.Canvas(R, height=150, bg='#f9fafb', highlightthickness=0)
        self.ncv.pack(fill='x', pady=4)
        self.scv.bind('<Configure>', lambda e: self.draw_digit())
        self.draw_digit()

    def set_cells(self, cells):
        self.cells = [int(v) for v in cells]
        self.draw_digit()

    def flip(self, n=None, seed=None):
        try:
            n = n or int(self.v_flip.get())
        except ValueError:
            n = 2
        rng = PE.Rng(seed if seed is not None else int(time.time() * 1000) & 0xFFFFFFFF)
        for i in PE.shuffle(list(range(25)), rng)[:n]:
            self.cells[i] ^= 1
        self.draw_digit()

    def on_cell(self, e):
        c, r = int((e.x - 5) // 64), int((e.y - 5) // 64)
        if 0 <= r < 5 and 0 <= c < 5:
            self.cells[r * 5 + c] ^= 1
            self.draw_digit()

    def digit_scores(self, cells):
        return [PE.dot(w, PE.augment(cells, self.dst)) for w in self.dm['W']]

    def draw_digit(self):
        g = self.gcv
        g.delete('all')
        for i, v in enumerate(self.cells):
            r, c = divmod(i, 5)
            g.create_rectangle(5 + c * 64, 5 + r * 64, 5 + c * 64 + 60, 5 + r * 64 + 60,
                               fill=NAVY if v else '#f3f4f6', outline='#d1d5db')
        sc = self.digit_scores(self.cells)
        best = sc.index(max(sc))
        pos = [PE.fmt_cls(self.dds.classes[k]) for k, v in enumerate(sc) if v >= 0]
        self.lb_digit.configure(text=f'辨識結果：數字 {PE.fmt_cls(self.dds.classes[best])}')
        self.lb_dsub.configure(text=f"輸出 ≥ 0 的感知機：{'、'.join(pos) if pos else '無'}"
                                    + ('（只有一個，判斷明確）' if len(pos) == 1 else '（取 wᵀx 最大者）'))
        cv = self.scv
        cv.delete('all')
        cw = max(cv.winfo_width(), 600)
        mx = max(1e-9, max(abs(v) for v in sc))
        x0, bw = 150, (cw - 260) * 0.9
        cv.create_text(10, 12, text='各感知機輸出 v = wᵀx', anchor='w', font=self.fb)
        cv.create_line(x0 + bw / 2, 26, x0 + bw / 2, 30 + 38 * len(sc), fill=AXIS)
        for k, v in enumerate(sc):
            yy = 34 + k * 38
            cv.create_text(x0 - 10, yy + 12, text=f'數字 {PE.fmt_cls(self.dds.classes[k])}', anchor='e', font=self.f)
            L = v / mx * bw / 2
            col = COLORS[k % 8] if k == best else tint(COLORS[k % 8], 0.55)
            cv.create_rectangle(x0 + bw / 2, yy, x0 + bw / 2 + L, yy + 24, fill=col, outline='')
            cv.create_text(x0 + bw + 24, yy + 12, text=f'{v:+.2f}', anchor='w', font=self.f,
                           fill=INK if k == best else MUTE)
        h = self.hcv
        h.delete('all')
        wmax = max(abs(v) for w in self.dm['W'] for v in w[1:]) or 1
        for k, w in enumerate(self.dm['W']):
            ox = 20 + k * 170
            h.create_text(ox + 70, 10, text=f'數字 {PE.fmt_cls(self.dds.classes[k])}', font=self.fs)
            for i in range(25):
                r, c = divmod(i, 5)
                v = w[i + 1] / wmax
                col = tint('#dc2626', 1 - v) if v >= 0 else tint('#2563eb', 1 + v)
                h.create_rectangle(ox + c * 28, 22 + r * 28, ox + c * 28 + 27, 22 + r * 28 + 27, fill=col, outline='white')

    def noise_test(self):
        res = []
        rng = PE.Rng(99)
        for n in range(9):
            ok = tot = 0
            for t in range(300):
                k = t % len(self.dds.classes)
                cells = [int(v) for v in self.dds.X[k]]
                for i in PE.shuffle(list(range(25)), rng)[:n]:
                    cells[i] ^= 1
                sc = self.digit_scores(cells)
                ok += sc.index(max(sc)) == k
                tot += 1
            res.append(ok / tot)
        cv = self.ncv
        cv.delete('all')
        cw = max(cv.winfo_width(), 600)
        P = Panel(cv, 60, 22, cw - 100, 92, (-0.5, 8.5, 0, 100), '', '翻轉格數', '辨識率 %')
        P.frame(self.fb, self.fs)
        for n, v in enumerate(res):
            X0, Y0 = P.px(n - 0.32, 0)
            X1, Y1 = P.px(n + 0.32, v * 100)
            cv.create_rectangle(X0, Y1, X1, Y0, fill='#2563eb', outline='')
            cv.create_text((X0 + X1) / 2, Y1 - 2, text=f'{v * 100:.0f}%', anchor='s', font=self.fs)
        P.border()
        self.noise = res


def parse_args(argv):
    """命令列參數（報告截圖用），例：--ds IRIS.TXT --algo pocket --norm 1"""
    o, i = {}, 0
    conv = {'lr': float, 'ep': int, 'acc': float, 'seed': int, 'norm': int, 'replay': int, 'digit': int, 'dnoise': int,
            'dseed': int, 'plane': int, 'yaw': float, 'pitch': float}
    while i < len(argv):
        k = argv[i].lstrip('-')
        if i + 1 < len(argv):
            o[k] = conv.get(k, str)(argv[i + 1])
        i += 2
    return o


if __name__ == '__main__':
    App(parse_args(sys.argv[1:])).mainloop()

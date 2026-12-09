import os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIG = os.path.join(ROOT, 'figures')
os.makedirs(FIG, exist_ok=True)
matplotlib.rcParams['font.sans-serif'] = ['Microsoft JhengHei', 'Noto Sans CJK TC', 'PingFang TC', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
def save(fig, name):
    p = os.path.join(FIG, name); fig.savefig(p, dpi=150, bbox_inches='tight'); print('已輸出', os.path.relpath(p, ROOT))

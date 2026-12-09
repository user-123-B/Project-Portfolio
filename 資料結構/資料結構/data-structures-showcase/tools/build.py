import sys, importlib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
mod, out = sys.argv[1], sys.argv[2]
m = importlib.import_module(mod)
for fn, name, title in [('arch', 'architecture', '系統架構圖'), ('scenario', 'scenario', '運作腳本圖')]:
    d = getattr(m, fn)()
    open(f'{out}/{name}.drawio', 'w', encoding='utf-8').write(d.drawio(title))
    open(f'{out}/{name}.svg', 'w', encoding='utf-8').write(d.svg())
print('ok')

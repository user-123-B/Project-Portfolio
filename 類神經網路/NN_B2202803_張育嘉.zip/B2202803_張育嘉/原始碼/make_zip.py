"""產生繳交用壓縮檔 學號_姓名.zip（程式碼＋執行檔＋書面報告），並檢查是否超過 50 MB"""
import os
import zipfile

SRC = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SRC)
NAME = os.path.basename(BASE)                       # B2202803_張育嘉
OUT = os.path.join(BASE, NAME + '.zip')
SKIP_DIRS = {'build', 'dist', '__pycache__', '.git'}


def wanted(rel):
    parts = rel.replace('\\', '/').split('/')
    if any(p in SKIP_DIRS for p in parts):
        return False
    if rel.endswith(('.zip', '.spec', '.pyc')) or parts[-1].startswith('~$'):
        return False
    if parts[0].startswith('_') or parts[0].startswith('.'):
        return False
    return True


files = []
for root, dirs, fs in os.walk(BASE):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(('_', '.'))]
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), BASE)
        if wanted(rel):
            files.append(rel)
if 'PerceptEdge.exe' not in files:
    print('找不到 PerceptEdge.exe，請先執行 build_exe.bat')
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for rel in sorted(files):
        z.write(os.path.join(BASE, rel), os.path.join(NAME, rel))
mb = os.path.getsize(OUT) / 1024 / 1024
print(f'已產生 {OUT}')
print(f'共 {len(files)} 個檔案，{mb:.1f} MB' + ('（符合 50 MB 限制）' if mb <= 50 else '（超過 50 MB！）'))

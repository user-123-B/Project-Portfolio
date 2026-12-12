@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/3] 安裝 PyInstaller...
python -m pip install --upgrade pyinstaller
echo [2/3] 打包 PerceptEdge.exe（單一檔案，約 1 分鐘）...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PerceptEdge --add-data "DataSet;DataSet" --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module PIL --exclude-module streamlit --exclude-module plotly app.py || goto :err
copy /y dist\PerceptEdge.exe ..\PerceptEdge.exe >nul
rmdir /s /q build dist 2>nul
del /q PerceptEdge.spec 2>nul
echo [3/3] 產生繳交壓縮檔...
python make_zip.py
pause
goto :eof
:err
echo 打包失敗，請確認已安裝 Python 3（安裝時勾選 tcl/tk）。
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 需要 CMake 與 Visual Studio（或 MinGW）。建置後執行測試，再開啟互動程式。
cmake -S . -B build || goto :err
cmake --build build --config Release || goto :err
if exist build\Release\pet_tests.exe (build\Release\pet_tests.exe) else (build\pet_tests.exe)
if exist build\Release\virtual_pet.exe (build\Release\virtual_pet.exe) else (build\virtual_pet.exe)
goto :eof
:err
echo 建置失敗，請確認已安裝 CMake 與 C++ 編譯器。
pause

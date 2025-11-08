@echo off
chcp 65001 >nul
echo ============================================
echo Node.js版本管理器 - 打包脚本
echo ============================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.6+
    echo.
    echo 提示：可以从 https://www.python.org/downloads/ 下载安装Python
    pause
    exit /b 1
)

echo [0/3] 检查Python版本...
python --version

echo.
echo [1/3] 检查并安装PyInstaller...
REM 尝试使用 python -m pip（推荐方式，即使pip不在PATH也能工作）
python -m pip install pyinstaller>=6.0.0

if errorlevel 1 (
    echo.
    echo [错误] PyInstaller安装失败
    echo 提示：请确保pip已正确安装，或尝试手动运行: python -m pip install pyinstaller
    pause
    exit /b 1
)

echo.
echo [1.5/3] 清理旧文件...
REM 检查并关闭可能正在运行的进程
tasklist /FI "IMAGENAME eq nvm_manager.exe" 2>NUL | find /I /N "nvm_manager.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo 检测到 nvm_manager.exe 正在运行，正在关闭...
    taskkill /F /IM nvm_manager.exe >NUL 2>&1
    timeout /t 2 /nobreak >NUL
)

REM 删除旧的exe文件（如果存在）
if exist "dist\nvm_manager.exe" (
    echo 正在删除旧的 nvm_manager.exe...
    del /F /Q "dist\nvm_manager.exe" 2>NUL
    if errorlevel 1 (
        echo 警告：无法删除旧文件，请手动关闭 nvm_manager.exe 程序后重试
        echo 或者手动删除 dist\nvm_manager.exe 文件
    )
)

REM 清理构建目录
if exist "build" (
    rmdir /S /Q "build" 2>NUL
)

echo.
echo [2/3] 开始打包...
python -m PyInstaller nvm_manager.spec --clean --noconfirm

if errorlevel 1 (
    echo.
    echo [错误] 打包失败
    echo 提示：请检查错误信息，确保所有依赖已正确安装
    pause
    exit /b 1
)

echo.
echo [3/3] 打包完成！
echo.
echo 可执行文件位置: dist\nvm_manager.exe
echo.
echo 提示：可以将 dist\nvm_manager.exe 复制到任意位置使用
echo       不需要安装Python即可运行
echo.
pause


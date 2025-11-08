#!/bin/bash
# Node.js版本管理器 - 打包脚本 (Linux/Mac)

set -e

echo "============================================"
echo "Node.js版本管理器 - 打包脚本"
echo "============================================"
echo ""

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到Python3，请先安装Python 3.6+"
    exit 1
fi

echo "[0/3] 检查Python版本..."
python3 --version

echo ""
echo "[1/3] 检查并安装PyInstaller..."
# 使用 python3 -m pip（推荐方式，即使pip不在PATH也能工作）
python3 -m pip install pyinstaller>=6.0.0

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] PyInstaller安装失败"
    echo "提示：请确保pip已正确安装，或尝试手动运行: python3 -m pip install pyinstaller"
    exit 1
fi

echo ""
echo "[2/3] 开始打包..."
python3 -m PyInstaller nvm_manager.spec --clean --noconfirm

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] 打包失败"
    echo "提示：请检查错误信息，确保所有依赖已正确安装"
    exit 1
fi

echo ""
echo "[3/3] 打包完成！"
echo ""
echo "可执行文件位置: dist/nvm_manager"
echo ""
echo "提示：可以将 dist/nvm_manager 复制到任意位置使用"
echo "      不需要安装Python即可运行"
echo ""


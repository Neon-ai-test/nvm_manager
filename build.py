#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
打包脚本 - 用于将nvm_manager.py打包成独立可执行文件
支持跨平台打包（Windows/Linux/Mac）
"""

import subprocess
import sys
import os
import time
import platform

def check_python():
    """检查Python版本"""
    if sys.version_info < (3, 6):
        print("[错误] 需要Python 3.6或更高版本")
        sys.exit(1)
    print(f"✓ Python版本: {sys.version}")

def install_pyinstaller():
    """安装PyInstaller"""
    try:
        import PyInstaller
        print(f"✓ PyInstaller已安装: {PyInstaller.__version__}")
    except ImportError:
        print("[1/3] 正在安装PyInstaller...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "pyinstaller>=6.0.0"
        ])
        print("✓ PyInstaller安装完成")

def cleanup_old_files():
    """清理旧文件"""
    print("\n[1.5/3] 清理旧文件...")
    
    if platform.system() == 'Windows':
        exe_path = "dist\\nvm_manager.exe"
        exe_name = "nvm_manager.exe"
    else:
        exe_path = "dist/nvm_manager"
        exe_name = "nvm_manager"
    
    # 检查文件是否存在
    if os.path.exists(exe_path):
        print(f"发现旧文件: {exe_path}")
        
        # Windows下尝试关闭正在运行的进程
        if platform.system() == 'Windows':
            try:
                # 检查进程是否在运行
                result = subprocess.run(
                    ['tasklist', '/FI', f'IMAGENAME eq {exe_name}'],
                    capture_output=True,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
                )
                
                if exe_name in result.stdout:
                    print(f"检测到 {exe_name} 正在运行，正在关闭...")
                    try:
                        subprocess.run(
                            ['taskkill', '/F', '/IM', exe_name],
                            capture_output=True,
                            timeout=5,
                            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
                        )
                        time.sleep(2)  # 等待进程关闭
                        print("进程已关闭")
                    except Exception as e:
                        print(f"无法关闭进程: {e}")
                        print("请手动关闭 nvm_manager.exe 程序后重试")
            except Exception as e:
                print(f"检查进程时出错: {e}")
        
        # 尝试删除旧文件
        try:
            # 等待一小段时间确保文件未被锁定
            time.sleep(0.5)
            if os.path.exists(exe_path):
                os.remove(exe_path)
                print(f"已删除旧文件: {exe_path}")
        except PermissionError:
            print(f"\n❌ 无法删除旧文件: {exe_path}")
            print("错误：文件被占用或权限不足")
            print("\n解决方案：")
            print("1. 关闭所有正在运行的 nvm_manager.exe 程序")
            print("2. 关闭可能使用该文件的程序（如杀毒软件）")
            print("3. 手动删除 dist 目录中的旧文件")
            print("4. 然后重新运行打包脚本")
            sys.exit(1)
        except Exception as e:
            print(f"删除文件时出错: {e}")
    
    # 清理build目录
    build_dir = "build"
    if os.path.exists(build_dir):
        try:
            import shutil
            shutil.rmtree(build_dir)
            print(f"已清理构建目录: {build_dir}")
        except Exception as e:
            print(f"清理构建目录时出错: {e}")

def build_executable():
    """打包可执行文件"""
    print("\n[2/3] 开始打包...")
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "nvm_manager.spec",
        "--clean",
        "--noconfirm"
    ]
    
    try:
        subprocess.check_call(cmd)
        print("\n[3/3] ✓ 打包完成！")
        
        # 确定可执行文件路径
        if sys.platform == 'win32':
            exe_path = "dist\\nvm_manager.exe"
        else:
            exe_path = "dist/nvm_manager"
        
        if os.path.exists(exe_path):
            file_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
            print(f"\n可执行文件: {exe_path}")
            print(f"文件大小: {file_size:.2f} MB")
            print("\n提示：可以将此文件复制到任意位置使用")
            print("      不需要安装Python即可运行")
        else:
            print(f"\n警告：未找到预期文件 {exe_path}")
            
    except subprocess.CalledProcessError as e:
        print(f"\n[错误] 打包失败")
        print(f"返回码: {e.returncode}")
        print("\n可能的原因：")
        print("1. 文件被占用或权限不足")
        print("2. PyInstaller依赖缺失")
        print("3. 磁盘空间不足")
        print("\n解决方案：")
        print("1. 确保没有程序正在使用 nvm_manager.exe")
        print("2. 检查磁盘空间是否充足")
        print("3. 尝试以管理员权限运行此脚本")
        sys.exit(1)
    except PermissionError as e:
        print(f"\n❌ 权限错误: {e}")
        print("\n解决方案：")
        print("1. 以管理员权限运行此脚本")
        print("2. 关闭所有可能锁定文件的程序")
        sys.exit(1)

def main():
    """主函数"""
    print("=" * 50)
    print("Node.js版本管理器 - 打包脚本")
    print("=" * 50)
    print()
    
    check_python()
    install_pyinstaller()
    cleanup_old_files()
    build_executable()
    
    print("\n" + "=" * 50)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n打包已取消")
        sys.exit(1)
    except Exception as e:
        print(f"\n[错误] 发生异常: {e}")
        sys.exit(1)


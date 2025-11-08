#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Node.js版本管理工具
基于nvm命令实现版本查看和切换功能
"""

import subprocess
import sqlite3
import os
import sys
import re
import time
import threading
from datetime import datetime
from typing import List, Optional, Tuple

# 确保使用UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


class NodeVersionManager:
    """Node.js版本管理器"""
    
    def __init__(self, db_path: str = "node_versions.db"):
        """
        初始化版本管理器
        
        Args:
            db_path: SQLite数据库路径
        """
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化SQLite数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS node_installations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT NOT NULL UNIQUE,
                install_time TEXT NOT NULL,
                last_used_time TEXT,
                notes TEXT
            )
        """)
        conn.commit()
        conn.close()
    
    def run_nvm_command(self, command: str) -> Tuple[int, str]:
        """
        执行nvm命令
        
        Args:
            command: nvm命令（不含nvm前缀，例如: "list available"）
            
        Returns:
            (返回码, 输出内容)
        """
        try:
            if sys.platform == 'win32':
                # Windows下使用cmd执行nvm-windows命令
                # nvm-windows是批处理脚本，需要通过cmd执行
                full_command = f'nvm {command}'
                result = subprocess.run(
                    full_command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    errors='replace',
                    cwd=None
                )
            else:
                # Linux/Mac下使用bash执行nvm命令
                full_command = f'source ~/.nvm/nvm.sh && nvm {command}'
                result = subprocess.run(
                    full_command,
                    shell=True,
                    executable='/bin/bash',
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    errors='replace'
                )
            
            # 合并stdout和stderr，nvm-windows有时将输出写入stderr
            output = result.stdout.strip()
            stderr_text = result.stderr.strip() if result.stderr else ""
            
            # 如果stdout为空但stderr有内容，检查是否为实际输出
            if not output and stderr_text:
                # 判断stderr是否包含有效输出（版本号）而非错误信息
                if ('v' in stderr_text and 'error' not in stderr_text.lower()[:50]) or \
                   (not any(keyword in stderr_text.lower()[:100] for keyword in ['error', 'failed', 'cannot', 'not found'])):
                    output = stderr_text
            
            return result.returncode, output
        except Exception as e:
            return 1, f"执行nvm命令出错: {str(e)}"
    
    def list_available_versions(self) -> dict:
        """
        查看可安装的Node.js版本列表，按类别分组，包含是否已安装信息
        
        Returns:
            字典，包含四个类别：CURRENT, LTS, OLD STABLE, OLD UNSTABLE
            每个类别是一个版本字典列表，每个字典包含：
            - version: 版本号（带v前缀，例如: v24.11.0）
            - installed: 是否已安装
            - is_current: 是否是当前使用的版本
            显示所有查询到的版本，不限制数量
        """
        returncode, output = self.run_nvm_command("list available")
        
        if returncode != 0:
            print(f"❌ 获取版本列表失败: {output}")
            if output:
                print(f"提示：请确保nvm已正确安装并在PATH中")
            return {
                'CURRENT': [],
                'LTS': [],
                'OLD STABLE': [],
                'OLD UNSTABLE': []
            }
        
        if not output:
            print("❌ 未获取到版本列表数据")
            return {
                'CURRENT': [],
                'LTS': [],
                'OLD STABLE': [],
                'OLD UNSTABLE': []
            }
        
        # 获取已安装版本列表，用于标记
        installed_versions = self.list_installed_versions()
        installed_version_set = {item['version']: item for item in installed_versions}
        
        # nvm list available 输出是表格格式，包含多列（CURRENT, LTS, OLD STABLE, OLD UNSTABLE）
        # 表格格式：|    25.1.0    |   24.11.0    |   0.12.18    |   0.11.16    |
        version_pattern = r'\b(\d+)\.(\d+)\.(\d+)\b'
        
        # 初始化四个列表
        versions_by_type = {
            'CURRENT': [],
            'LTS': [],
            'OLD STABLE': [],
            'OLD UNSTABLE': []
        }
        
        # 解析表头，确定列顺序
        lines = output.split('\n')
        header_line = None
        header_start = False
        
        for i, line in enumerate(lines):
            line = line.strip()
            if 'CURRENT' in line and 'LTS' in line:
                header_line = line
                header_start = i
                break
        
        if not header_line:
            # 如果找不到表头，返回空
            return versions_by_type
        
        # 解析表头，确定列位置
        # 格式：|   CURRENT    |     LTS      |  OLD STABLE  | OLD UNSTABLE |
        columns = ['CURRENT', 'LTS', 'OLD STABLE', 'OLD UNSTABLE']
        column_positions = {}
        
        for col in columns:
            idx = header_line.find(col)
            if idx != -1:
                column_positions[col] = header_line.index(col)
        
        # 从分隔线之后开始解析数据行
        data_start = False
        for i in range(header_start + 1, len(lines)):
            line = lines[i].strip()
            
            if not line:
                continue
            
            # 跳过分隔线
            if '---' in line:
                data_start = True
                continue
            
            # 跳过提示信息行
            if 'partial list' in line.lower() or 'nodejs.org' in line.lower():
                continue
            
            if not data_start:
                continue
            
            # 解析表格行，按列提取版本号
            # 使用管道符分割列
            if '|' in line:
                parts = [p.strip() for p in line.split('|') if p.strip()]
                
                # 按列顺序提取版本
                for idx, col in enumerate(columns):
                    if idx < len(parts):
                        version_str = parts[idx].strip()
                        # 提取版本号
                        match = re.search(version_pattern, version_str)
                        if match:
                            version = f'v{match.group(1)}.{match.group(2)}.{match.group(3)}'
                            
                            # 检查是否已安装
                            is_installed = version in installed_version_set
                            is_current = False
                            if is_installed:
                                is_current = installed_version_set[version].get('current', False)
                            
                            # 创建版本信息字典
                            version_info = {
                                'version': version,
                                'installed': is_installed,
                                'is_current': is_current
                            }
                            
                            # 去重（按版本号）
                            existing_versions = [v['version'] for v in versions_by_type[col]]
                            if version not in existing_versions:
                                versions_by_type[col].append(version_info)
        
        # 不限制数量，返回所有查询到的版本
        return versions_by_type
    
    def list_installed_versions(self) -> List[dict]:
        """
        查看已安装的Node.js版本列表
        
        Returns:
            已安装版本列表，每个元素包含版本号（带v前缀）和当前使用标记
        """
        returncode, output = self.run_nvm_command("list")
        
        if returncode != 0:
            # 不打印错误，静默返回空列表
            return []
        
        if not output:
            return []
        
        installed = []
        current_version = None
        
        # nvm list 输出格式：版本号不带v前缀，例如 "    24.11.0" 或 "  * 22.21.1 (Currently using 64-bit executable)"
        # 匹配版本号格式：数字.数字.数字（不带v前缀）
        version_pattern = r'\b(\d+)\.(\d+)\.(\d+)\b'
        
        # 解析输出
        for line in output.split('\n'):
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是当前使用的版本（行首有*标记）
            is_current = line.startswith('*') or '*' in line or '(current)' in line.lower() or 'currently using' in line.lower()
            
            # 提取版本号（格式：数字.数字.数字）
            match = re.search(version_pattern, line)
            if match:
                # 添加v前缀以便后续使用
                version = f'v{match.group(1)}.{match.group(2)}.{match.group(3)}'
                installed.append({
                    'version': version,
                    'current': is_current
                })
                if is_current:
                    current_version = version
        
        return installed
    
    def save_installed_versions_to_db(self):
        """将已安装版本保存到数据库（自动初始化）"""
        installed = self.list_installed_versions()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 清空旧数据
        cursor.execute("DELETE FROM node_installations")
        
        # 保存新数据
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        for item in installed:
            version = item['version']
            # 如果当前使用，设置最后使用时间
            last_used = current_time if item['current'] else None
            
            cursor.execute("""
                INSERT INTO node_installations 
                (version, install_time, last_used_time) 
                VALUES (?, ?, ?)
            """, (version, current_time, last_used))
        
        conn.commit()
        conn.close()
        
        return len(installed)
    
    
    def install_version(self, version: str) -> bool:
        """
        安装指定版本的Node.js，使用系统控制台执行
        
        Args:
            version: 版本号（例如: v18.17.0）
            
        Returns:
            是否安装成功
        """
        print(f"📦 正在安装 Node.js {version}...")
        print("提示：正在打开系统控制台执行安装操作...")
        
        try:
            if sys.platform == 'win32':
                # Windows下使用cmd窗口执行，执行完后自动关闭
                # 使用start在新窗口中打开cmd，执行nvm命令，执行完后自动关闭
                process = subprocess.Popen(
                    f'start "安装 Node.js {version}" /wait cmd /c "nvm install {version}"',
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
            else:
                # Linux/Mac下使用终端执行
                full_command = f'source ~/.nvm/nvm.sh && nvm install {version}'
                process = subprocess.Popen(
                    full_command,
                    shell=True,
                    executable='/bin/bash',
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='replace'
                )
                # Linux/Mac下等待进程完成并读取输出
                output, _ = process.communicate()
                returncode = process.returncode
                
                if returncode == 0:
                    print(f"✅ 安装成功: {version}")
                    # 记录到数据库
                    conn = sqlite3.connect(self.db_path)
                    cursor = conn.cursor()
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute("""
                        INSERT OR REPLACE INTO node_installations 
                        (version, install_time, last_used_time) 
                        VALUES (?, ?, ?)
                    """, (version, current_time, current_time))
                    conn.commit()
                    conn.close()
                    return True
                else:
                    print(f"❌ 安装失败")
                    return False
            
            # Windows下等待进程完成
            returncode = process.wait()
            
            # 检查安装是否成功（通过查询已安装版本列表）
            time.sleep(1)  # 等待一下确保安装完成
            installed = self.list_installed_versions()
            install_success = any(item['version'] == version for item in installed)
            
            if install_success:
                print(f"✅ 安装成功: {version}")
                # 记录到数据库
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                    INSERT OR REPLACE INTO node_installations 
                    (version, install_time, last_used_time) 
                    VALUES (?, ?, ?)
                """, (version, current_time, current_time))
                conn.commit()
                conn.close()
                return True
            else:
                print(f"❌ 安装失败: {version}")
                print("提示：请检查控制台窗口中的错误信息")
                return False
                
        except Exception as e:
            print(f"\n❌ 安装过程中出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def uninstall_version(self, version: str, is_current: bool = False, skip_switch_prompt: bool = False) -> bool:
        """
        卸载指定版本的Node.js，使用系统控制台执行
        
        Args:
            version: 版本号（例如: v18.17.0）
            is_current: 是否是当前使用的版本
            skip_switch_prompt: 是否跳过切换版本提示（用于重新安装流程）
            
        Returns:
            是否卸载成功
        """
        if is_current:
            print(f"⚠️  正在卸载当前使用的版本: {version}")
        else:
            print(f"🗑️  正在卸载 Node.js {version}...")
        print("提示：正在打开系统控制台执行卸载操作...")
        
        try:
            if sys.platform == 'win32':
                # Windows下使用cmd窗口执行，执行完后自动关闭
                # 使用start在新窗口中打开cmd，执行nvm命令，执行完后自动关闭
                process = subprocess.Popen(
                    f'start "卸载 Node.js {version}" /wait cmd /c "nvm uninstall {version}"',
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
            else:
                # Linux/Mac下使用终端执行
                full_command = f'source ~/.nvm/nvm.sh && nvm uninstall {version}'
                process = subprocess.Popen(
                    full_command,
                    shell=True,
                    executable='/bin/bash',
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='replace'
                )
                # Linux/Mac下等待进程完成并读取输出
                output, _ = process.communicate()
                returncode = process.returncode
            
            # Windows下等待进程完成
            if sys.platform == 'win32':
                returncode = process.wait()
            
            # 等待一下确保卸载完成
            time.sleep(1)
            
            # 检查卸载是否成功（通过查询已安装版本列表）
            installed = self.list_installed_versions()
            uninstall_success = not any(item['version'] == version for item in installed)
            
            # 如果卸载成功
            if uninstall_success:
                print(f"✅ 卸载成功: {version}")
                
                # 从数据库中删除记录
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM node_installations WHERE version = ?", (version,))
                conn.commit()
                conn.close()
                
                # 检查是否还有其他已安装版本
                remaining = self.list_installed_versions()
                
                # 如果卸载的是当前版本，提示用户选择其他版本（除非跳过提示）
                if is_current and remaining and not skip_switch_prompt:
                    print(f"\n⚠️  已卸载当前使用的版本: {version}")
                    print("\n已安装的其他版本:")
                    for i, item in enumerate(remaining, 1):
                        current_mark = " ← 当前使用" if item['current'] else ""
                        print(f"  {i}. {item['version']}{current_mark}")
                    
                    # 提示用户切换版本
                    print("\n提示：建议切换到其他已安装的Node.js版本")
                    choice = input("是否现在切换版本？(y/n，默认n): ").strip().lower()
                    
                    if choice == 'y' or choice == 'yes':
                        if len(remaining) == 1:
                            # 只有一个版本，直接切换
                            target_version = remaining[0]['version']
                            print(f"\n正在切换到 {target_version}...")
                            self.use_version(target_version)
                        else:
                            # 多个版本，让用户选择
                            print("\n请选择要切换的版本:")
                            for i, item in enumerate(remaining, 1):
                                current_mark = " ← 当前使用" if item['current'] else ""
                                print(f"  {i}. {item['version']}{current_mark}")
                            
                            selection = input("\n请输入序号或版本号: ").strip()
                            
                            if selection.isdigit():
                                idx = int(selection) - 1
                                if 0 <= idx < len(remaining):
                                    target_version = remaining[idx]['version']
                                else:
                                    print("❌ 无效的序号")
                                    return True
                            else:
                                target_version = selection
                                if not target_version.startswith('v'):
                                    target_version = 'v' + target_version
                            
                            self.use_version(target_version)
                    else:
                        print("提示：可以随时通过选项3切换到其他已安装的版本")
                elif remaining:
                    # 卸载的不是当前版本，直接返回，不提示切换
                    if not skip_switch_prompt:
                        print(f"\n✅ 已卸载版本: {version}")
                else:
                    # 没有其他版本
                    if not skip_switch_prompt:
                        print(f"\n⚠️  当前已卸载的版本: {version}")
                        print("提示：系统中已经没有其他已安装的Node.js版本")
                        print("      如需使用Node.js，请先安装一个版本")
                
                return True
            else:
                # 卸载失败
                print(f"\n❌ 卸载失败: {version}")
                print("\n可能的原因：")
                print("1. 文件被占用（可能有程序正在使用Node.js）")
                print("2. 权限不足")
                print("3. 文件被锁定")
                
                print("\n解决方案：")
                print("1. 关闭所有正在使用Node.js的程序（如VS Code、终端、Node应用等）")
                print("2. 关闭可能占用Node.js文件的其他软件")
                print("3. 重启电脑后再次尝试卸载")
                print("4. 或者手动删除nvm安装目录中的版本文件夹")
                
                return False
                
        except Exception as e:
            print(f"\n❌ 卸载过程中出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def use_version(self, version: str) -> bool:
        """
        切换到指定版本的Node.js
        
        Args:
            version: 版本号（例如: v18.17.0）
            
        Returns:
            是否切换成功
        """
        print(f"🔄 正在切换到 Node.js {version}...")
        returncode, output = self.run_nvm_command(f"use {version}")
        
        if returncode == 0:
            print(f"✅ 切换成功: {version}")
            
            # 更新数据库中的最后使用时间
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE node_installations 
                SET last_used_time = ? 
                WHERE version = ?
            """, (current_time, version))
            conn.commit()
            conn.close()
            
            # 验证当前版本
            _, current = self.run_nvm_command("current")
            print(f"📌 当前版本: {current.strip()}")
            return True
        else:
            print(f"❌ 切换失败: {output}")
            return False
    
    def get_installation_history(self) -> List[dict]:
        """
        从数据库获取安装历史记录
        
        Returns:
            安装历史列表
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT version, install_time, last_used_time, notes
            FROM node_installations
            ORDER BY last_used_time DESC, install_time DESC
        """)
        
        records = []
        for row in cursor.fetchall():
            records.append({
                'version': row[0],
                'install_time': row[1],
                'last_used_time': row[2],
                'notes': row[3] or ''
            })
        
        conn.close()
        return records


def print_menu():
    """打印主菜单"""
    print("\n" + "="*50)
    print("Node.js 版本管理器")
    print("="*50)
    print("1. 查看可安装的版本列表")
    print("2. 安装指定版本")
    print("3. 切换到指定版本（一键切换）")
    print("4. 卸载指定版本（一键卸载）")
    print("5. 查看安装历史记录")
    print("6. 退出")
    print("="*50)


def main():
    """主函数"""
    manager = NodeVersionManager()
    
    # 启动时自动查询并保存已安装版本到数据库
    print("="*50)
    print("Node.js 版本管理器")
    print("="*50)
    print("\n🔍 正在查询已安装的Node.js版本...")
    
    installed_count = manager.save_installed_versions_to_db()
    if installed_count > 0:
        print(f"✅ 已找到 {installed_count} 个已安装的Node.js版本并保存到数据库")
    else:
        print("ℹ️  未发现已安装的Node.js版本")
        print("提示：可以通过选项1查看可安装版本，然后使用选项2进行安装")
    
    while True:
        print_menu()
        choice = input("\n请选择操作 (1-6): ").strip()
        
        if choice == '1':
            print("\n📋 正在获取可安装版本列表...")
            versions_by_type = manager.list_available_versions()
            
            has_versions = any(versions_by_type.values())
            if has_versions:
                print("\n" + "="*95)
                print("可安装版本列表（按类别分组）")
                print("="*95)
                
                # 获取最大行数
                max_rows = max(len(v) for v in versions_by_type.values()) if any(versions_by_type.values()) else 0
                
                if max_rows == 0:
                    print("未找到可用版本")
                    continue
                
                # 打印表头（格式类似nvm原始输出）
                print("\n|   CURRENT (开发版)   |     LTS (稳定版)      |  OLD STABLE (旧稳定版)  | OLD UNSTABLE (旧开发版) |")
                print("|" + "-"*23 + "|" + "-"*23 + "|" + "-"*23 + "|" + "-"*24 + "|")
                
                # 按行打印
                for i in range(max_rows):
                    current_item = versions_by_type['CURRENT'][i] if i < len(versions_by_type['CURRENT']) else None
                    lts_item = versions_by_type['LTS'][i] if i < len(versions_by_type['LTS']) else None
                    old_stable_item = versions_by_type['OLD STABLE'][i] if i < len(versions_by_type['OLD STABLE']) else None
                    old_unstable_item = versions_by_type['OLD UNSTABLE'][i] if i < len(versions_by_type['OLD UNSTABLE']) else None
                    
                    # 格式化输出，每列固定宽度（保持对齐），标注已安装
                    def format_cell(version_item, width):
                        if version_item:
                            # 移除v前缀用于显示，使其更简洁
                            display_version = version_item['version'][1:] if version_item['version'].startswith('v') else version_item['version']
                            
                            # 添加已安装标记
                            if version_item['installed']:
                                if version_item['is_current']:
                                    display_version += " (当前使用)"
                                else:
                                    display_version += " (已安装)"
                            
                            return f" {display_version:<{width-2}} "
                        else:
                            return " " * width
                    
                    current_str = format_cell(current_item, 23)
                    lts_str = format_cell(lts_item, 23)
                    old_stable_str = format_cell(old_stable_item, 23)
                    old_unstable_str = format_cell(old_unstable_item, 24)
                    
                    print(f"|{current_str}|{lts_str}|{old_stable_str}|{old_unstable_str}|")
                
                print("="*95)
                print("\n提示：安装时请使用完整版本号，例如：v25.1.0 或 25.1.0")
                print("提示：已安装的版本会标注(已安装)，当前使用的版本会标注(当前使用)")
            else:
                print("未找到可用版本")
                print("提示：请确保nvm已正确安装并在系统PATH中")
        
        elif choice == '2':
            version = input("\n请输入要安装的版本号 (例如: v18.17.0，输入0返回): ").strip()
            
            # 检查是否返回
            if version == '0':
                continue
            
            if version:
                if not version.startswith('v'):
                    version = 'v' + version
                
                # 检查版本是否已安装
                installed = manager.list_installed_versions()
                installed_version_info = None
                for item in installed:
                    if item['version'] == version:
                        installed_version_info = item
                        break
                
                if installed_version_info:
                    # 版本已安装
                    current_mark = "（当前使用）" if installed_version_info['current'] else ""
                    print(f"\n⚠️  该版本已安装: {version} {current_mark}")
                    print("提示：可以选择卸载后重新安装，或直接使用已安装的版本")
                    
                    choice_reinstall = input("是否卸载后重新安装？(y/n，默认n): ").strip().lower()
                    
                    if choice_reinstall == 'y' or choice_reinstall == 'yes':
                        # 卸载并重新安装
                        print(f"\n正在卸载 {version}...")
                        is_current = installed_version_info['current']
                        # 跳过切换版本提示，因为要重新安装
                        if manager.uninstall_version(version, is_current=is_current, skip_switch_prompt=True):
                            # 卸载成功后，重新安装
                            print(f"\n正在重新安装 {version}...")
                            if manager.install_version(version):
                                # 安装成功后，重新同步数据库
                                manager.save_installed_versions_to_db()
                                print(f"\n✅ 已成功卸载并重新安装: {version}")
                            else:
                                print(f"\n❌ 重新安装失败: {version}")
                        else:
                            # 卸载失败，不启动安装程序
                            print(f"\n❌ 卸载失败，无法重新安装: {version}")
                            print("\n提示：")
                            print("1. 请关闭所有正在使用Node.js的程序（如VS Code、终端、Node应用等）")
                            print("2. 关闭可能占用Node.js文件的其他软件（如杀毒软件、文件管理器等）")
                            print("3. 重启电脑后再次尝试卸载")
                            print("4. 或者手动删除nvm安装目录中的版本文件夹")
                            print("5. 卸载成功后再进行安装操作")
                    else:
                        print("已取消，继续使用已安装的版本")
                else:
                    # 版本未安装，直接安装
                    if manager.install_version(version):
                        # 安装成功后，重新同步数据库
                        manager.save_installed_versions_to_db()
            else:
                print("❌ 版本号不能为空")
        
        elif choice == '3':
            # 从数据库获取已安装版本列表
            installed = manager.list_installed_versions()
            if not installed:
                print("\n❌ 未安装任何版本，请先安装")
                print("提示：可以通过选项1查看可安装版本，然后使用选项2进行安装")
                continue
            
            print("\n已安装的版本:")
            for i, item in enumerate(installed, 1):
                current_mark = " ← 当前使用" if item['current'] else ""
                print(f"  {i}. {item['version']}{current_mark}")
            print("  0. 返回主菜单")
            
            selection = input("\n请选择要切换的版本 (输入序号或版本号，输入0返回): ").strip()
            
            # 检查是否返回
            if selection == '0':
                continue
            
            # 判断是序号还是版本号
            current_version = None
            if selection.isdigit():
                idx = int(selection) - 1
                if 0 <= idx < len(installed):
                    version = installed[idx]['version']
                    current_version = installed[idx]
                else:
                    print("❌ 无效的序号")
                    continue
            else:
                version = selection
                if not version.startswith('v'):
                    version = 'v' + version
                
                # 查找对应的版本信息
                for item in installed:
                    if item['version'] == version:
                        current_version = item
                        break
            
            # 检查是否选择的是当前使用的版本
            if current_version and current_version['current']:
                print(f"\nℹ️  当前已经使用的是 Node.js {version}，无需切换")
                continue
            
            if manager.use_version(version):
                # 切换成功后，重新同步数据库
                manager.save_installed_versions_to_db()
        
        elif choice == '4':
            # 卸载版本
            installed = manager.list_installed_versions()
            if not installed:
                print("\n❌ 未安装任何版本，无需卸载")
                continue
            
            print("\n已安装的版本:")
            for i, item in enumerate(installed, 1):
                current_mark = " ← 当前使用" if item['current'] else ""
                print(f"  {i}. {item['version']}{current_mark}")
            print("  0. 返回主菜单")
            
            selection = input("\n请选择要卸载的版本 (输入序号或版本号，输入0返回): ").strip()
            
            # 检查是否返回
            if selection == '0':
                continue
            
            # 判断是序号还是版本号
            selected_item = None
            if selection.isdigit():
                idx = int(selection) - 1
                if 0 <= idx < len(installed):
                    version = installed[idx]['version']
                    selected_item = installed[idx]
                else:
                    print("❌ 无效的序号")
                    continue
            else:
                version = selection
                if not version.startswith('v'):
                    version = 'v' + version
                
                # 查找对应的版本信息
                for item in installed:
                    if item['version'] == version:
                        selected_item = item
                        break
            
            if selected_item is None:
                print(f"❌ 未找到版本: {version}")
                continue
            
            # 检查是否是当前使用的版本
            is_current = selected_item['current']
            if is_current:
                print(f"\n⚠️  这是当前正在使用的版本: {version}")
                print("提示：卸载后系统将没有活动的Node.js版本")
            
            # 确认卸载
            confirm = input(f"\n⚠️  确认要卸载 Node.js {version} 吗？(y/n，默认n): ").strip().lower()
            if confirm == 'y' or confirm == 'yes':
                if manager.uninstall_version(version, is_current=is_current):
                    # 卸载成功后，重新同步数据库
                    manager.save_installed_versions_to_db()
            else:
                print("已取消卸载")
        
        elif choice == '5':
            print("\n📊 安装历史记录:")
            history = manager.get_installation_history()
            if history:
                for record in history:
                    print(f"\n  版本: {record['version']}")
                    print(f"  安装时间: {record['install_time']}")
                    print(f"  最后使用: {record['last_used_time'] or '从未使用'}")
                    if record['notes']:
                        print(f"  备注: {record['notes']}")
            else:
                print("  无历史记录")
        
        elif choice == '6':
            print("\n👋 再见！")
            break
        
        else:
            print("\n❌ 无效的选择，请重新输入")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 程序已中断，再见！")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        sys.exit(1)


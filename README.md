# Node.js 版本管理工具

> **⚠️ 重要提醒：本工具基于 nvm-windows 运行，使用前必须先安装 [nvm-windows](https://github.com/coreybutler/nvm-windows.git) 并重启电脑！**

基于 nvm 命令的 Node.js 版本管理 Python 脚本，提供简洁的命令行界面来管理 Node.js 版本。

## 功能特性

- ✅ 查看可安装的 Node.js 版本列表
- ✅ 查看已安装的 Node.js 版本
- ✅ 安装指定版本的 Node.js
- ✅ 一键切换 Node.js 版本
- ✅ SQLite 数据库记录安装和使用历史

## 使用前提

**重要：本项目基于 nvm-windows 运行，启动前必须安装 nvm-windows**

⚠️ **安装 nvm-windows 后必须重启电脑，然后才可以进行 Node.js 版本管理**

1. 下载并安装 nvm-windows:
   - 官方下载地址：`https://github.com/coreybutler/nvm-windows.git`
   - 下载最新版本的 `nvm-setup.zip` 并解压运行安装程序

2. 安装完成后必须重启电脑，确保环境变量生效

3. 重启后验证安装是否成功:
   ```bash
   nvm version
   ```

**注意：**
- Windows 用户必须使用 nvm-windows，而非 Linux/Mac 版本的 nvm
- nvm-windows 是一个完全独立的项目，与 Linux/Mac 版本的 nvm 不同
- 安装 nvm-windows 前建议卸载任何已安装的 Node.js 版本，避免冲突

## 安装

### 方式一：直接运行Python脚本

1. 确保已安装 Python 3.6+
2. **确保已安装 nvm-windows 并重启电脑**（见上方"使用前提"部分）
3. 克隆或下载此项目

```bash
# 无需安装额外依赖（仅使用Python标准库）
python nvm_manager.py
```

### 方式二：打包成独立可执行文件（推荐）

**打包后无需安装Python即可运行！**

#### Windows 打包

```bash
# 方式1：使用批处理脚本（推荐）
build.bat

# 方式2：使用Python脚本
python build.py

# 方式3：手动打包
pip install pyinstaller
pyinstaller nvm_manager.spec --clean
```

打包完成后，在 `dist` 目录下会生成 `nvm_manager.exe`，可以直接运行，无需安装Python。

#### Linux/Mac 打包

```bash
# 方式1：使用Shell脚本
chmod +x build.sh
./build.sh

# 方式2：使用Python脚本
python3 build.py

# 方式3：手动打包
pip3 install pyinstaller
pyinstaller nvm_manager.spec --clean
```

打包完成后，在 `dist` 目录下会生成 `nvm_manager` 可执行文件。

## 使用方法

### 运行Python脚本

```bash
python nvm_manager.py
```

### 运行打包后的可执行文件

**Windows:**
```bash
dist\nvm_manager.exe
```

**Linux/Mac:**
```bash
dist/nvm_manager
# 或
chmod +x dist/nvm_manager
./dist/nvm_manager
```

### 功能说明

1. **查看可安装版本列表** - 显示可通过 nvm 安装的 Node.js 版本
2. **查看已安装版本** - 显示本地已安装的所有 Node.js 版本及当前使用的版本
3. **安装指定版本** - 通过 nvm 安装指定版本的 Node.js
4. **一键切换版本** - 快速切换到已安装的任意版本
5. **查看安装历史** - 查看所有版本的安装和使用历史记录（存储在 SQLite 数据库中）

## 数据库

脚本会在当前目录创建 `node_versions.db` SQLite 数据库文件，记录：

- 已安装的版本号
- 安装时间
- 最后使用时间
- 备注信息（可选）

## 注意事项

- **本工具基于 nvm-windows 运行，使用前必须先安装 nvm-windows 并重启电脑**
- 脚本编码强制为 UTF-8
- Windows 系统下会自动处理编码问题
- 需要确保 nvm 命令在系统 PATH 中可用
- **打包后的可执行文件完全独立，不需要安装Python即可运行**
- 打包后的文件大小约为 5-10 MB（包含Python解释器）
- 如果遇到版本切换不生效的问题，请检查 nvm-windows 是否正确安装并已重启电脑

## 示例

```
==================================================
Node.js 版本管理器
==================================================
1. 查看可安装的版本列表
2. 查看已安装的版本
3. 安装指定版本
4. 切换到指定版本（一键切换）
5. 查看安装历史记录
6. 退出
==================================================

请选择操作 (1-6): 2

📦 已安装的版本:
  • v18.17.0 ← 当前使用
  • v16.20.0
  • v20.10.0
```

## 许可证

MIT


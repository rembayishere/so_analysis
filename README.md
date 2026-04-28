# 🔍 SO文件分析工具

一个用于分析 Linux/Android ELF 格式 `.so` 文件的 Windows 桌面工具，可快速提取架构信息、依赖库、导出函数，并智能识别功能特征。

无需安装 Linux 环境，纯 Windows 运行。

## 📌 功能特点

- **快速分析** - 拖拽即可分析，无需命令行
- **架构识别** - 自动识别 ARM、x86、x86_64 等架构
- **依赖分析** - 列出所有依赖的共享库
- **函数统计** - 按类型分类统计导出函数
- **智能识别** - 自动检测 JNI 库、加密库、序列化通信等特征
- **精简报告** - 过滤系统函数，只显示业务相关函数
- **悬浮球模式** - 常驻屏幕，即拖即用（需运行 Python GUI 版本）

## 🔧 系统要求

- Windows 7 / 8 / 10 / 11
- 无需 Linux 环境

## 📦 依赖工具

本工具依赖 **GNU Binutils** 的 Windows 版本，请先准备以下工具：

| 工具 | 用途 |
|:---|:---|
| `readelf.exe` | 读取 ELF 文件头信息 |
| `nm.exe` | 提取符号表（函数名） |
| `strings.exe` | 提取可读字符串 |

### 获取方式（三选一）

#### 方式一：安装 MSYS2（推荐）

1. 下载 MSYS2：https://www.msys2.org/
2. 安装后打开 `MSYS2 UCRT64` 终端
3. 执行以下命令安装 binutils：
   pacman -S mingw-w64-ucrt-x86_64-binutils

4. 安装完成后，在 C:\msys64\ucrt64\bin\ 目录下找到 readelf.exe、nm.exe、strings.exe
5. 将这 3 个文件复制到本工具的 ELF工具集合/ 目录
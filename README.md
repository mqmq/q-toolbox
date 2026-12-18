# 小Q工具箱

本地离线的桌面效率工具合集（macOS / Windows），一个应用集成 5 个常用工具：

- **剪贴板历史**：自动记录复制的文本，搜索、置顶、一键复制
- **批量重命名**：查找替换、前后缀、日期、序号，实时预览 + 撤销
- **大文件查找**：后台扫描目录，按大小排序定位大文件
- **图片批处理**：批量缩放、压缩、格式转换、添加水印
- **开发者工具**：JSON、Base64、URL、哈希、时间戳、UUID/密码生成

所有数据只保存在本机，不联网、不上传。

![界面截图](docs/images/main.png)

## 立即下载

**小Q工具箱 v0.1.0（macOS 12+ / Apple Silicon）**
- [下载 DMG 安装包](https://github.com/mqmq/q-toolbox/releases/download/v0.1.0/QToolbox-0.1.0-macos-arm64.dmg)
- [使用说明 PDF](https://github.com/mqmq/q-toolbox/releases/download/v0.1.0/QToolbox-User-Guide-0.1.0.pdf) · [使用说明 Markdown](https://github.com/mqmq/q-toolbox/releases/download/v0.1.0/QToolbox-User-Guide-0.1.0.md)

**附带：JJ 象棋助手 v0.3.0（macOS 13+ / Windows 10+ x64）**
- [macOS DMG 安装包](https://github.com/mqmq/jj-xiangqi-assistant/releases/download/v0.3.0/JJXiangqi-0.3.0-macos-arm64.dmg)
- [Windows Setup 安装包](https://github.com/mqmq/jj-xiangqi-assistant/releases/download/v0.3.0/JJXiangqi-Setup-0.3.0.exe)
- [使用说明 PDF](https://github.com/mqmq/jj-xiangqi-assistant/releases/download/v0.3.0/JJXiangqi-User-Guide-0.3.0.pdf)

也可以在浏览器打开下载页：https://mqmq.github.io/q-toolbox/

> 安装包未做 Developer ID 签名。首次打开如提示“无法验证开发者”，请右键应用 → “打开”。

## 快速开始（macOS）

```bash
bash scripts/setup-macos.sh
bash scripts/run.sh
```

构建自包含安装包：

```bash
bash scripts/build-macos.sh
# 产物：dist/小Q工具箱.app 和 dist/QToolbox-0.1.0-macos-arm64.dmg
```

Windows 构建：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
powershell -ExecutionPolicy Bypass -File packaging\build-windows.ps1
```

## 测试

```bash
.venv/bin/python -m pytest
.venv/bin/python -m ruff check src tests
.venv/bin/python -m toolbox.app --check
```

## 文档

- [使用说明](使用说明.md)

## 数据与隐私

所有数据保存在本地 `QToolbox` 应用数据目录（macOS：`~/Library/Application Support/QToolbox/`；Windows：`%APPDATA%\QToolbox\`），不包含网络请求。

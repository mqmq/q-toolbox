# 小Q工具箱

本地离线的桌面效率工具合集（macOS / Windows），一个应用集成 5 个常用工具：

- **剪贴板历史**：自动记录复制的文本，搜索、置顶、一键复制
- **批量重命名**：查找替换、前后缀、日期、序号，实时预览 + 撤销
- **大文件查找**：后台扫描目录，按大小排序定位大文件
- **图片批处理**：批量缩放、压缩、格式转换、添加水印
- **开发者工具**：JSON、Base64、URL、哈希、时间戳、UUID/密码生成

所有数据只保存在本机，不联网、不上传。

![界面截图](docs/images/main.png)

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

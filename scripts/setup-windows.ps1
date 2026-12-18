#requires -Version 5.1
# 创建 Windows 开发虚拟环境并安装依赖
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3.12 -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install -q --upgrade pip
.\.venv\Scripts\python.exe -m pip install -q -e ".[dev]"
.\.venv\Scripts\python.exe -m toolbox.app --check
Write-Host "安装完成。运行：.\.venv\Scripts\python.exe -m toolbox"

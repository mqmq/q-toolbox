#requires -Version 5.1
# 构建 Windows 安装包：dist\QToolbox\QToolbox.exe + Setup.exe 或 zip
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "未找到 $Python。请先运行 scripts\setup-windows.ps1"
}

if (-not (Test-Path "assets\icon.ico") -or -not (Test-Path "assets\logo_64.png")) {
    & $Python scripts/make_assets.py
}

& $Python -m pip install -q pyinstaller pillow
& $Python -m PyInstaller packaging/q_toolbox.spec --noconfirm --clean --distpath dist --workpath build
if ($LASTEXITCODE -ne 0) { throw "PyInstaller 构建失败。" }

$DistDir = Join-Path $ProjectRoot "dist\QToolbox"
if (-not (Test-Path (Join-Path $DistDir "QToolbox.exe"))) {
    throw "未生成 dist\QToolbox\QToolbox.exe"
}

$Version = (& $Python -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])").Trim()
$OutDir = Join-Path $ProjectRoot "dist"

$Iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($Iscc) {
    & $Iscc "/DAppVersion=$Version" (Join-Path $ProjectRoot "packaging\installer.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup 打包失败。" }
    $Setup = Join-Path $OutDir "QToolbox-Setup-$Version.exe"
    if (Test-Path $Setup) { Write-Host "构建完成：$Setup" } else { throw "未找到 $Setup" }
} else {
    $Zip = Join-Path $OutDir "QToolbox-$Version-windows-x64.zip"
    if (Test-Path $Zip) { Remove-Item $Zip -Force }
    Compress-Archive -Path (Join-Path $DistDir "*") -DestinationPath $Zip
    Write-Host "未安装 Inno Setup，已生成免安装压缩包：$Zip"
}

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

Write-Host "[1/3] 安装打包依赖..." -ForegroundColor Cyan
python -m pip install --upgrade pyinstaller

Write-Host "[2/3] 清理旧构建目录..." -ForegroundColor Cyan
if (Test-Path .\build) { Remove-Item .\build -Recurse -Force }
if (Test-Path .\dist) { Remove-Item .\dist -Recurse -Force }
if (Test-Path .\auto_responder.spec) { Remove-Item .\auto_responder.spec -Force }

Write-Host "[3/3] 打包 EXE..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --onefile --name auto_responder auto_responder_production.py

Write-Host "\n打包完成: dist\auto_responder.exe" -ForegroundColor Green
Write-Host "示例运行:" -ForegroundColor Yellow
Write-Host "  .\dist\auto_responder.exe --interval-minutes 5 --recent-hours 1 --max-replies 2" -ForegroundColor Yellow

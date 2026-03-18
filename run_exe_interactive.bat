@echo off
chcp 65001 >nul
setlocal

echo ============================================
echo 社交媒体自动回复 EXE 启动器
echo ============================================

set /p INTERVAL=请输入自动检查间隔(分钟, 默认5): 
if "%INTERVAL%"=="" set INTERVAL=5

set /p HOURS=请输入仅处理最近几小时评论(默认1): 
if "%HOURS%"=="" set HOURS=1

set /p MAXR=请输入每轮最多回复N条(0=不限制, 默认2): 
if "%MAXR%"=="" set MAXR=2

echo.
echo 启动参数: --interval-minutes %INTERVAL% --recent-hours %HOURS% --max-replies %MAXR%
echo.

if not exist ".\dist\auto_responder.exe" (
  echo 未找到 dist\auto_responder.exe，请先运行 build_exe.ps1 打包。
  pause
  exit /b 1
)

.\dist\auto_responder.exe --interval-minutes %INTERVAL% --recent-hours %HOURS% --max-replies %MAXR%

endlocal

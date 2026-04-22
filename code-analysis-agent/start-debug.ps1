# 调试模式启动脚本 (PowerShell)
# 使用方法: .\start-debug.ps1

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "🔧 启动调试模式" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan

# 设置环境变量
$env:DEBUG = "true"
$env:RELOAD = "true"

Write-Host "`n✅ 已启用调试模式" -ForegroundColor Green
Write-Host "   - DEBUG: true" -ForegroundColor Yellow
Write-Host "   - RELOAD: true" -ForegroundColor Yellow
Write-Host "`n📝 提示: 按 Ctrl+C 停止服务器`n" -ForegroundColor Cyan

# 启动应用
python run.py

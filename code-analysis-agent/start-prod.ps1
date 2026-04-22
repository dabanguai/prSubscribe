# 生产模式启动脚本 (PowerShell)
# 使用方法: .\start-prod.ps1

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "🚀 启动生产模式" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan

# 设置环境变量
$env:DEBUG = "false"
$env:RELOAD = "false"

Write-Host "`n✅ 已启用生产模式" -ForegroundColor Green
Write-Host "   - DEBUG: false" -ForegroundColor Yellow
Write-Host "   - RELOAD: false" -ForegroundColor Yellow
Write-Host "`n⚠️  警告: 生产模式不显示详细日志`n" -ForegroundColor Red

# 启动应用
python run.py

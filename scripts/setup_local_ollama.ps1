# ==============================================================================
# OpenGen Local Ollama Qwen 2.5 Setup Script
# Automates local model download, aliasing, and zero-latency offline verification.
# ==============================================================================

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "                OPENGEN LOCAL OLLAMA QWEN 2.5 SETUP" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan

# 1. Check Ollama Binary
$ollamaCmd = Get-Command "ollama" -ErrorAction SilentlyContinue
if (-not $ollamaCmd) {
    Write-Host "`n[ERROR] Ollama is not installed or not in PATH." -ForegroundColor Red
    Write-Host "Download and install Ollama from https://ollama.com before running this script." -ForegroundColor Yellow
    exit 1
}

Write-Host "`n[1/4] Found Ollama binary at: $($ollamaCmd.Source)" -ForegroundColor Green

# 2. Pull Qwen 2.5 7B Abliterated Model
$baseModel = "huihui_ai/qwen2.5-abliterate:7b-instruct"
$aliasModel = "opengen-uncensored"

Write-Host "`n[2/4] Pulling abliterated model ($baseModel)... This may take a few minutes." -ForegroundColor Yellow
ollama pull $baseModel

if ($LASTEXITCODE -ne 0) {
    Write-Host "`n[ERROR] Failed to pull model $baseModel." -ForegroundColor Red
    exit 1
}

# 3. Create Local Model Alias
Write-Host "`n[3/4] Creating local OpenGen alias: $aliasModel..." -ForegroundColor Yellow
ollama cp $baseModel $aliasModel

# 4. Verify Local Model Availability
Write-Host "`n[4/4] Verifying local model status..." -ForegroundColor Yellow
$models = ollama list
Write-Host $models -ForegroundColor Gray

Write-Host "`n==============================================================================" -ForegroundColor Green
Write-Host "SUCCESS! Local Qwen 2.5 7B Abliterated Model is ready for OpenGen." -ForegroundColor Green
Write-Host "To use local Ollama instead of remote Kaggle GPU, set in .env:" -ForegroundColor Cyan
Write-Host "OPENGEN_MODEL=ollama/$aliasModel" -ForegroundColor White
Write-Host "OPENGEN_DEFAULT_PRIMARY_MODEL=ollama/$aliasModel" -ForegroundColor White
Write-Host "==============================================================================" -ForegroundColor Green

# TAFA GPU worker 2.2.8+ — read-only VRAM and service diagnosis for Windows.
# No model downloads, GPU settings, containers or voices are changed.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Report = Join-Path $Root 'GPU-Speicherbericht.txt'
Push-Location $Root
$transcribing = $false
try {
    try {
        Start-Transcript -Path $Report -Force | Out-Null
        $transcribing = $true
    } catch { Write-Warning "Bericht konnte nicht gespeichert werden: $($_.Exception.Message)" }
    Write-Host "TAFA GPU-Speicherdiagnose (nur lesend)" -ForegroundColor Cyan
    Write-Host ("Datum: " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
    Write-Host "GPU-Sprach- und Kameramodelle bleiben unveraendert."
    Write-Host ""
    Write-Host "=== NVIDIA GPU Gesamt ===" -ForegroundColor Yellow
    $smi = Get-Command 'nvidia-smi.exe' -ErrorAction SilentlyContinue
    if (-not $smi) { $smi = Get-Command 'nvidia-smi' -ErrorAction SilentlyContinue }
    if ($smi) {
        & $smi.Source --query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv
        Write-Host "=== NVIDIA Prozesse (Windows WDDM meldet VRAM teils als N/A) ===" -ForegroundColor Yellow
        & $smi.Source --query-compute-apps=pid,process_name,used_gpu_memory --format=csv
    } else {
        Write-Warning 'nvidia-smi nicht im PATH. Installierten NVIDIA-Treiber pruefen.'
    }
    Write-Host ""
    Write-Host "=== Docker-Container ===" -ForegroundColor Yellow
    $docker = Get-Command 'docker.exe' -ErrorAction SilentlyContinue
    if (-not $docker) { $docker = Get-Command 'docker' -ErrorAction SilentlyContinue }
    if ($docker) {
        & $docker.Source compose --profile stream --profile vision --profile ops --profile tts ps
        Write-Host "=== Ollama: tatsaechlich geladene Modelle, belegter VRAM ===" -ForegroundColor Yellow
        $ollamaContainer = (& $docker.Source compose --profile vision ps -q ollama 2>$null | Select-Object -First 1)
        if ($ollamaContainer) {
            & $docker.Source compose --profile vision exec -T ollama ollama ps
            Write-Host "=== Ollama installierte Modelle ===" -ForegroundColor Yellow
            & $docker.Source compose --profile vision exec -T ollama ollama list
        } else {
            Write-Host 'Ollama-Container ist nicht gestartet.'
        }
        Write-Host "=== Container-RAM (nicht GPU-VRAM!) ===" -ForegroundColor Yellow
        & $docker.Source stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}\t{{.CPUPerc}}'
    } else {
        Write-Warning 'Docker nicht im PATH. Docker Desktop muss installiert und gestartet sein.'
    }
    Write-Host ""
    Write-Host "=== Ausgewaehlte nicht-sensitive Worker-Profile ===" -ForegroundColor Yellow
    $envPath = Join-Path $Root '.env'
    if (Test-Path $envPath) {
        Get-Content $envPath | Where-Object {
            $_ -match '^(STREAM_VOICE_MODE|STREAM_FIXED_MODEL_SIZE|STREAM_VOICE_VARIANT|STREAM_SPEECH_SPLIT|VISION_MODEL)='
        } | ForEach-Object { Write-Host $_ }
    } else { Write-Host 'Keine lokale .env gefunden.' }
    Write-Host ""
    Write-Host "Hinweise:" -ForegroundColor Yellow
    Write-Host '- Der Windows-Task-Manager enthaelt auch Desktop-/Grafiktreiber-Belegung.'
    Write-Host '- Ollama ps zeigt das geladene Modell und dessen GPU/CPU-Aufteilung.'
    Write-Host '- Docker stats zeigt RAM, NICHT GPU-VRAM. N/A bei NVIDIA-Prozessen ist WDDM-bedingt.'
    Write-Host '- Fuer eine vergleichbare Messung Bericht im Leerlauf und nach einer Vision-Anfrage erstellen.'
    Write-Host ('Bericht: ' + $Report)
} finally {
    if ($transcribing) { try { Stop-Transcript | Out-Null } catch {} }
    Pop-Location
}

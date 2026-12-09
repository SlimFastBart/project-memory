# Start project-memory on localhost with all four corpora and uploads on.
# Usage: .\start-local.ps1 [-Port 8080] [-UploadsDir <dir>] [-Retriever bm25|hybrid]
#                          [-NoModel] [-NoBrowser] [-DryRun]
param(
    [int]$Port = 8080,
    [string]$UploadsDir = "$env:USERPROFILE\project-memory-uploads",
    [ValidateSet('bm25', 'hybrid')]
    [string]$Retriever = 'bm25',
    [switch]$NoModel,
    [switch]$NoBrowser,
    [switch]$DryRun
)

Set-Location $PSScriptRoot

$withs = '--with numpy --with pypdf'
if ($Retriever -eq 'hybrid') { $withs += ' --with fastembed' }
$serveArgs = "run $withs python -m docsearch serve --corpora fastapi,docker,ustawa,highway --corpus-root corpus --retriever $Retriever --uploads-dir `"$UploadsDir`" --port $Port"
if ($NoModel) { $serveArgs += ' --no-model' }
$url = "http://localhost:$Port"

if ($DryRun) {
    Write-Host "DRY RUN: nothing is started, no folder is created."
    Write-Host "Would check: uv is on the PATH"
    Write-Host "Would check: port $Port is free (Get-NetTCPConnection)"
    Write-Host "Would create the uploads folder if missing: $UploadsDir"
    Write-Host "Would check: claude command found, ollama reachable at http://127.0.0.1:11434"
    Write-Host "Would run: uv $serveArgs"
    if (-not $NoBrowser) { Write-Host "Would open $url once the page answers (at most 60 s)" }
    exit 0
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "uv was not found on the PATH, install uv first: https://docs.astral.sh/uv/"
    exit 1
}

try {
    $busy = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    if ($busy) {
        Write-Host "port $Port is in use, try -Port <other>"
        exit 1
    }
} catch {
    # the cmdlet is not usable here: skip the check
}

if (-not (Test-Path -LiteralPath $UploadsDir)) {
    New-Item -ItemType Directory -Path $UploadsDir -Force | Out-Null
}

Write-Host "Address: $url"
if (Get-Command claude -ErrorAction SilentlyContinue) {
    Write-Host "Model backend: claude command found"
} else {
    Write-Host "Model backend: claude command not found"
}
try {
    Invoke-WebRequest -Uri 'http://127.0.0.1:11434' -UseBasicParsing -TimeoutSec 2 | Out-Null
    Write-Host "Model backend: ollama reachable at http://127.0.0.1:11434"
} catch {
    Write-Host "Model backend: ollama not reachable at http://127.0.0.1:11434"
}

$proc = Start-Process -FilePath uv -ArgumentList $serveArgs -NoNewWindow -PassThru

if (-not $NoBrowser) {
    $deadline = (Get-Date).AddSeconds(60)
    $up = $false
    while ((Get-Date) -lt $deadline -and -not $proc.HasExited) {
        try {
            Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2 | Out-Null
            $up = $true
            break
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    if ($up) {
        Start-Process $url
    } else {
        Write-Host "The page did not answer within 60 s; open $url yourself if it starts later."
    }
}

$proc.WaitForExit()
exit $proc.ExitCode

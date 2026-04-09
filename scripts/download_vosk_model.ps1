param(
    [string]$ModelUrl = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
    [string]$OutputDir = "models"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$zipPath = Join-Path $OutputDir "vosk-model-small-en-us-0.15.zip"

Write-Output "Downloading Vosk model..."
Invoke-WebRequest -Uri $ModelUrl -OutFile $zipPath

Write-Output "Extracting model..."
Expand-Archive -Path $zipPath -DestinationPath $OutputDir -Force

Remove-Item $zipPath -Force
Write-Output "Model ready in $OutputDir"

# Installs: FFmpeg, Whisper, yt-dlp, Remotion skills, HyperFrames skills (Windows)

function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "winget not found. Install 'App Installer' from the Microsoft Store, then rerun." -ForegroundColor Red
    exit 1
}

foreach ($id in 'Gyan.FFmpeg','yt-dlp.yt-dlp','OpenJS.NodeJS.LTS','Git.Git','Python.Python.3.12') {
    Write-Host "`n== $id" -ForegroundColor Cyan
    winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements
}
Refresh-Path

Write-Host "`n== Whisper (large download)" -ForegroundColor Cyan
py -3.12 -m pip install -U openai-whisper

$folder = Join-Path $HOME 'AI-Editor'
New-Item -ItemType Directory -Force -Path "$folder\raw", "$folder\references", "$folder\done" | Out-Null
Set-Location $folder

Write-Host "`n== Remotion skills" -ForegroundColor Cyan
npx.cmd -y skills add remotion-dev/skills -y
Write-Host "`n== HyperFrames skills" -ForegroundColor Cyan
npx.cmd -y skills add heygen-com/hyperframes -y

Write-Host "`n== Check" -ForegroundColor Cyan
Refresh-Path
ffmpeg -version | Select-Object -First 1
yt-dlp --version
node --version
py -3.12 -m whisper --help | Select-Object -First 1
Write-Host "`nDone. Your editing folder: $folder"

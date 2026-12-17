# One-line installer for paper-research (Windows PowerShell)
# Usage: irm https://raw.githubusercontent.com/justluan1/paper-research/main/install.ps1 | iex

$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/justluan1/paper-research.git"
$SkillsDir = Join-Path $env:USERPROFILE ".gemini\config\skills"
$TargetDir = Join-Path $SkillsDir "paper-research"

Write-Host "==> Installing paper-research skill for Antigravity..." -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "git is required but was not found in PATH. Install Git for Windows (https://git-scm.com/) and try again."
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue) -and -not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Warning "Python 3 was not found in PATH. paper-research scripts require Python 3.9+ (stdlib only) to run."
}

New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null

if (Test-Path -LiteralPath $TargetDir) {
    Write-Host "==> Removing previous installation at $TargetDir..." -ForegroundColor Yellow
    $item = Get-Item -LiteralPath $TargetDir -Force
    if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
        [System.IO.Directory]::Delete($TargetDir, $false)
    } else {
        Remove-Item -LiteralPath $TargetDir -Recurse -Force
    }
}

Write-Host "==> Cloning $RepoUrl -> $TargetDir..." -ForegroundColor Cyan
git clone --depth 1 $RepoUrl $TargetDir
if ($LASTEXITCODE -ne 0) {
    Write-Error "git clone failed with exit code $LASTEXITCODE."
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Successfully installed paper-research to: $TargetDir" -ForegroundColor Green
Write-Host "Next step: Restart Antigravity, then invoke /paper-research in any project." -ForegroundColor Green

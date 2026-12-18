# Install or uninstall paper-research for one or more supported IDEs.
# Usage: .\install.ps1 --ide all [--uninstall]

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/justluan1/paper-research.git"
$Ide = "antigravity"
$Uninstall = $false

for ($i = 0; $i -lt $args.Count; $i++) {
    switch ($args[$i].ToLowerInvariant()) {
        { $_ -in @("--ide", "-ide") } {
            if ($i + 1 -ge $args.Count) { throw "--ide requires a value." }
            $Ide = $args[++$i].ToLowerInvariant()
        }
        { $_ -in @("--uninstall", "-uninstall") } { $Uninstall = $true }
        { $_ -in @("--help", "-h") } {
            Write-Host "Usage: install.ps1 --ide antigravity|claude|codex|cursor|gemini|all [--uninstall]"
            exit 0
        }
        default { throw "Unknown option: $($args[$i])" }
    }
}

$IdePaths = @{
    antigravity = @(".gemini\config\skills")
    claude = @(".claude\skills")
    codex = @(".codex\skills")
    cursor = @(".cursor\skills")
    gemini = @(".gemini\skills")
    all = @(".gemini\config\skills", ".claude\skills", ".codex\skills", ".cursor\skills", ".gemini\skills")
}
if (-not $IdePaths.ContainsKey($Ide)) { throw "Unsupported IDE '$Ide'." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "git is required but was not found in PATH." }

foreach ($relative in $IdePaths[$Ide]) {
    $parent = Join-Path $env:USERPROFILE $relative
    $target = Join-Path $parent "paper-research"
    if ($Uninstall) {
        if (Test-Path -LiteralPath $target) {
            $item = Get-Item -LiteralPath $target -Force
            if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                [System.IO.Directory]::Delete($target, $false)
            } else {
                Remove-Item -LiteralPath $target -Recurse -Force
            }
        }
        Write-Host "Removed $target"
        continue
    }
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    if (Test-Path -LiteralPath $target) {
        $item = Get-Item -LiteralPath $target -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            [System.IO.Directory]::Delete($target, $false)
        } else {
            Remove-Item -LiteralPath $target -Recurse -Force
        }
    }
    Write-Host "Installing paper-research -> $target" -ForegroundColor Cyan
    git clone --depth 1 $RepoUrl $target
    if ($LASTEXITCODE -ne 0) { throw "git clone failed with exit code $LASTEXITCODE." }
}

if (-not $Uninstall) {
    Write-Host "Done! Restart your IDE/agent (e.g. Antigravity) to load /paper-research." -ForegroundColor Green
}

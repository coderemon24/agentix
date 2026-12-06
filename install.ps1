# Agentix (agx) — Windows Installer (npm-first, Organized Layout)
# Usage: irm https://raw.githubusercontent.com/coderemon24/agentix/main/install.ps1 | iex

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "  Installing Agentix (agx) in: $PWD" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# Preferred path: install global CLI via npm (works across CMD, PowerShell, Git Bash)
if (Get-Command npm -ErrorAction SilentlyContinue) {
    try {
        $npmDir = "$env:APPDATA\npm"
        foreach ($stale in @("agx", "agx.cmd", "agx.ps1", "agentix", "agentix.cmd", "agentix.ps1")) {
            $stalePath = Join-Path $npmDir $stale
            if ((Test-Path $stalePath) -and -not ((Get-Item $stalePath).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                Remove-Item -Force $stalePath -ErrorAction SilentlyContinue
            }
        }
        Write-Host "--> Installing Agentix CLI globally via npm..." -ForegroundColor Yellow
        npm install -g git+https://github.com/coderemon24/agentix.git --force
        if ($LASTEXITCODE -eq 0) {
            Write-Host "--> Initializing organized workspace (.agentix/, .agents/, worktrees)..." -ForegroundColor Yellow
            agx init --clean
            Write-Host "======================================================================" -ForegroundColor Green
            Write-Host "  [SUCCESS] Agentix (agx) installed cleanly via npm!" -ForegroundColor Green
            Write-Host "  Use 'agx' from PowerShell, CMD, or Git Bash." -ForegroundColor Green
            Write-Host "======================================================================" -ForegroundColor Green
            exit 0
        }
    }
    catch {
        Write-Host "--> npm install failed, falling back to organized archive install..." -ForegroundColor Yellow
    }
}

$zipUrl = "https://github.com/coderemon24/agentix/archive/refs/heads/main.zip"
$tempZip = "$env:TEMP\agentix-main.zip"
$tempExtract = "$env:TEMP\agentix-extract"

try {
    Write-Host "--> Downloading Agentix bundle from GitHub..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri $zipUrl -OutFile $tempZip -UseBasicParsing

    if (Test-Path $tempExtract) { Remove-Item -Recurse -Force $tempExtract }
    Write-Host "--> Extracting Agentix into organized folders..." -ForegroundColor Yellow
    Expand-Archive -Path $tempZip -DestinationPath $tempExtract -Force

    $sourceDir = "$tempExtract\agentix-main"

    # Organized hidden folders
    New-Item -ItemType Directory -Force -Path "$PWD\.agents" | Out-Null
    Copy-Item -Path "$sourceDir\.agents\*" -Destination "$PWD\.agents" -Recurse -Force

    New-Item -ItemType Directory -Force -Path "$PWD\.agentix\docs" | Out-Null
    New-Item -ItemType Directory -Force -Path "$PWD\.agentix\scripts" | Out-Null
    New-Item -ItemType Directory -Force -Path "$PWD\.agentix\visual-qa" | Out-Null

    Copy-Item -Path "$sourceDir\scripts\*" -Destination "$PWD\.agentix\scripts" -Recurse -Force
    Copy-Item -Path "$sourceDir\tests\visual-qa\*" -Destination "$PWD\.agentix\visual-qa" -Recurse -Force

    foreach ($doc in @("DOCUMENTATION.md", "CONVENTIONS.md", "UI-Mandatory.md", "ui-refactor.md", "gitcommit.md")) {
        if (Test-Path "$sourceDir\$doc") {
            Copy-Item -Path "$sourceDir\$doc" -Destination "$PWD\.agentix\docs\$doc" -Force
        }
    }

    # IDE rule folders
    New-Item -ItemType Directory -Force -Path "$PWD\.claude" | Out-Null
    Copy-Item -Path "$sourceDir\CLAUDE.md" -Destination "$PWD\.claude\CLAUDE.md" -Force

    New-Item -ItemType Directory -Force -Path "$PWD\.cursor\rules" | Out-Null
    Copy-Item -Path "$sourceDir\.cursor\rules\agentix.mdc" -Destination "$PWD\.cursor\rules\agentix.mdc" -Force

    New-Item -ItemType Directory -Force -Path "$PWD\.windsurf\rules" | Out-Null
    Copy-Item -Path "$sourceDir\.windsurfrules" -Destination "$PWD\.windsurf\rules\agentix.md" -Force

    New-Item -ItemType Directory -Force -Path "$PWD\.github" | Out-Null
    Copy-Item -Path "$sourceDir\.github\copilot-instructions.md" -Destination "$PWD\.github\copilot-instructions.md" -Force

    # Single root entrypoint
    Copy-Item -Path "$sourceDir\AGENTS.md" -Destination "$PWD\AGENTS.md" -Force

    # Clean up temp
    Remove-Item -Force $tempZip -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $tempExtract -ErrorAction SilentlyContinue

    Write-Host "--> Initializing Git branches and worktrees..." -ForegroundColor Yellow
    python .agentix\scripts\agx.py init

    Write-Host "======================================================================" -ForegroundColor Green
    Write-Host "  [SUCCESS] Agentix (agx) installed in organized .agentix/ layout!" -ForegroundColor Green
    Write-Host "======================================================================" -ForegroundColor Green
}
catch {
    Write-Host "[ERROR] Installation failed: $_" -ForegroundColor Red
    exit 1
}

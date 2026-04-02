#Requires -Version 5.1
<#
.SYNOPSIS
    Reddit Clone — microservices setup script.

.DESCRIPTION
    1. Verifies prerequisites (Docker, uv)
    2. Starts postgres, redis, rabbitmq via docker-compose
    3. Waits for postgres to be ready
    4. Creates all 5 service databases
    5. Runs `uv sync` for every service
    6. Runs `alembic upgrade head` for every service
    7. Optionally launches each service in a new console window

.PARAMETER StartServices
    Pass -StartServices to also start all 5 uvicorn servers after setup.

.EXAMPLE
    .\setup.ps1
    .\setup.ps1 -StartServices
#>

param(
    [switch]$StartServices
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# ─── Colour helpers ──────────────────────────────────────────────────────────

function Write-Step  { param($msg) Write-Host "`n[SETUP] $msg" -ForegroundColor Cyan }
function Write-Ok    { param($msg) Write-Host "  [OK]  $msg"   -ForegroundColor Green }
function Write-Warn  { param($msg) Write-Host "  [!]   $msg"   -ForegroundColor Yellow }
function Write-Fail  { param($msg) Write-Host "  [ERR] $msg"   -ForegroundColor Red ; exit 1 }

# ─── Paths ───────────────────────────────────────────────────────────────────

$ROOT    = $PSScriptRoot
$SERVICES = @(
    [PSCustomObject]@{ Name = "auth";      Port = 8001; DB = "auth_db" }
    [PSCustomObject]@{ Name = "user";      Port = 8002; DB = "user_db" }
    [PSCustomObject]@{ Name = "community"; Port = 8003; DB = "community_db" }
    [PSCustomObject]@{ Name = "content";   Port = 8004; DB = "content_db" }
    [PSCustomObject]@{ Name = "platform";  Port = 8005; DB = "platform_db" }
)

# ─── 1. Prerequisites ─────────────────────────────────────────────────────────

Write-Step "Checking prerequisites"

if (-not (Get-Command "docker" -ErrorAction SilentlyContinue)) {
    Write-Fail "Docker is not installed or not in PATH."
}
Write-Ok "docker found"

if (-not (Get-Command "uv" -ErrorAction SilentlyContinue)) {
    Write-Fail "uv is not installed. Install from https://docs.astral.sh/uv/"
}
Write-Ok "uv found"

# ─── 2. Start infra via docker-compose ───────────────────────────────────────

Write-Step "Starting Docker infra (postgres, redis, rabbitmq)"

Push-Location $ROOT
try {
    docker compose up -d postgres redis rabbitmq 2>&1 | ForEach-Object { "  $_" } | Write-Host
} catch {
    Write-Fail "docker compose failed: $_"
}
Pop-Location

# ─── 3. Wait for postgres ────────────────────────────────────────────────────

Write-Step "Waiting for postgres to be ready"

$maxRetries = 20
$attempt    = 0
$ready      = $false

while ($attempt -lt $maxRetries -and -not $ready) {
    $attempt++
    $result = docker exec reddit-postgres pg_isready -U postgres 2>&1
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
    } else {
        Write-Warn "postgres not ready yet (attempt $attempt/$maxRetries) — waiting 3s..."
        Start-Sleep -Seconds 3
    }
}

if (-not $ready) {
    Write-Fail "postgres did not become ready after $maxRetries attempts."
}
Write-Ok "postgres is ready"

# ─── 4. Wait for rabbitmq ────────────────────────────────────────────────────

Write-Step "Waiting for RabbitMQ to be ready"

$attempt = 0
$ready   = $false

while ($attempt -lt $maxRetries -and -not $ready) {
    $attempt++
    $result = docker exec reddit-rabbitmq rabbitmq-diagnostics ping 2>&1
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
    } else {
        Write-Warn "RabbitMQ not ready yet (attempt $attempt/$maxRetries) — waiting 3s..."
        Start-Sleep -Seconds 3
    }
}

if (-not $ready) {
    Write-Fail "RabbitMQ did not become ready after $maxRetries attempts."
}
Write-Ok "RabbitMQ is ready"

# ─── 5. Create databases ─────────────────────────────────────────────────────

Write-Step "Creating service databases"

foreach ($svc in $SERVICES) {
    $db = $svc.DB
    # Check if DB already exists; create if not
    $exists = docker exec reddit-postgres psql -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$db'" 2>&1
    if ($exists -match "1") {
        Write-Warn "Database '$db' already exists — skipping"
    } else {
        docker exec reddit-postgres psql -U postgres -c "CREATE DATABASE $db;" 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Failed to create database '$db'"
        }
        Write-Ok "Created database '$db'"
    }
}

# ─── 6. uv sync for each service ─────────────────────────────────────────────

Write-Step "Installing dependencies (uv sync)"

foreach ($svc in $SERVICES) {
    $svcPath = Join-Path $ROOT "services\$($svc.Name)"
    Write-Host "  → $($svc.Name)" -ForegroundColor White

    Push-Location $svcPath
    try {
        $out = uv sync 2>&1
        if ($LASTEXITCODE -ne 0) {
            Pop-Location
            Write-Fail "uv sync failed for '$($svc.Name)':`n$out"
        }
        Write-Ok "$($svc.Name) dependencies installed"
    } finally {
        Pop-Location
    }
}

# ─── 7. Alembic migrations ───────────────────────────────────────────────────

Write-Step "Running database migrations (alembic upgrade head)"

foreach ($svc in $SERVICES) {
    $svcPath = Join-Path $ROOT "services\$($svc.Name)"
    Write-Host "  → $($svc.Name) ($($svc.DB))" -ForegroundColor White

    Push-Location $svcPath
    try {
        $out = uv run alembic upgrade head 2>&1
        if ($LASTEXITCODE -ne 0) {
            Pop-Location
            Write-Fail "Migration failed for '$($svc.Name)':`n$out"
        }
        Write-Ok "$($svc.Name) migrations applied"
    } finally {
        Pop-Location
    }
}

# ─── 8. (Optional) Start services ────────────────────────────────────────────

if ($StartServices) {
    Write-Step "Starting all services in separate console windows"

    foreach ($svc in $SERVICES) {
        $svcPath = Join-Path $ROOT "services\$($svc.Name)"
        $port    = $svc.Port
        $name    = $svc.Name

        $cmd = "cd '$svcPath'; Write-Host '--- $name service (port $port) ---' -ForegroundColor Cyan; uv run uvicorn src.main:app --reload --port $port"

        Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd
        Write-Ok "$name  →  http://localhost:$port  (docs: http://localhost:$port/docs)"

        Start-Sleep -Milliseconds 500
    }
} else {
    Write-Step "Setup complete — services NOT started (run with -StartServices to auto-launch)"
    Write-Host ""
    Write-Host "  Start manually:" -ForegroundColor White
    foreach ($svc in $SERVICES) {
        Write-Host "    cd services\$($svc.Name) ; uv run uvicorn src.main:app --reload --port $($svc.Port)" -ForegroundColor Gray
    }
}

# ─── Summary ─────────────────────────────────────────────────────────────────

Write-Host ""
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  Reddit Clone — Setup Complete" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Service         Port   Docs" -ForegroundColor White
Write-Host "  ─────────────────────────────────────────" -ForegroundColor DarkGray
foreach ($svc in $SERVICES) {
    Write-Host ("  {0,-14}  {1}    http://localhost:{1}/docs" -f $svc.Name, $svc.Port) -ForegroundColor Green
}
Write-Host ""
Write-Host "  Infra" -ForegroundColor White
Write-Host "  ─────────────────────────────────────────" -ForegroundColor DarkGray
Write-Host "  Postgres      localhost:5433" -ForegroundColor Green
Write-Host "  Redis         localhost:6379" -ForegroundColor Green
Write-Host "  RabbitMQ UI   http://localhost:15672  (guest / guest)" -ForegroundColor Green
Write-Host ""

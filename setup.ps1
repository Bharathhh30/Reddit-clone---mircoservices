#Requires -Version 5.1
<#
.SYNOPSIS
    Reddit Clone - microservices setup script.

.DESCRIPTION
    1. Verifies prerequisites (Docker, uv)
    2. Starts postgres, redis, rabbitmq via docker-compose
    3. Waits for postgres and rabbitmq to be ready
    4. Creates all 5 service databases
    5. Runs uv sync for every service
    6. Runs alembic upgrade head for every service
    7. Optionally launches each service in a new console window

.PARAMETER StartServices
    Pass -StartServices to also start all 5 uvicorn servers after setup.

.PARAMETER Stop
    Kill all running uvicorn service processes (ports 8001-8005).

.PARAMETER StopAll
    Kill all uvicorn service processes AND stop Docker infra containers.

.EXAMPLE
    .\setup.ps1
    .\setup.ps1 -StartServices
    .\setup.ps1 -Stop
    .\setup.ps1 -StopAll
#>

param(
    [switch]$StartServices,
    [switch]$Stop,
    [switch]$StopAll
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# =========================================================================
# Stop mode
# =========================================================================

if ($Stop -or $StopAll) {
    Write-Host "`n[SETUP] Stopping uvicorn services on ports 8000-8005" -ForegroundColor Cyan

    $ports = @(8000, 8001, 8002, 8003, 8004, 8005)
    foreach ($port in $ports) {
        $pids = netstat -ano | Select-String ":$port\s" | ForEach-Object {
            ($_ -split '\s+')[-1]
        } | Select-Object -Unique

        foreach ($procId in $pids) {
            if ($procId -match '^\d+$' -and $procId -ne '0') {
                try {
                    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                    Write-Host "  [OK]  Killed process $procId on port $port" -ForegroundColor Green
                } catch {
                    Write-Host "  [!]   Could not kill process $procId on port $port" -ForegroundColor Yellow
                }
            }
        }
    }

    if ($StopAll) {
        Write-Host "`n[SETUP] Stopping Docker infra" -ForegroundColor Cyan
        Push-Location $PSScriptRoot
        docker compose stop postgres redis rabbitmq
        Pop-Location
        Write-Host "  [OK]  Docker infra stopped" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "  All services stopped." -ForegroundColor Cyan
    exit 0
}

# =========================================================================
# Colour helpers
# =========================================================================

function Write-Step { param($msg) Write-Host "`n[SETUP] $msg" -ForegroundColor Cyan }
function Write-Ok   { param($msg) Write-Host "  [OK]  $msg"   -ForegroundColor Green }
function Write-Warn { param($msg) Write-Host "  [!]   $msg"   -ForegroundColor Yellow }
function Write-Fail { param($msg) Write-Host "  [ERR] $msg"   -ForegroundColor Red; exit 1 }

# =========================================================================
# Config
# =========================================================================

$ROOT = $PSScriptRoot

$SERVICES = @(
    [PSCustomObject]@{ Name = "auth";      Port = 8001; DB = "auth_db" }
    [PSCustomObject]@{ Name = "user";      Port = 8002; DB = "user_db" }
    [PSCustomObject]@{ Name = "community"; Port = 8003; DB = "community_db" }
    [PSCustomObject]@{ Name = "content";   Port = 8004; DB = "content_db" }
    [PSCustomObject]@{ Name = "platform";  Port = 8005; DB = "platform_db" }
)

$GATEWAY = [PSCustomObject]@{ Name = "gateway"; Port = 8000 }

# =========================================================================
# 1. Prerequisites
# =========================================================================

Write-Step "Checking prerequisites"

if (-not (Get-Command "docker" -ErrorAction SilentlyContinue)) {
    Write-Fail "Docker is not installed or not in PATH."
}
Write-Ok "docker found"

if (-not (Get-Command "uv" -ErrorAction SilentlyContinue)) {
    Write-Fail "uv is not installed. Install from https://docs.astral.sh/uv/"
}
Write-Ok "uv found"

# =========================================================================
# 2. Start infra via docker-compose
# =========================================================================

Write-Step "Starting Docker infra (postgres, redis, rabbitmq)"

Push-Location $ROOT
docker compose up -d postgres redis rabbitmq
if ($LASTEXITCODE -ne 0) {
    Pop-Location
    Write-Fail "docker compose failed"
}
Pop-Location

# =========================================================================
# 3. Wait for postgres
# =========================================================================

Write-Step "Waiting for postgres to be ready"

$maxRetries = 20
$attempt = 0
$ready = $false

while ($attempt -lt $maxRetries -and -not $ready) {
    $attempt++
    docker exec reddit-postgres pg_isready -U postgres 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
    } else {
        Write-Warn "postgres not ready yet (attempt $attempt/$maxRetries) - waiting 3s..."
        Start-Sleep -Seconds 3
    }
}

if (-not $ready) {
    Write-Fail "postgres did not become ready after $maxRetries attempts."
}
Write-Ok "postgres is ready"

# =========================================================================
# 4. Wait for rabbitmq
# =========================================================================

Write-Step "Waiting for RabbitMQ to be ready"

$attempt = 0
$ready = $false

while ($attempt -lt $maxRetries -and -not $ready) {
    $attempt++
    docker exec reddit-rabbitmq rabbitmq-diagnostics ping 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
    } else {
        Write-Warn "RabbitMQ not ready yet (attempt $attempt/$maxRetries) - waiting 3s..."
        Start-Sleep -Seconds 3
    }
}

if (-not $ready) {
    Write-Fail "RabbitMQ did not become ready after $maxRetries attempts."
}
Write-Ok "RabbitMQ is ready"

# =========================================================================
# 5. Create databases
# =========================================================================

Write-Step "Creating service databases"

foreach ($svc in $SERVICES) {
    $db = $svc.DB
    $exists = docker exec reddit-postgres psql -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$db'" 2>&1
    if ($exists -match "1") {
        Write-Warn "Database '$db' already exists - skipping"
    } else {
        docker exec reddit-postgres psql -U postgres -c "CREATE DATABASE $db;" 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Failed to create database '$db'"
        }
        Write-Ok "Created database '$db'"
    }
}

# =========================================================================
# 6. uv sync
# =========================================================================

Write-Step "Installing dependencies (uv sync)"

foreach ($svc in $SERVICES) {
    $svcPath = Join-Path $ROOT "services\$($svc.Name)"
    Write-Host "  -> $($svc.Name)" -ForegroundColor White

    Push-Location $svcPath
    uv sync
    $code = $LASTEXITCODE
    Pop-Location

    if ($code -ne 0) {
        Write-Fail "uv sync failed for '$($svc.Name)'"
    }
    Write-Ok "$($svc.Name) dependencies installed"
}

# Gateway
$gwPath = Join-Path $ROOT "services\gateway"
Write-Host "  -> gateway" -ForegroundColor White
Push-Location $gwPath
uv sync
$code = $LASTEXITCODE
Pop-Location
if ($code -ne 0) { Write-Fail "uv sync failed for 'gateway'" }
Write-Ok "gateway dependencies installed"

# =========================================================================
# 7. Alembic migrations
# =========================================================================

Write-Step "Running database migrations (alembic upgrade head)"

foreach ($svc in $SERVICES) {
    $svcPath = Join-Path $ROOT "services\$($svc.Name)"
    Write-Host "  -> $($svc.Name) ($($svc.DB))" -ForegroundColor White

    Push-Location $svcPath
    uv run alembic upgrade head
    $code = $LASTEXITCODE
    Pop-Location

    if ($code -ne 0) {
        Write-Fail "Migration failed for '$($svc.Name)'"
    }
    Write-Ok "$($svc.Name) migrations applied"
}

# =========================================================================
# 8. (Optional) Start services
# =========================================================================

if ($StartServices) {
    Write-Step "Starting all services in separate console windows"

    foreach ($svc in $SERVICES) {
        $svcPath = Join-Path $ROOT "services\$($svc.Name)"
        $port = $svc.Port
        $name = $svc.Name

        $cmd = "cd '$svcPath'; Write-Host '--- $name (port $port) ---' -ForegroundColor Cyan; uv run uvicorn src.main:app --reload --port $port"
        Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd

        Write-Ok "$name  ->  http://localhost:$port  (docs: http://localhost:$port/docs)"
        Start-Sleep -Milliseconds 500
    }

    # Start gateway
    $gwPath = Join-Path $ROOT "services\gateway"
    $gwPort = $GATEWAY.Port
    $cmd = "cd '$gwPath'; Write-Host '--- gateway (port $gwPort) ---' -ForegroundColor Cyan; uv run uvicorn src.main:app --reload --port $gwPort"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd
    Write-Ok "gateway  ->  http://localhost:$gwPort  (docs: http://localhost:$gwPort/docs)"
} else {
    Write-Step "Setup complete - services NOT started (run with -StartServices to auto-launch)"
    Write-Host ""
    Write-Host "  Start manually:" -ForegroundColor White
    foreach ($svc in $SERVICES) {
        Write-Host "    cd services\$($svc.Name) ; uv run uvicorn src.main:app --reload --port $($svc.Port)" -ForegroundColor Gray
    }
    Write-Host "    cd services\gateway ; uv run uvicorn src.main:app --reload --port $($GATEWAY.Port)" -ForegroundColor Gray
}

# =========================================================================
# Summary
# =========================================================================

Write-Host ""
Write-Host "=================================================" -ForegroundColor Cyan
Write-Host "  Reddit Clone - Setup Complete" -ForegroundColor Cyan
Write-Host "=================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Service         Port   Docs" -ForegroundColor White
Write-Host "  -----------------------------------------" -ForegroundColor DarkGray
foreach ($svc in $SERVICES) {
    Write-Host ("  {0,-14}  {1}    http://localhost:{1}/docs" -f $svc.Name, $svc.Port) -ForegroundColor Green
}
Write-Host ("  {0,-14}  {1}    http://localhost:{1}/docs" -f $GATEWAY.Name, $GATEWAY.Port) -ForegroundColor Green
Write-Host ""
Write-Host "  Infra" -ForegroundColor White
Write-Host "  -----------------------------------------" -ForegroundColor DarkGray
Write-Host "  Postgres      localhost:5433" -ForegroundColor Green
Write-Host "  Redis         localhost:6379" -ForegroundColor Green
Write-Host "  RabbitMQ UI   http://localhost:15672  (guest / guest)" -ForegroundColor Green
Write-Host ""

# System-wide health check script for Windows
# This script checks the health of all services in the NSM system

param(
    [string]$ComposeFile = "docker-compose.yml",
    [int]$Timeout = 30,
    [switch]$TestApis,
    [switch]$Verbose
)

# Function to write colored output
function Write-ColorOutput {
    param(
        [string]$Message,
        [string]$Color = "White"
    )
    
    $originalColor = $Host.UI.RawUI.ForegroundColor
    $Host.UI.RawUI.ForegroundColor = $Color
    Write-Host $Message
    $Host.UI.RawUI.ForegroundColor = $originalColor
}

function Write-Info {
    param([string]$Message)
    Write-ColorOutput "[INFO] $Message" "Green"
}

function Write-Warn {
    param([string]$Message)
    Write-ColorOutput "[WARN] $Message" "Yellow"
}

function Write-Error {
    param([string]$Message)
    Write-ColorOutput "[ERROR] $Message" "Red"
}

# Function to check if Docker Compose is available
function Test-DockerCompose {
    try {
        $null = docker compose version 2>$null
        return "docker compose"
    }
    catch {
        try {
            $null = docker-compose version 2>$null
            return "docker-compose"
        }
        catch {
            Write-Error "Neither 'docker compose' nor 'docker-compose' is available"
            exit 1
        }
    }
}

# Function to get service health status
function Get-ServiceHealth {
    param([string]$ServiceName)
    
    try {
        $containerId = & $script:DockerCompose -f $ComposeFile ps -q $ServiceName 2>$null
        if (-not $containerId) {
            return "not_running"
        }
        
        $healthStatus = docker inspect --format='{{.State.Health.Status}}' $containerId 2>$null
        if (-not $healthStatus) {
            return "no_healthcheck"
        }
        
        return $healthStatus
    }
    catch {
        return "error"
    }
}

# Function to wait for service to be healthy
function Wait-ForService {
    param([string]$ServiceName)
    
    $maxAttempts = [math]::Floor($Timeout / 5)
    $attempt = 1
    
    Write-Info "Waiting for $ServiceName to be healthy..."
    
    while ($attempt -le $maxAttempts) {
        $status = Get-ServiceHealth $ServiceName
        
        switch ($status) {
            "healthy" {
                Write-Info "$ServiceName is healthy"
                return $true
            }
            "unhealthy" {
                Write-Error "$ServiceName is unhealthy"
                return $false
            }
            "starting" {
                Write-Info "$ServiceName is starting... (attempt $attempt/$maxAttempts)"
            }
            "not_running" {
                Write-Error "$ServiceName is not running"
                return $false
            }
            "no_healthcheck" {
                Write-Warn "$ServiceName has no health check configured"
                return $true
            }
            default {
                Write-Warn "$ServiceName status unknown: $status"
            }
        }
        
        Start-Sleep -Seconds 5
        $attempt++
    }
    
    Write-Error "Timeout waiting for $ServiceName to be healthy"
    return $false
}

# Function to check all services
function Test-AllServices {
    $services = @("db", "redis", "rabbitmq", "backend", "frontend")
    $failedServices = @()
    
    Write-Info "Checking health of all services..."
    
    foreach ($service in $services) {
        if (Wait-ForService $service) {
            Write-Info "✓ $service is healthy"
        }
        else {
            Write-Error "✗ $service failed health check"
            $failedServices += $service
        }
    }
    
    if ($failedServices.Count -eq 0) {
        Write-Info "All services are healthy!"
        return $true
    }
    else {
        Write-Error "Failed services: $($failedServices -join ', ')"
        return $false
    }
}

# Function to show service logs
function Show-ServiceLogs {
    param(
        [string]$ServiceName,
        [int]$Lines = 50
    )
    
    Write-Info "Last $Lines lines of logs for ${ServiceName}:"
    try {
        & $script:DockerCompose -f $ComposeFile logs --tail $Lines $ServiceName
    }
    catch {
        Write-Warn "Could not retrieve logs for $ServiceName"
    }
}

# Function to show detailed health information
function Show-DetailedHealth {
    $services = @("db", "redis", "rabbitmq", "backend", "frontend")
    
    Write-Host ""
    Write-Info "Detailed health status:"
    Write-Host "----------------------------------------"
    
    foreach ($service in $services) {
        $status = Get-ServiceHealth $service
        $containerId = & $script:DockerCompose -f $ComposeFile ps -q $service 2>$null
        
        Write-Host ("{0,-12}: {1}" -f $service, $status) -NoNewline
        
        if ($containerId) {
            try {
                $startTime = docker inspect --format='{{.State.StartedAt}}' $containerId 2>$null
                Write-Host " (started: $startTime)"
            }
            catch {
                Write-Host ""
            }
        }
        else {
            Write-Host ""
        }
        
        # Show logs for unhealthy services
        if ($status -eq "unhealthy" -and $Verbose) {
            Show-ServiceLogs $service 20
        }
    }
    
    Write-Host "----------------------------------------"
}

# Function to test API endpoints
function Test-ApiEndpoints {
    Write-Info "Testing API endpoints..."
    
    # Wait a bit for services to be fully ready
    Start-Sleep -Seconds 5
    
    $success = $true
    
    # Test backend health endpoint
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -TimeoutSec 10 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Info "✓ Backend API is responding"
        }
        else {
            Write-Error "✗ Backend API returned status code: $($response.StatusCode)"
            $success = $false
        }
    }
    catch {
        Write-Error "✗ Backend API is not responding: $($_.Exception.Message)"
        $success = $false
    }
    
    # Test detailed health endpoint
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/health/" -TimeoutSec 10 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Info "✓ Backend health API is responding"
        }
        else {
            Write-Warn "Backend health API returned status code: $($response.StatusCode)"
        }
    }
    catch {
        Write-Warn "Backend health API is not responding (may be normal during startup): $($_.Exception.Message)"
    }
    
    # Test frontend
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000/" -TimeoutSec 10 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Info "✓ Frontend is responding"
        }
        else {
            Write-Error "✗ Frontend returned status code: $($response.StatusCode)"
            $success = $false
        }
    }
    catch {
        Write-Error "✗ Frontend is not responding: $($_.Exception.Message)"
        $success = $false
    }
    
    return $success
}

# Main execution
function Main {
    Write-Info "Starting system health check..."
    Write-Info "Using compose file: $ComposeFile"
    
    $script:DockerCompose = Test-DockerCompose
    Write-Info "Using: $($script:DockerCompose)"
    
    # Check if services are running
    try {
        $null = & $script:DockerCompose -f $ComposeFile ps 2>$null
    }
    catch {
        Write-Error "Docker Compose services are not running"
        Write-Info "Try running: $($script:DockerCompose) -f $ComposeFile up -d"
        exit 1
    }
    
    # Check service health
    if (Test-AllServices) {
        Write-Info "All services passed health checks"
        
        # Test API endpoints if requested
        if ($TestApis) {
            if (Test-ApiEndpoints) {
                Write-Info "All API endpoints are responding correctly"
            }
            else {
                Write-Error "Some API endpoints failed"
                exit 1
            }
        }
        
        exit 0
    }
    else {
        Write-Error "Some services failed health checks"
        
        # Show detailed information
        Show-DetailedHealth
        
        exit 1
    }
}

# Show help if requested
if ($args -contains "--help" -or $args -contains "-h") {
    Write-Host "Usage: .\system_health_check.ps1 [-ComposeFile <file>] [-TestApis] [-Verbose] [-Timeout <seconds>]"
    Write-Host "  -ComposeFile: Docker Compose file to use (default: docker-compose.yml)"
    Write-Host "  -TestApis: Also test API endpoints"
    Write-Host "  -Verbose: Show detailed logs for failed services"
    Write-Host "  -Timeout: Timeout in seconds for health checks (default: 30)"
    exit 0
}

# Run main function
Main
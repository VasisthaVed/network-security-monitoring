#!/usr/bin/env pwsh
# Docker Build and Management Script for Network Security Monitor
# This script helps build, manage, and deploy Docker containers

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet("dev", "prod", "all")]
    [string]$Environment = "dev",
    
    [Parameter(Mandatory=$false)]
    [ValidateSet("build", "up", "down", "restart", "logs", "clean")]
    [string]$Action = "build",
    
    [Parameter(Mandatory=$false)]
    [switch]$NoBuild,
    
    [Parameter(Mandatory=$false)]
    [switch]$Force
)

# Configuration
$PROJECT_NAME = "nsm"
$COMPOSE_FILES = @{
    "dev" = "docker-compose.dev.yml"
    "prod" = "docker-compose.prod.yml"
    "main" = "docker-compose.yml"
}

# Colors for output
$RED = "`e[31m"
$GREEN = "`e[32m"
$YELLOW = "`e[33m"
$BLUE = "`e[34m"
$RESET = "`e[0m"

function Write-ColorOutput {
    param([string]$Message, [string]$Color = $RESET)
    Write-Host "${Color}${Message}${RESET}"
}

function Test-DockerRunning {
    try {
        docker info | Out-Null
        return $true
    }
    catch {
        Write-ColorOutput "Error: Docker is not running or not accessible" $RED
        return $false
    }
}

function Test-ComposeFile {
    param([string]$File)
    if (-not (Test-Path $File)) {
        Write-ColorOutput "Error: Docker Compose file '$File' not found" $RED
        return $false
    }
    return $true
}

function Invoke-ContainerBuild {
    param([string]$ComposeFile)
    
    Write-ColorOutput "Building containers using $ComposeFile..." $BLUE
    
    if ($Force) {
        docker-compose -p $PROJECT_NAME -f $ComposeFile build --no-cache --pull
    } else {
        docker-compose -p $PROJECT_NAME -f $ComposeFile build
    }
    
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Build completed successfully" $GREEN
    } else {
        Write-ColorOutput "Build failed" $RED
        exit 1
    }
}

function Start-Containers {
    param([string]$ComposeFile)
    
    Write-ColorOutput "Starting containers using $ComposeFile..." $BLUE
    
    if (-not $NoBuild) {
        Invoke-ContainerBuild $ComposeFile
    }
    
    docker-compose -f $ComposeFile up -d
    
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Containers started successfully" $GREEN
        docker-compose -f $ComposeFile ps
    } else {
        Write-ColorOutput "Failed to start containers" $RED
        exit 1
    }
}

function Stop-Containers {
    param([string]$ComposeFile)
    
    Write-ColorOutput "Stopping containers using $ComposeFile..." $BLUE
    docker-compose -f $ComposeFile down
    
    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Containers stopped successfully" $GREEN
    } else {
        Write-ColorOutput "Failed to stop containers" $RED
    }
}

function Restart-Containers {
    param([string]$ComposeFile)
    
    Write-ColorOutput "Restarting containers using $ComposeFile..." $BLUE
    Stop-Containers $ComposeFile
    Start-Containers $ComposeFile
}

function Show-Logs {
    param([string]$ComposeFile)
    
    Write-ColorOutput "Showing logs for $ComposeFile..." $BLUE
    docker-compose -f $ComposeFile logs -f --tail=100
}

function Clear-DockerResources {
    Write-ColorOutput "Cleaning up Docker resources..." $YELLOW
    
    if ($Force) {
        Write-ColorOutput "Performing aggressive cleanup..." $YELLOW
        docker system prune -af --volumes
        docker network prune -f
        docker volume prune -f
    } else {
        docker system prune -f
    }
    
    Write-ColorOutput "Cleanup completed" $GREEN
}

# Main execution
Write-ColorOutput "Network Security Monitor - Docker Management Script" $BLUE
Write-ColorOutput "Environment: $Environment | Action: $Action" $BLUE

# Check if Docker is running
if (-not (Test-DockerRunning)) {
    exit 1
}

# Determine which compose file to use
$ComposeFile = switch ($Environment) {
    "dev" { $COMPOSE_FILES["dev"] }
    "prod" { $COMPOSE_FILES["prod"] }
    "all" { $COMPOSE_FILES["main"] }
    default { $COMPOSE_FILES["main"] }
}

# Validate compose file exists
if (-not (Test-ComposeFile $ComposeFile)) {
    exit 1
}

# Execute the requested action
switch ($Action) {
    "build" {
        Invoke-ContainerBuild $ComposeFile
    }
    "up" {
        Start-Containers $ComposeFile
    }
    "down" {
        Stop-Containers $ComposeFile
    }
    "restart" {
        Restart-Containers $ComposeFile
    }
    "logs" {
        Show-Logs $ComposeFile
    }
    "clean" {
        Clear-DockerResources
    }
    default {
        Write-ColorOutput "Unknown action: $Action" $RED
        exit 1
    }
}

Write-ColorOutput "Script completed successfully" $GREEN
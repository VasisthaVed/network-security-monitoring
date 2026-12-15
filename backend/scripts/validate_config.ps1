# Configuration validation script wrapper for Windows

param(
    [string]$EnvFile = ".env",
    [switch]$Verbose,
    [switch]$CheckEnvFile
)

# Get script directory and backend directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Split-Path -Parent $ScriptDir

# Change to backend directory
Set-Location $BackendDir

# Check if Python is available
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    if (-not (Get-Command python3 -ErrorAction SilentlyContinue)) {
        Write-Error "Error: Python is not installed or not in PATH"
        exit 1
    }
    $PythonCmd = "python3"
} else {
    $PythonCmd = "python"
}

# Check if virtual environment should be activated
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..."
    & "venv\Scripts\Activate.ps1"
} elseif (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..."
    & ".venv\Scripts\Activate.ps1"
}

# Build arguments
$ScriptArguments = @("scripts\validate_config.py")
if ($EnvFile -ne ".env") {
    $ScriptArguments += "--env-file", $EnvFile
}
if ($Verbose) {
    $ScriptArguments += "--verbose"
}
if ($CheckEnvFile) {
    $ScriptArguments += "--check-env-file"
}

# Run the validation script
Write-Host "Running configuration validation..."
& $PythonCmd @ScriptArguments

# Exit with the same code as the Python script
exit $LASTEXITCODE
# Cleanup script for Windows

# Remove Python cache files
Remove-Item -Path ".\**\__pycache__" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ".\**\*.pyc" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ".\**\*.pyo" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ".\**\*.pyd" -Recurse -Force -ErrorAction SilentlyContinue

# Remove virtual environment
if (Test-Path ".\venv") {
    Remove-Item -Path ".\venv" -Recurse -Force
}

# Remove IDE specific files
Remove-Item -Path ".\.vscode" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "\.idea" -Recurse -Force -ErrorAction SilentlyContinue

# Remove log files
Remove-Item -Path ".\*.log" -Force -ErrorAction SilentlyContinue

# Remove Python build files
Remove-Item -Path ".\build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ".\dist" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ".\*.egg-info" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Cleanup completed!"

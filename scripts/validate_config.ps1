# Configuration Validation Script for Windows PowerShell
# 
# This script validates environment configuration files for the Network Security Monitor.
# It provides similar functionality to the Python version but runs natively on Windows.
#
# Usage:
#   .\scripts\validate_config.ps1
#   .\scripts\validate_config.ps1 -Verbose
#   .\scripts\validate_config.ps1 -EnvFile ".env.production"

param(
    [string]$EnvFile = ".env",
    [string]$BackendEnv = "backend\.env",
    [string]$FrontendEnv = "frontend\.env",
    [switch]$Verbose,
    [switch]$Json
)

# Configuration validation class
class ConfigValidator {
    [System.Collections.ArrayList]$Errors
    [System.Collections.ArrayList]$Warnings
    [System.Collections.ArrayList]$Info
    
    ConfigValidator() {
        $this.Errors = @()
        $this.Warnings = @()
        $this.Info = @()
    }
    
    [hashtable] ValidateEnvFile([string]$FilePath, [string[]]$RequiredVars) {
        $result = @{
            file = $FilePath
            status = "valid"
            errors = @()
            warnings = @()
            variables = @{}
        }
        
        if (-not (Test-Path $FilePath)) {
            $result.status = "error"
            $result.errors += "Environment file not found: $FilePath"
            return $result
        }
        
        try {
            $content = Get-Content $FilePath -ErrorAction Stop
            $lineNum = 0
            
            foreach ($line in $content) {
                $lineNum++
                $line = $line.Trim()
                
                if ($line -and -not $line.StartsWith('#') -and $line.Contains('=')) {
                    $parts = $line.Split('=', 2)
                    if ($parts.Length -eq 2) {
                        $key = $parts[0].Trim()
                        $value = $parts[1].Trim()
                        $result.variables[$key] = $value
                    }
                }
            }
        }
        catch {
            $result.status = "error"
            $result.errors += "Error reading file ${FilePath}: $($_.Exception.Message)"
            return $result
        }
        
        # Check required variables
        foreach ($var in $RequiredVars) {
            if (-not $result.variables.ContainsKey($var)) {
                $result.errors += "Missing required variable: $var"
            }
            elseif (-not $result.variables[$var] -or $result.variables[$var] -in @('', '""', "''")) {
                $result.errors += "Required variable $var is empty"
            }
        }
        
        # Validate specific variables
        $this.ValidateSpecificVariables($result.variables, $result.errors, $result.warnings)
        
        # Check for default/insecure values
        $this.CheckDefaultValues($result.variables, $result.warnings)
        
        if ($result.errors.Count -gt 0) {
            $result.status = "error"
        }
        elseif ($result.warnings.Count -gt 0) {
            $result.status = "warning"
        }
        
        return $result
    }
    
    [void] ValidateSpecificVariables([hashtable]$Variables, [System.Collections.ArrayList]$Errors, [System.Collections.ArrayList]$Warnings) {
        # Validate SECRET_KEY
        if ($Variables.ContainsKey('SECRET_KEY')) {
            $secretKey = $Variables['SECRET_KEY'].Trim('"', "'")
            if ($secretKey.Length -lt 32) {
                $Errors.Add("SECRET_KEY must be at least 32 characters long") | Out-Null
            }
            if ($secretKey -in @('your-secret-key-here', 'dev-secret-key-change-in-production-min-32-chars')) {
                $Warnings.Add("SECRET_KEY is using a default value - change it for security") | Out-Null
            }
        }
        
        # Validate JWT_SECRET_KEY
        if ($Variables.ContainsKey('JWT_SECRET_KEY')) {
            $jwtKey = $Variables['JWT_SECRET_KEY'].Trim('"', "'")
            if ($jwtKey.Length -lt 32) {
                $Errors.Add("JWT_SECRET_KEY must be at least 32 characters long") | Out-Null
            }
            if ($jwtKey -eq 'CHANGE-THIS-JWT-SECRET-KEY-32-CHARS') {
                $Warnings.Add("JWT_SECRET_KEY is using default value - change it for security") | Out-Null
            }
        }
        
        # Validate environment
        $envVar = $Variables['ENVIRONMENT'] ?? $Variables['APP_ENV']
        if ($envVar -and $envVar -notin @('development', 'staging', 'production')) {
            $Errors.Add("Invalid environment value: $envVar. Must be development, staging, or production") | Out-Null
        }
        
        # Validate ports
        $portVars = @('POSTGRES_PORT', 'REDIS_PORT', 'RABBITMQ_PORT')
        foreach ($portVar in $portVars) {
            if ($Variables.ContainsKey($portVar)) {
                try {
                    $port = [int]$Variables[$portVar]
                    if ($port -lt 1 -or $port -gt 65535) {
                        $Errors.Add("Invalid port ${portVar}: $port. Must be between 1 and 65535") | Out-Null
                    }
                }
                catch {
                    $Errors.Add("Invalid port ${portVar}: $($Variables[$portVar]). Must be a number") | Out-Null
                }
            }
        }
        
        # Validate database configuration
        $dbVars = @('POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB')
        $dbPresent = $false
        foreach ($var in $dbVars) {
            if ($Variables.ContainsKey($var)) {
                $dbPresent = $true
                break
            }
        }
        
        if ($dbPresent) {
            foreach ($var in $dbVars) {
                if (-not $Variables.ContainsKey($var) -or -not $Variables[$var]) {
                    $Errors.Add("Database configuration incomplete: missing $var") | Out-Null
                }
            }
        }
        
        # Validate CORS origins format
        if ($Variables.ContainsKey('CORS_ORIGINS')) {
            $corsOrigins = $Variables['CORS_ORIGINS']
            if ($corsOrigins.StartsWith('[') -and $corsOrigins.EndsWith(']')) {
                try {
                    $corsOrigins | ConvertFrom-Json | Out-Null
                }
                catch {
                    $Errors.Add("CORS_ORIGINS must be valid JSON array format") | Out-Null
                }
            }
            elseif ($corsOrigins.Contains(',')) {
                $Warnings.Add("CORS_ORIGINS should use JSON array format: [`"url1`",`"url2`"]") | Out-Null
            }
        }
        
        # Validate log level
        if ($Variables.ContainsKey('LOG_LEVEL')) {
            $logLevel = $Variables['LOG_LEVEL'].ToUpper()
            $validLevels = @('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
            if ($logLevel -notin $validLevels) {
                $Errors.Add("Invalid LOG_LEVEL: $logLevel. Must be one of $($validLevels -join ', ')") | Out-Null
            }
        }
        
        # Validate boolean values
        $boolVars = @('DEBUG', 'ENABLE_ML_DETECTION', 'ENABLE_THREAT_INTEL', 'PACKET_CAPTURE_ENABLED')
        foreach ($boolVar in $boolVars) {
            if ($Variables.ContainsKey($boolVar)) {
                $value = $Variables[$boolVar].ToLower()
                if ($value -notin @('true', 'false', '1', '0', 'yes', 'no')) {
                    $Warnings.Add("$boolVar should be true/false, got: $($Variables[$boolVar])") | Out-Null
                }
            }
        }
        
        # Validate React app variables
        $reactVars = $Variables.Keys | Where-Object { $_.StartsWith('REACT_APP_') }
        if ($reactVars) {
            $requiredReactVars = @('REACT_APP_API_URL', 'REACT_APP_WS_URL', 'REACT_APP_ENVIRONMENT')
            foreach ($var in $requiredReactVars) {
                if (-not $Variables.ContainsKey($var)) {
                    $Warnings.Add("Frontend configuration missing recommended variable: $var") | Out-Null
                }
            }
        }
    }
    
    [void] CheckDefaultValues([hashtable]$Variables, [System.Collections.ArrayList]$Warnings) {
        $defaultValues = @{
            'SECRET_KEY' = @('your-secret-key-here', 'dev-secret-key-change-in-production-min-32-chars')
            'JWT_SECRET_KEY' = @('CHANGE-THIS-JWT-SECRET-KEY-32-CHARS')
            'POSTGRES_PASSWORD' = @('postgres', 'password', '123456')
            'RABBITMQ_DEFAULT_PASS' = @('guest', 'password', 'rabbitmq')
            'REDIS_PASSWORD' = @('password', 'redis')
            'GRAFANA_ADMIN_PASSWORD' = @('admin', 'password', 'grafana')
        }
        
        foreach ($var in $defaultValues.Keys) {
            if ($Variables.ContainsKey($var) -and $Variables[$var] -in $defaultValues[$var]) {
                $Warnings.Add("$var is using a default/insecure value - change it for security") | Out-Null
            }
        }
        
        # Check for production-specific issues
        $env = ($Variables['ENVIRONMENT'] ?? $Variables['APP_ENV'] ?? '').ToLower()
        if ($env -eq 'production') {
            if ($Variables['DEBUG'] -and $Variables['DEBUG'].ToLower() -in @('true', '1', 'yes')) {
                $Warnings.Add("DEBUG mode is enabled in production environment") | Out-Null
            }
            
            if (-not $Variables['SENTRY_DSN']) {
                $Warnings.Add("SENTRY_DSN not configured for production error tracking") | Out-Null
            }
        }
    }
    
    [hashtable] ValidateAllConfigs([string]$RootEnv, [string]$BackendEnv, [string]$FrontendEnv) {
        $results = @{
            overall_status = "valid"
            files = @{}
            summary = @{
                total_errors = 0
                total_warnings = 0
                files_checked = 0
                files_missing = 0
            }
        }
        
        # Define required variables for each file
        $configSpecs = @{
            $RootEnv = @{
                required = @('APP_ENV', 'SECRET_KEY', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB', 'JWT_SECRET_KEY')
                description = 'Docker Compose configuration'
            }
            $BackendEnv = @{
                required = @('SECRET_KEY', 'POSTGRES_SERVER', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB')
                description = 'Backend API configuration'
            }
            $FrontendEnv = @{
                required = @('REACT_APP_API_URL', 'REACT_APP_ENVIRONMENT')
                description = 'Frontend application configuration'
            }
        }
        
        # Validate each configuration file
        foreach ($filePath in $configSpecs.Keys) {
            $spec = $configSpecs[$filePath]
            $result = $this.ValidateEnvFile($filePath, $spec.required)
            $result.description = $spec.description
            $results.files[$filePath] = $result
            $results.summary.files_checked++
            
            if ($result.status -eq "error") {
                $results.overall_status = "error"
                if ($result.errors -match "not found") {
                    $results.summary.files_missing++
                }
            }
            elseif ($result.status -eq "warning" -and $results.overall_status -eq "valid") {
                $results.overall_status = "warning"
            }
            
            $results.summary.total_errors += $result.errors.Count
            $results.summary.total_warnings += $result.warnings.Count
        }
        
        return $results
    }
    
    [void] PrintResults([hashtable]$Results, [bool]$Verbose) {
        Write-Host "=" * 80
        Write-Host "CONFIGURATION VALIDATION RESULTS"
        Write-Host "=" * 80
        
        # Overall status with colors
        $status = $Results.overall_status.ToUpper()
        switch ($status) {
            "VALID" { Write-Host "`nOverall Status: " -NoNewline; Write-Host $status -ForegroundColor Green }
            "WARNING" { Write-Host "`nOverall Status: " -NoNewline; Write-Host $status -ForegroundColor Yellow }
            "ERROR" { Write-Host "`nOverall Status: " -NoNewline; Write-Host $status -ForegroundColor Red }
        }
        
        # Summary
        $summary = $Results.summary
        Write-Host "`nSummary:"
        Write-Host "  Files checked: $($summary.files_checked)"
        Write-Host "  Files missing: $($summary.files_missing)"
        Write-Host "  Total errors: $($summary.total_errors)"
        Write-Host "  Total warnings: $($summary.total_warnings)"
        
        # File details
        Write-Host "`nFile Details:"
        Write-Host "-" * 80
        
        foreach ($filePath in $Results.files.Keys) {
            $result = $Results.files[$filePath]
            $statusSymbol = switch ($result.status) {
                "valid" { "✓" }
                "warning" { "⚠" }
                "error" { "✗" }
                default { "?" }
            }
            
            Write-Host "`n$statusSymbol $filePath ($($result.description))"
            Write-Host "   Status: $($result.status.ToUpper())"
            
            if ($result.errors.Count -gt 0) {
                Write-Host "   Errors ($($result.errors.Count)):" -ForegroundColor Red
                foreach ($error in $result.errors) {
                    Write-Host "     • $error" -ForegroundColor Red
                }
            }
            
            if ($result.warnings.Count -gt 0) {
                Write-Host "   Warnings ($($result.warnings.Count)):" -ForegroundColor Yellow
                foreach ($warning in $result.warnings) {
                    Write-Host "     • $warning" -ForegroundColor Yellow
                }
            }
            
            if ($Verbose -and $result.variables.Count -gt 0) {
                Write-Host "   Variables ($($result.variables.Count)):"
                foreach ($var in ($result.variables.Keys | Sort-Object)) {
                    $value = $result.variables[$var]
                    # Mask sensitive values
                    if ($var.ToUpper() -match "(PASSWORD|SECRET|KEY|TOKEN)") {
                        $displayValue = if ($value) { "*" * [Math]::Min($value.Length, 8) } else { "(empty)" }
                    }
                    else {
                        $displayValue = if ($value.Length -gt 50) { $value.Substring(0, 50) + "..." } else { $value }
                    }
                    Write-Host "     $var=$displayValue"
                }
            }
        }
        
        # Recommendations
        if ($Results.overall_status -ne "valid") {
            Write-Host "`nRecommendations:"
            Write-Host "-" * 80
            
            if ($summary.files_missing -gt 0) {
                Write-Host "• Copy .env.example files to create missing configuration files"
                Write-Host "  Copy-Item .env.example .env"
                Write-Host "  Copy-Item backend\.env.example backend\.env"
                Write-Host "  Copy-Item frontend\.env.example frontend\.env"
            }
            
            if ($summary.total_errors -gt 0) {
                Write-Host "• Fix all configuration errors before starting services"
                Write-Host "• Check the CONFIGURATION.md file for detailed guidance"
            }
            
            if ($summary.total_warnings -gt 0) {
                Write-Host "• Review and address configuration warnings"
                Write-Host "• Change default passwords and secret keys"
                Write-Host "• Configure production-specific settings"
            }
        }
        
        Write-Host "`n$("=" * 80)"
    }
}

# Main execution
try {
    $validator = [ConfigValidator]::new()
    $results = $validator.ValidateAllConfigs($EnvFile, $BackendEnv, $FrontendEnv)
    
    if ($Json) {
        $results | ConvertTo-Json -Depth 10
    }
    else {
        $validator.PrintResults($results, $Verbose)
    }
    
    # Exit with appropriate code
    switch ($results.overall_status) {
        "error" { exit 1 }
        "warning" { exit 2 }
        default { exit 0 }
    }
}
catch {
    Write-Error "Configuration validation failed: $($_.Exception.Message)"
    exit 1
}
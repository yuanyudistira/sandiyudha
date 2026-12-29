<#
.SYNOPSIS
    Installs the SandiRaksa SDK with SHA-256 verification.

.DESCRIPTION
    F1B1-008: Reproducible SDK Dependency Installation.
    
    This script documents and automates the SDK installation procedure:
    1. Locates or builds the SDK wheel
    2. Verifies SHA-256 checksum
    3. Installs with --no-deps to avoid unintended dependency changes
    
    The SDK is NOT published to PyPI. Local wheel installation is required.

.PARAMETER WheelPath
    Path to the SDK wheel file. If not provided, looks in standard locations.

.PARAMETER SkipVerify
    Skip SHA-256 verification (NOT recommended for production).

.PARAMETER Force
    Force reinstallation even if SDK is already installed.

.EXAMPLE
    .\install-sdk.ps1 -WheelPath .\sandiraksa-1.1.0.dev2-py3-none-any.whl

.EXAMPLE
    .\install-sdk.ps1 -Force
#>

param(
    [string]$WheelPath,
    [switch]$SkipVerify,
    [switch]$Force
)

# =============================================================================
# SDK Version Configuration
# =============================================================================

# IMPORTANT: Update these values when SDK version changes
$SDK_VERSION = "1.1.0.dev2"
$SDK_COMMIT = "HEAD"  # To be updated with actual commit SHA
$SDK_WHEEL_SHA256 = ""  # To be filled after wheel is built

# Expected wheel filename
$EXPECTED_WHEEL_NAME = "sandiraksa-$SDK_VERSION-py3-none-any.whl"

# Standard search paths for the wheel
$SEARCH_PATHS = @(
    ".",
    "..\sandiraksa\dist",
    "..\..\sandiraksa\.worktrees\headless-privacy-sdk\dist",
    "$env:USERPROFILE\Downloads"
)

# =============================================================================
# Functions
# =============================================================================

function Write-Step {
    param([string]$Message)
    Write-Host "`n[*] $Message" -ForegroundColor Cyan
}

function Write-Success {
    param([string]$Message)
    Write-Host "[✓] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[!] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[✗] $Message" -ForegroundColor Red
}

function Get-FileSHA256 {
    param([string]$FilePath)
    $hash = Get-FileHash -Path $FilePath -Algorithm SHA256
    return $hash.Hash.ToLower()
}

function Find-SDKWheel {
    Write-Step "Searching for SDK wheel: $EXPECTED_WHEEL_NAME"
    
    foreach ($path in $SEARCH_PATHS) {
        $fullPath = Join-Path $path $EXPECTED_WHEEL_NAME
        if (Test-Path $fullPath) {
            $resolvedPath = Resolve-Path $fullPath
            Write-Success "Found wheel at: $resolvedPath"
            return $resolvedPath.Path
        }
    }
    
    # Also try wildcard search
    foreach ($path in $SEARCH_PATHS) {
        $pattern = Join-Path $path "sandiraksa-*.whl"
        $wheels = Get-ChildItem -Path $pattern -ErrorAction SilentlyContinue
        if ($wheels) {
            foreach ($wheel in $wheels) {
                Write-Warning "Found wheel: $($wheel.FullName)"
                if ($wheel.Name -eq $EXPECTED_WHEEL_NAME) {
                    Write-Success "Exact version match"
                    return $wheel.FullPath
                }
            }
            Write-Warning "Found wheel(s) but version may not match expected: $SDK_VERSION"
            return $wheels[0].FullPath
        }
    }
    
    return $null
}

function Test-SDKInstalled {
    try {
        $result = python -c "from sandiraksa.sdk import TextPrivacyEngine; print('OK')" 2>&1
        return $result -eq "OK"
    } catch {
        return $false
    }
}

function Get-InstalledSDKVersion {
    try {
        $version = python -c "import sandiraksa; print(sandiraksa.__version__)" 2>&1
        return $version
    } catch {
        return $null
    }
}

# =============================================================================
# Main Script
# =============================================================================

Write-Host @"
========================================
SandiRaksa SDK Installation Script
F1B1-008: Reproducible SDK Dependency
========================================
SDK Version: $SDK_VERSION
Source Commit: $SDK_COMMIT
"@

# Check if already installed
if (-not $Force) {
    if (Test-SDKInstalled) {
        $installedVersion = Get-InstalledSDKVersion
        Write-Success "SDK already installed (version: $installedVersion)"
        
        if ($installedVersion -eq $SDK_VERSION) {
            Write-Host "Use -Force to reinstall"
            exit 0
        } else {
            Write-Warning "Installed version ($installedVersion) differs from expected ($SDK_VERSION)"
        }
    }
}

# Find wheel file
if ($WheelPath) {
    if (-not (Test-Path $WheelPath)) {
        Write-Error "Wheel file not found: $WheelPath"
        exit 1
    }
    $wheelFile = Resolve-Path $WheelPath
} else {
    $wheelFile = Find-SDKWheel
    if (-not $wheelFile) {
        Write-Error "SDK wheel not found. Please provide -WheelPath or build the wheel:"
        Write-Host @"

Build instructions:
  cd ../sandiraksa
  pip install build
  python -m build
  
Then run:
  .\install-sdk.ps1 -WheelPath ..\sandiraksa\dist\$EXPECTED_WHEEL_NAME
"@
        exit 1
    }
}

Write-Step "Using wheel: $wheelFile"

# Verify SHA-256
if ($SDK_WHEEL_SHA256 -and -not $SkipVerify) {
    Write-Step "Verifying SHA-256 checksum..."
    $actualHash = Get-FileSHA256 -FilePath $wheelFile
    
    if ($actualHash -eq $SDK_WHEEL_SHA256) {
        Write-Success "SHA-256 verified: $actualHash"
    } else {
        Write-Error "SHA-256 mismatch!"
        Write-Host "Expected: $SDK_WHEEL_SHA256"
        Write-Host "Actual:   $actualHash"
        Write-Host ""
        Write-Warning "This may indicate a modified or different wheel."
        Write-Host "If you trust this wheel, use -SkipVerify (NOT recommended)"
        exit 1
    }
} elseif ($SkipVerify) {
    Write-Warning "SHA-256 verification skipped (NOT recommended for production)"
} else {
    Write-Warning "No SHA-256 configured for verification"
    $actualHash = Get-FileSHA256 -FilePath $wheelFile
    Write-Host "Wheel SHA-256: $actualHash"
    Write-Host "Update `$SDK_WHEEL_SHA256 in this script for future verification"
}

# Install wheel
Write-Step "Installing SDK wheel..."
$installArgs = @("pip", "install", $wheelFile)

if ($Force) {
    $installArgs += "--force-reinstall"
}

# Use --no-deps to avoid pulling unexpected dependencies
# User should install base dependencies separately via requirements or pyproject.toml
$installArgs += "--no-deps"

Write-Host "Running: python -m $($installArgs -join ' ')"
$result = & python -m @installArgs

if ($LASTEXITCODE -ne 0) {
    Write-Error "Installation failed"
    exit 1
}

# Verify installation
Write-Step "Verifying installation..."
if (Test-SDKInstalled) {
    $installedVersion = Get-InstalledSDKVersion
    Write-Success "SDK installed successfully (version: $installedVersion)"
    
    # Test basic functionality
    Write-Step "Testing SDK functionality..."
    $testResult = python -c @"
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy, ProtectionResult
policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)
result = engine.protect('test@example.com')
assert isinstance(result, ProtectionResult), 'Protection failed'
print('SDK functional test: PASSED')
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success $testResult
    } else {
        Write-Warning "Functional test failed: $testResult"
        Write-Host "SDK may require additional dependencies (spaCy model, etc.)"
    }
} else {
    Write-Error "Installation verification failed"
    exit 1
}

Write-Host @"

========================================
Installation Complete
========================================
SDK Version: $installedVersion
Wheel: $wheelFile

Next steps:
1. Download spaCy model if not already installed:
   python -m spacy download en_core_web_sm

2. Verify SDK works in your environment:
   python -c "from sandiraksa.sdk import TextPrivacyEngine; print('OK')"

3. Run integration tests:
   pytest tests/integration/test_protected_http_mission.py -v
"@

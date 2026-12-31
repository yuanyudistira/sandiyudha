# The only process handle belongs to the foreground launcher.
# Closing stdin lets the launcher finish its finally block.
if (-not [Console]::IsInputRedirected) {
    Write-Host 'Press Enter in the console running Start-Gateway.ps1, or close the Personal Review window.'
}

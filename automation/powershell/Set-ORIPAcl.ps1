# ORIP AGDLP Permission Deployment Script
# Purpose:
#   - Disable inheritance
#   - Remove broad access groups
#   - Apply Domain Local resource groups
#   - Standardize NTFS permissions across ORIP file shares

$Folders = @(
    "Council",
    "Gondor",
    "Hobbiton",
    "Rivendell",
    "Rohan",
    "Mordor"
)

foreach ($Folder in $Folders)
{
    $Path = "C:\Shares\$Folder"

    if (-not (Test-Path $Path))
    {
        Write-Host "$Path does not exist. Skipping..." -ForegroundColor Red
        continue
    }

    Write-Host "Processing $Folder..." -ForegroundColor Cyan

    # Disable inheritance
    icacls $Path /inheritance:d

    # Remove broad permissions
    icacls $Path /remove "Users"
    icacls $Path /remove "Authenticated Users"
    icacls $Path /remove "Everyone"

    # Apply RW group
    $RW = "MIDDLEEARTH\DL_FS_${Folder}_RW"
    icacls $Path /grant "${RW}:(OI)(CI)(M)"

    # Council does not currently use RO access
    if ($Folder -ne "Council")
    {
        $RO = "MIDDLEEARTH\DL_FS_${Folder}_RO"
        icacls $Path /grant "${RO}:(OI)(CI)(RX)"
    }

    Write-Host "$Folder Complete" -ForegroundColor Green
}

Write-Host ""
Write-Host "ORIP AGDLP Permissions Applied" -ForegroundColor Yellow

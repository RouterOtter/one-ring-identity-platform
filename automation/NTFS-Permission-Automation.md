# 🤖 NTFS Permission Automation

This document details the first PowerShell automation implemented in the One Ring Identity Platform (ORIP).

The goal of this automation is to standardize NTFS permissions across file shares while enforcing the AGDLP model.

---

## Overview

Manual permission assignment is effective for a small number of resources but becomes difficult to maintain as the environment grows.

To address this, PowerShell automation was introduced to:

- Disable inherited permissions
- Remove broad access groups
- Apply Domain Local resource groups
- Standardize ACL assignments
- Support RBAC and AGDLP implementation

---

## Objectives

### Administrative Goals

```text
Automation
Consistency
Repeatability
Auditability
Scalability
```

### Security Goals

```text
Least Privilege
Role-Based Access Control
Permission Standardization
Reduced Misconfiguration Risk
```

---

## Script

### Set-ORIPAcl.ps1

```powershell
# # ORIP AGDLP Permission Deployment Script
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
```

---

## Share Targets

The script currently manages:

```text
Council
Gondor
Hobbiton
Mordor
Rivendell
Rohan
```

---

## AGDLP Alignment

The script supports Microsoft's AGDLP methodology.

```text
Account
    ↓
Role Group
    ↓
Domain Local Group
    ↓
Permissions
```

Example:

```text
Frodo
    ↓
SG_ROLE_CITIZEN
    ↓
DL_FS_HOBBITON_RO
    ↓
Read Access
    ↓
\\ME-FS01\Hobbiton
```

---

## Execution Evidence

### Script Execution

> <img width="1194" height="681" alt="Screenshot 2026-12-01 095012" src="https://github.com/user-attachments/assets/841b23fd-e03c-44f4-9834-cc01380df582" />


Example:

```text
Processing Gondor...
Gondor Complete

Processing Hobbiton...
Hobbiton Complete
```

---

## Validation Evidence

### ACL Verification

<img width="1110" height="609" alt="validation" src="https://github.com/user-attachments/assets/d09d9c73-286a-493c-a66a-77fb4b1ba042" />

### Future Validation Platform

A dedicated domain-joined workstation will be deployed to support end-user access testing.

Planned system:

```text
SHIRE-WS01
```

Purpose:

- End-user access validation
- RBAC testing
- AGDLP verification
- Identity lifecycle demonstrations
```





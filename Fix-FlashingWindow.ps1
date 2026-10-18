#Requires -Version 5.1
<#
.SYNOPSIS
    Diagnoses and fixes the flashing Git/CMD window issue on Windows.

.DESCRIPTION
    1. Ensures the SYSTEM environment variable OPENCODE_TERMINAL exists
       (creates it with the value "powershell.exe" when missing).
    2. Safely clears %USERPROFILE%\.cache\opencode if it exists.
    3. Repoints the SYSTEM PATH entry "...\Git\bin" to "...\Git\cmd"
       (the bin folder contains the sh.exe toolchain that flashes console
       windows; the cmd folder only contains the git.exe shim).

.PARAMETER SkipCacheCleanup
    Diagnose only: report on the cache folder but do not delete anything.

.EXAMPLE
    .\Fix-FlashingWindow.ps1

.EXAMPLE
    .\Fix-FlashingWindow.ps1 -WhatIf

.NOTES
    Steps 1 and 3 write to HKLM and therefore require an elevated
    (Administrator) PowerShell window. Step 2 runs unelevated as well.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$SkipCacheCleanup
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# --- Constants -------------------------------------------------------------
$EnvVarName      = 'OPENCODE_TERMINAL'
$DefaultTerminal = 'powershell.exe'
$CacheRelPath    = '.cache\opencode'
$GitBinDir       = 'C:\Program Files\Git\bin'
$GitCmdDir       = 'C:\Program Files\Git\cmd'
$EnvKeyPath      = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'

# --- Helpers ---------------------------------------------------------------
function Test-IsAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Reads a machine-level value straight from the registry, unexpanded, and
# reports its ValueKind so we can write it back without changing the type
# (Path is REG_EXPAND_SZ and must stay that way).
function Get-MachineEnvironmentValue {
    param([Parameter(Mandatory)][string]$Name)

    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($EnvKeyPath, $false)
    try {
        if ($key.GetValueNames() -notcontains $Name) { return $null }
        [pscustomobject]@{
            Value = $key.GetValue($Name, $null,
                [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            Kind  = $key.GetValueKind($Name)
        }
    }
    finally { $key.Close() }
}

function Set-MachineEnvironmentValue {
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][AllowEmptyString()][string]$Value,
        [Parameter(Mandatory)][Microsoft.Win32.RegistryValueKind]$Kind
    )

    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($EnvKeyPath, $true)
    try { $key.SetValue($Name, $Value, $Kind) }
    finally { $key.Close() }
}

# Tells Explorer and already-running apps to reload their environment block.
function Send-EnvironmentChangeNotification {
    if (-not ('Win32.Native' -as [type])) {
        Add-Type -Namespace Win32 -Name Native -MemberDefinition @'
[DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
public static extern IntPtr SendMessageTimeout(
    IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam,
    uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
'@
    }
    $result = [UIntPtr]::Zero
    [void][Win32.Native]::SendMessageTimeout(
        [IntPtr]0xFFFF,      # HWND_BROADCAST
        0x1A,                # WM_SETTINGCHANGE
        [UIntPtr]::Zero,
        'Environment',
        0x0002,              # SMTO_ABORTIFHUNG
        5000,
        [ref]$result)
}

function ConvertTo-NormalizedDirectory {
    param([string]$Path)

    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    $expanded = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
    return $expanded.TrimEnd('\')
}

function Get-DirectorySize {
    param([Parameter(Mandatory)][string]$Path)

    $files = @(Get-ChildItem -LiteralPath $Path -Force -Recurse -File -ErrorAction SilentlyContinue)
    if ($files.Count -eq 0) { return [int64]0 }
    $sum = ($files | Measure-Object -Property Length -Sum).Sum
    if ($null -eq $sum) { return [int64]0 }
    return [int64]$sum
}

# Deletes every child of $Path (the folder itself is kept) while refusing to
# touch anything that is not exactly %USERPROFILE%\.cache\opencode.
function Clear-DirectorySafely {
    param([Parameter(Mandatory)][string]$Path)

    $full         = [System.IO.Path]::GetFullPath($Path).TrimEnd('\')
    $expected     = [System.IO.Path]::GetFullPath(
                        (Join-Path $env:USERPROFILE $CacheRelPath)).TrimEnd('\')
    $profileRoot  = [System.IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\')

    if ($full -ne $expected) {
        throw "Refusing to touch '$full' - expected '$expected'."
    }
    if (-not $full.StartsWith($profileRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to touch '$full' - outside of the user profile '$profileRoot'."
    }
    if ($full -match '[\*\?]') {
        throw "Refusing to touch '$full' - contains wildcard characters."
    }
    if (-not (Test-Path -LiteralPath $full -PathType Container)) {
        Write-Host "      (nothing to clean: '$full' does not exist)"
        return $false
    }

    $sizeBytes = Get-DirectorySize -Path $full
    Write-Host ("      Found '{0}' ({1:N1} MB)" -f $full, ($sizeBytes / 1MB))

    if ($PSCmdlet.ShouldProcess($full, 'Clear all contents')) {
        # Three passes: clear attributes -> delete children -> verify.
        # Retries work around the classic intermittent -Recurse failure.
        for ($attempt = 1; $attempt -le 3; $attempt++) {
            Get-ChildItem -LiteralPath $full -Force -Recurse -ErrorAction SilentlyContinue |
                ForEach-Object {
                    try {
                        $_.Attributes = $_.Attributes -band `
                            (-bnot [System.IO.FileAttributes]::ReadOnly)
                    } catch { }
                }

            Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue |
                ForEach-Object {
                    Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
                }

            $leftover = @(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue)
            if ($leftover.Count -eq 0) { break }
            Start-Sleep -Milliseconds (250 * $attempt)
        }

        # Last resort for stubborn handles: the built-in `rd` command.
        if (@(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue).Count -gt 0) {
            & cmd.exe /d /c "rd /s /q `"$full`"" 2>$null
            if (-not (Test-Path -LiteralPath $full)) {
                New-Item -ItemType Directory -Path $full -Force | Out-Null
            }
        }

        $remaining = @(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue)
        if ($remaining.Count -eq 0) {
            Write-Host "      Cache cleared successfully." -ForegroundColor Green
            return $true
        }
        Write-Warning ("{0} item(s) could not be removed (likely locked by a running process)." -f $remaining.Count)
    }
    return $false
}

# --- Startup checks --------------------------------------------------------
$isAdmin = Test-IsAdministrator
$envChanged   = $false
$actionsTaken = New-Object System.Collections.Generic.List[string]

Write-Host ''
Write-Host '=== Git/CMD flashing-window fixer ===' -ForegroundColor White
Write-Host "Elevated (Administrator): $isAdmin"
if (-not $isAdmin) {
    Write-Warning 'Not running as Administrator: steps 1 and 3 (SYSTEM settings) will be skipped.'
}
if ($env:OS -ne 'Windows_NT') {
    Write-Error 'This script only applies to Windows.'
}

# --- Step 1: OPENCODE_TERMINAL ---------------------------------------------
Write-Host "`n[1] $EnvVarName (SYSTEM environment variable)" -ForegroundColor Cyan

$machineVar = Get-MachineEnvironmentValue -Name $EnvVarName
if ($null -eq $machineVar) {
    if (-not $isAdmin) {
        Write-Warning "  MISSING. Re-run elevated to create it with value '$DefaultTerminal'."
    }
    elseif ($PSCmdlet.ShouldProcess($EnvVarName, "Create SYSTEM variable = '$DefaultTerminal'")) {
        Set-MachineEnvironmentValue -Name $EnvVarName -Value $DefaultTerminal `
            -Kind ([Microsoft.Win32.RegistryValueKind]::String)
        $envChanged = $true
        $actionsTaken.Add("Created SYSTEM $EnvVarName = $DefaultTerminal")
        Write-Host "  Created SYSTEM $EnvVarName = '$DefaultTerminal'." -ForegroundColor Green
    }
}
else {
    $currentValue = [string]$machineVar.Value
    if ($currentValue -ieq $DefaultTerminal) {
        Write-Host "  Already present (SYSTEM) = '$currentValue'. OK." -ForegroundColor Green
    }
    else {
        Write-Host "  Already present (SYSTEM) = '$currentValue' (not '$DefaultTerminal')." -ForegroundColor Yellow
        Write-Host '  Leaving it unchanged; adjust manually if flashing persists.'
    }
}

# A USER-level variable of the same name wins over the SYSTEM one and would
# silently shadow our fix, so report it if found.
$userVar = [Environment]::GetEnvironmentVariable($EnvVarName, 'User')
if (-not [string]::IsNullOrEmpty($userVar)) {
    Write-Warning "  A USER-level $EnvVarName = '$userVar' exists and overrides the SYSTEM value. Delete it if it is wrong: [Environment]::SetEnvironmentVariable('$EnvVarName', `$null, 'User')"
}

# --- Step 2: opencode cache ------------------------------------------------
Write-Host "`n[2] %USERPROFILE%\$CacheRelPath (cache)" -ForegroundColor Cyan

if ($SkipCacheCleanup) {
    Write-Host '  Skipped (-SkipCacheCleanup).'
}
else {
    $cacheDir = Join-Path $env:USERPROFILE $CacheRelPath
    try {
        if (Clear-DirectorySafely -Path $cacheDir) {
            $actionsTaken.Add("Cleared cache: $cacheDir")
        }
    }
    catch {
        Write-Warning "  Cache cleanup refused: $($_.Exception.Message)"
    }
}

# --- Step 3: Git entry in the SYSTEM PATH ----------------------------------
Write-Host "`n[3] SYSTEM PATH - Git location" -ForegroundColor Cyan

$pathInfo = Get-MachineEnvironmentValue -Name 'Path'
if ($null -eq $pathInfo) {
    Write-Error 'Could not read the SYSTEM Path from the registry.'
}

$pathEntries  = @($pathInfo.Value -split ';')
$normalized   = @($pathEntries | ForEach-Object { ConvertTo-NormalizedDirectory $_ })
$binPresent   = @($normalized | Where-Object { $_ -ieq $GitBinDir }).Count -gt 0
$cmdPresent   = @($normalized | Where-Object { $_ -ieq $GitCmdDir }).Count -gt 0

Write-Host "  Git\bin in SYSTEM PATH: $binPresent"
Write-Host "  Git\cmd in SYSTEM PATH: $cmdPresent"

if ($binPresent) {
    if ($cmdPresent) {
        # cmd is already there - the bin entry is pure overhead, drop it.
        $newEntries = @()
        foreach ($entry in $pathEntries) {
            if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) { continue }
            $newEntries += $entry
        }
        $pathChanged = $true
        $actionText  = 'Removed redundant Git\bin entry from SYSTEM PATH'
    }
    else {
        # Swap bin -> cmd in place, keeping quoting / %VARS% intact.
        $newEntries = @()
        foreach ($entry in $pathEntries) {
            if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) {
                # Keep %VARS%, quotes and a trailing slash intact, swap only the leaf.
                $swapped = [regex]::Replace($entry, '(?i)Git\\bin(\\*)"?\s*$', 'Git\cmd$1')
                if ($swapped -eq $entry) { $swapped = $GitCmdDir }
                $newEntries += $swapped
            }
            else {
                $newEntries += $entry
            }
        }
        $pathChanged = $true
        $actionText  = "Replaced '$GitBinDir' with '$GitCmdDir' in SYSTEM PATH"
    }

    if (-not $isAdmin) {
        Write-Warning "  FIX NEEDED but you are not elevated - re-run as Administrator."
    }
    elseif ($PSCmdlet.ShouldProcess('SYSTEM Path', $actionText)) {
        # Write back with the original ValueKind (REG_EXPAND_SZ stays expandable).
        Set-MachineEnvironmentValue -Name 'Path' -Value ([string]::Join(';', $newEntries)) `
            -Kind $pathInfo.Kind
        $envChanged = $true
        $actionsTaken.Add($actionText)
        Write-Host "  $actionText." -ForegroundColor Green

        # Refresh the PATH of the current process too.
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                    [Environment]::GetEnvironmentVariable('Path', 'User')
    }
}
elseif ($cmdPresent) {
    Write-Host "  SYSTEM PATH already points at '$GitCmdDir'. OK." -ForegroundColor Green
}
else {
    if (Test-Path -LiteralPath (Join-Path $GitCmdDir 'git.exe')) {
        Write-Warning "  Git is installed under '$GitCmdDir' but that folder is NOT in the SYSTEM PATH."
        if ($isAdmin -and $PSCmdlet.ShouldProcess('SYSTEM Path', "Append '$GitCmdDir'")) {
            $joined   = [string]::Join(';', $pathEntries)
            $newValue = if ([string]::IsNullOrEmpty($joined)) { $GitCmdDir } else { "$joined;$GitCmdDir" }
            Set-MachineEnvironmentValue -Name 'Path' -Value $newValue -Kind $pathInfo.Kind
            $envChanged = $true
            $actionsTaken.Add("Appended '$GitCmdDir' to SYSTEM PATH")
            Write-Host "  Appended '$GitCmdDir'." -ForegroundColor Green
        }
    }
    else {
        Write-Host '  Git not found in a standard location; nothing to change.' -ForegroundColor Yellow
    }
}

# Diagnose-only hint: a user-level PATH can also reintroduce Git\bin.
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not [string]::IsNullOrEmpty($userPath)) {
    foreach ($entry in ($userPath -split ';')) {
        if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) {
            Write-Warning "  USER PATH also contains '$GitBinDir' - remove it from the user PATH as well."
        }
    }
}

# --- Summary ---------------------------------------------------------------
if ($envChanged) {
    Send-EnvironmentChangeNotification
    Write-Host "`nEnvironment change broadcast to running applications." -ForegroundColor DarkGray
}

Write-Host "`n=== Summary ===" -ForegroundColor White
if ($actionsTaken.Count -eq 0) {
    Write-Host '  Nothing needed fixing - all three checks passed.'
}
else {
    $actionsTaken | ForEach-Object { Write-Host "  * $_" -ForegroundColor Green }
    Write-Host "`nNext steps:"
    Write-Host '  1. Close every OpenCode / terminal window and start it again.'
    Write-Host '  2. Confirm Git:  git --version  (should come from Git\cmd).'
    Write-Host '  3. If windows still flash, log off and back on so Explorer picks up the new environment.'
}
Write-Host ''

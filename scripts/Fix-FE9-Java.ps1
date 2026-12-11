[CmdletBinding()]
param(
    [string]$ArchipelagoDir = "C:\Games\Archipelago",
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2.0

function Get-JavaDetails {
    param([Parameter(Mandatory = $true)][string]$JavaPath)

    if (-not (Test-Path -LiteralPath $JavaPath -PathType Leaf)) {
        return $null
    }

    $process = $null
    try {
        $startInfo = New-Object System.Diagnostics.ProcessStartInfo
        $startInfo.FileName = $JavaPath
        $startInfo.Arguments = "-XshowSettings:properties -version"
        $startInfo.UseShellExecute = $false
        $startInfo.CreateNoWindow = $true
        $startInfo.RedirectStandardOutput = $true
        $startInfo.RedirectStandardError = $true

        $process = New-Object System.Diagnostics.Process
        $process.StartInfo = $startInfo
        if (-not $process.Start()) {
            return $null
        }
        $standardOutput = $process.StandardOutput.ReadToEnd()
        $standardError = $process.StandardError.ReadToEnd()
        $process.WaitForExit()
        $javaExitCode = $process.ExitCode
        $versionOutput = "$standardOutput`n$standardError"
    }
    catch {
        return $null
    }
    finally {
        if ($null -ne $process) {
            $process.Dispose()
        }
    }

    if ($javaExitCode -ne 0) {
        return $null
    }

    $versionMatch = [regex]::Match($versionOutput, '(?m)^\s*java\.version\s*=\s*([^\s]+)')
    if (-not $versionMatch.Success) {
        $versionMatch = [regex]::Match($versionOutput, 'version\s+"([^"]+)"')
    }
    if (-not $versionMatch.Success) {
        return $null
    }

    $versionText = $versionMatch.Groups[1].Value
    if ($versionText.StartsWith("1.")) {
        $majorText = ($versionText -split '\.')[1]
    }
    else {
        $majorText = ($versionText -split '[\._+-]')[0]
    }

    $major = 0
    if (-not [int]::TryParse($majorText, [ref]$major)) {
        return $null
    }

    $architectureMatch = [regex]::Match(
        $versionOutput,
        '(?m)^\s*sun\.arch\.data\.model\s*=\s*(\d+)'
    )
    $architecture = if ($architectureMatch.Success) {
        [int]$architectureMatch.Groups[1].Value
    }
    else {
        0
    }

    [pscustomobject]@{
        Path         = (Resolve-Path -LiteralPath $JavaPath).Path
        Version      = $versionText
        MajorVersion = $major
        Architecture = $architecture
        Output       = $versionOutput.Trim()
    }
}

function Find-CompatibleJava {
    $candidates = New-Object System.Collections.Generic.List[string]

    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)})) {
        if (-not $root) {
            continue
        }
        foreach ($pattern in @(
            "Microsoft\jdk-*\bin\java.exe",
            "Eclipse Adoptium\jdk-*\bin\java.exe",
            "Java\jdk-*\bin\java.exe"
        )) {
            Get-ChildItem -Path (Join-Path $root $pattern) -File -ErrorAction SilentlyContinue |
                Sort-Object FullName -Descending |
                ForEach-Object { $candidates.Add($_.FullName) }
        }
    }

    # Prefer the clean JDK installation above any stale environment variable.
    if ($env:FE9_AP_JAVA) {
        $candidates.Add($env:FE9_AP_JAVA)
    }
    if ($env:JAVA_HOME) {
        $candidates.Add((Join-Path $env:JAVA_HOME "bin\java.exe"))
    }

    Get-Command java.exe -All -ErrorAction SilentlyContinue |
        ForEach-Object { $candidates.Add($_.Source) }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        $details = Get-JavaDetails -JavaPath $candidate
        if ($null -ne $details -and
            $details.MajorVersion -ge 17 -and
            $details.Architecture -eq 64) {
            return $details
        }
    }

    return $null
}

function Find-ArchipelagoDirectory {
    param([string]$RequestedDirectory)

    if ($RequestedDirectory -and
        (Test-Path -LiteralPath (Join-Path $RequestedDirectory "ArchipelagoLauncher.exe"))) {
        return (Resolve-Path -LiteralPath $RequestedDirectory).Path
    }

    $shortcutFolder = Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs\Archipelago"
    if (Test-Path -LiteralPath $shortcutFolder) {
        try {
            $shell = New-Object -ComObject WScript.Shell
            foreach ($shortcut in (Get-ChildItem -LiteralPath $shortcutFolder -Filter "*.lnk" -File)) {
                $target = $shell.CreateShortcut($shortcut.FullName).TargetPath
                if ($target -and (Split-Path $target -Leaf) -ieq "ArchipelagoLauncher.exe") {
                    return (Split-Path $target -Parent)
                }
            }
        }
        catch {
            Write-Warning "Could not inspect the Archipelago Start Menu shortcuts: $($_.Exception.Message)"
        }
    }

    return $null
}

function Set-RememberedFE9Java {
    param(
        [Parameter(Mandatory = $true)][string]$SettingsPath,
        [Parameter(Mandatory = $true)][string]$JavaPath
    )

    if (-not (Test-Path -LiteralPath $SettingsPath -PathType Leaf)) {
        Write-Host "Archipelago has no persistent settings file yet; no cached Java path needed changing."
        return
    }

    $lines = [System.IO.File]::ReadAllLines($SettingsPath)
    $fe9Start = -1
    for ($index = 0; $index -lt $lines.Length; $index++) {
        if ($lines[$index] -match '^fe9:\s*$') {
            $fe9Start = $index
            break
        }
    }

    if ($fe9Start -lt 0) {
        Write-Warning "No FE9 section was found in $SettingsPath. FE9_AP_JAVA is still configured."
        return
    }

    $fe9End = $lines.Length
    for ($index = $fe9Start + 1; $index -lt $lines.Length; $index++) {
        if ($lines[$index] -match '^\S') {
            $fe9End = $index
            break
        }
    }

    $yamlJavaPath = $JavaPath.Replace("'", "''")
    $replacement = "  java: '$yamlJavaPath'"
    $javaLine = -1
    for ($index = $fe9Start + 1; $index -lt $fe9End; $index++) {
        if ($lines[$index] -match '^\s+java:\s*') {
            $javaLine = $index
            break
        }
    }

    $backupPath = "$SettingsPath.fe9-java-backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
    Copy-Item -LiteralPath $SettingsPath -Destination $backupPath

    if ($javaLine -ge 0) {
        $lines[$javaLine] = $replacement
        [System.IO.File]::WriteAllLines($SettingsPath, $lines, (New-Object System.Text.UTF8Encoding($false)))
    }
    else {
        $updatedLines = New-Object System.Collections.Generic.List[string]
        $updatedLines.AddRange([string[]]$lines)
        $updatedLines.Insert($fe9Start + 1, $replacement)
        [System.IO.File]::WriteAllLines(
            $SettingsPath,
            $updatedLines.ToArray(),
            (New-Object System.Text.UTF8Encoding($false))
        )
    }

    Write-Host "Updated FE9's remembered Java path."
    Write-Host "Settings backup: $backupPath"
}

Write-Host "FE9 Archipelago Java repair"
Write-Host "Close every Archipelago window before continuing with this script."
Write-Host ""

if (-not $SkipInstall) {
    $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "winget is unavailable. Install Microsoft's 64-bit OpenJDK 21, then rerun with -SkipInstall."
    }

    Write-Host "Installing or repairing Microsoft OpenJDK 21 (64-bit)..."
    & $winget.Source install `
        --id Microsoft.OpenJDK.21 `
        --exact `
        --source winget `
        --architecture x64 `
        --force `
        --accept-package-agreements `
        --accept-source-agreements
    $wingetExitCode = $LASTEXITCODE
    if ($wingetExitCode -ne 0) {
        Write-Warning "winget returned exit code $wingetExitCode; checking whether a valid Java was installed anyway."
    }
}

$java = Find-CompatibleJava
if ($null -eq $java) {
    throw "No working 64-bit Java 17 or newer was found. The OpenJDK installation may have been blocked or cancelled."
}

$javaBin = Split-Path $java.Path -Parent
$javaHome = Split-Path $javaBin -Parent

$env:JAVA_HOME = $javaHome
$env:FE9_AP_JAVA = $java.Path
$env:Path = "$javaBin;$env:Path"

[Environment]::SetEnvironmentVariable("JAVA_HOME", $javaHome, "User")
[Environment]::SetEnvironmentVariable("FE9_AP_JAVA", $java.Path, "User")

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$userPathEntries = @()
if ($userPath) {
    $userPathEntries = @($userPath -split ';' | Where-Object {
        $_ -and $_.TrimEnd('\') -ine $javaBin.TrimEnd('\')
    })
}
$newUserPath = (@($javaBin) + $userPathEntries) -join ';'
[Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")

$resolvedArchipelagoDir = Find-ArchipelagoDirectory -RequestedDirectory $ArchipelagoDir
if ($resolvedArchipelagoDir) {
    $settingsPath = Join-Path $resolvedArchipelagoDir "_persistent_storage.yaml"
    Set-RememberedFE9Java -SettingsPath $settingsPath -JavaPath $java.Path
}
else {
    Write-Warning "ArchipelagoLauncher.exe was not found. FE9_AP_JAVA is configured, but the cached FE9 path was not updated."
}

$finalCheck = Get-JavaDetails -JavaPath $java.Path
if ($null -eq $finalCheck -or
    $finalCheck.MajorVersion -lt 17 -or
    $finalCheck.Architecture -ne 64) {
    throw "Java failed final validation after configuration."
}

Write-Host ""
Write-Host "Java repair completed successfully." -ForegroundColor Green
Write-Host "Java executable: $($finalCheck.Path)"
Write-Host "Java version:    $($finalCheck.Version)"
Write-Host "Architecture:    $($finalCheck.Architecture)-bit"
Write-Host "JAVA_HOME:       $javaHome"
Write-Host ""
Write-Host "Open a new PowerShell window before launching the FE9 .apfe9 file again."

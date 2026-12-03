# Pin-safe shortcut: zero-arg KanwariFCHelper.exe (C# launcher).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$ico = Join-Path $root "assets\kanwari-fc-helper-icon.ico"
if (-not (Test-Path $ico)) {
    $ico = Join-Path $root "src\kanwari_fc_helper\resources\app_icon.ico"
}
$launcher = Join-Path $root "tools\runtime\KanwariFCHelper.exe"
$hostExe = Join-Path $root "tools\runtime\pythonw_host.exe"
if (-not (Test-Path $launcher) -or -not (Test-Path $hostExe)) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "build_taskbar_launcher.ps1")
}

$lnkPath = Join-Path $root "Kanwari FC Helper.lnk"
$w = New-Object -ComObject WScript.Shell
$s = $w.CreateShortcut($lnkPath)
$s.TargetPath = $launcher
$s.Arguments = ""
$s.WorkingDirectory = $root
$s.WindowStyle = 1
$s.Description = "Kanwari FC Helper starten"
if (Test-Path $ico) {
    $s.IconLocation = "$ico,0"
}
$s.Save()

$programs = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$menuLnk = Join-Path $programs "Kanwari FC Helper.lnk"
Copy-Item $lnkPath $menuLnk -Force

# AppUserModelID on the .lnk (run SetShellProps from LOCALAPPDATA — NAS EXE often fails with 0xc0000142).
$setSrc = Join-Path $root "tools\SetShellProps.exe"
$localDir = Join-Path $env:LOCALAPPDATA "Kanwari FC Helper"
$localSet = Join-Path $localDir "SetShellProps.exe"
$appId = "Kanwari.FCHelper"
if (Test-Path $setSrc) {
    New-Item -ItemType Directory -Force -Path $localDir | Out-Null
    Copy-Item $setSrc $localSet -Force
    foreach ($lnk in @($lnkPath, $menuLnk)) {
        & $localSet lnk $lnk $appId "`"$launcher`"" $ico "Kanwari FC Helper"
    }
}

Write-Output "Shortcut: $lnkPath"
Write-Output "Start Menu: $menuLnk"
Write-Output "Target: $launcher (zero-arg, pin-safe)"

# Build pin-safe KanwariFCHelper.exe (C# zero-arg launcher) + stamped pythonw_host.exe
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $root "tools\runtime"
$tools = Join-Path $root "tools"
$ico = Join-Path $root "src\kanwari_fc_helper\resources\app_icon.ico"
if (-not (Test-Path $ico)) {
    $ico = Join-Path $root "assets\kanwari-fc-helper-icon.ico"
}
$rcedit = Join-Path $tools "rcedit-x64.exe"
$csc = Get-ChildItem "C:\Windows\Microsoft.NET\Framework64\v4*\csc.exe" -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $csc) {
    throw "csc.exe nicht gefunden (benötigt .NET Framework 4.x)."
}

New-Item -ItemType Directory -Force -Path $runtime | Out-Null
New-Item -ItemType Directory -Force -Path $tools | Out-Null

if (-not (Test-Path $rcedit)) {
    Invoke-WebRequest -Uri "https://github.com/electron/rcedit/releases/download/v2.0.0/rcedit-x64.exe" `
        -OutFile $rcedit -UseBasicParsing
}

$py = & py -3 -c "import sys; print(sys.executable)"
$pyDir = Split-Path $py
$hostExe = Join-Path $runtime "pythonw_host.exe"
Copy-Item (Join-Path $pyDir "pythonw.exe") $hostExe -Force
Get-ChildItem $pyDir -Filter "python3*.dll" | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $runtime $_.Name) -Force
}
& $rcedit $hostExe --set-icon $ico

$homeFile = Join-Path $runtime "python_home.txt"
Set-Content -Path $homeFile -Value $pyDir -Encoding ASCII

# Ensure bootstrap exists
$boot = Join-Path $runtime "bootstrap.pyw"
if (-not (Test-Path $boot)) {
    throw "bootstrap.pyw fehlt: $boot"
}

$launcherCs = Join-Path $root "tools\launcher\KanwariLauncher.cs"
$launcherOut = Join-Path $runtime "KanwariFCHelper.exe"
$refs = "/reference:System.Windows.Forms.dll"
& $csc.FullName /nologo /optimize+ /target:winexe /win32icon:$ico $refs /out:$launcherOut $launcherCs
if (-not (Test-Path $launcherOut)) {
    throw "KanwariFCHelper.exe Build fehlgeschlagen"
}

Write-Output "Host: $hostExe"
Write-Output "Launcher: $launcherOut"
Write-Output "PYTHONHOME: $pyDir"

' Start without CMD window. Uses zero-arg KanwariFCHelper.exe (pin-safe).
Option Explicit
Dim sh, fso, dir, launcher, host, bootstrap, build
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir

launcher = dir & "\tools\runtime\KanwariFCHelper.exe"
host = dir & "\tools\runtime\pythonw_host.exe"
bootstrap = dir & "\tools\runtime\bootstrap.pyw"
build = False
If Not fso.FileExists(launcher) Then build = True
If Not fso.FileExists(host) Then build = True
If Not fso.FileExists(bootstrap) Then build = True
If build Then
  sh.Run "powershell -NoProfile -ExecutionPolicy Bypass -File """ & dir & "\scripts\build_taskbar_launcher.ps1""", 0, True
End If

If fso.FileExists(launcher) Then
  sh.Run """" & launcher & """", 1, False
  WScript.Quit 0
End If

If fso.FileExists(host) And fso.FileExists(bootstrap) Then
  sh.Run """" & host & """ """ & bootstrap & """", 0, False
  WScript.Quit 0
End If

MsgBox "Launcher fehlt. Bitte Start.bat einmal ausführen.", vbCritical, "Kanwari FC Helper"
WScript.Quit 1

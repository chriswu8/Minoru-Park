@echo off
rem Starts the walk through Minoru Park. Needs Godot 4.8 or newer (winget install GodotEngine.GodotEngine)
rem "Play Minoru Park.bat" edit   opens the project in the Godot editor
setlocal
set "GODOT="
for /d %%D in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_*") do for %%F in ("%%D\Godot_v4*_win64.exe") do set "GODOT=%%F"
if not defined GODOT (
  echo Godot was not found. Install it with:  winget install GodotEngine.GodotEngine
  pause
  exit /b 1
)
if not exist "%~dp0game\.godot\imported" (
  echo Preparing the park. This happens once and can take a few minutes...
  "%GODOT%" --headless --path "%~dp0game" --import >nul 2>&1
)
if /i "%~1"=="edit" (start "" "%GODOT%" --path "%~dp0game" --editor) else (start "" "%GODOT%" --path "%~dp0game")

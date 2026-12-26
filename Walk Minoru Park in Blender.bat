@echo off
rem Opens the park in Blender and starts walking. Needs Blender 5. The first start builds the park, which takes about two minutes.
setlocal
set "BLENDER="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5*") do set "BLENDER=%%D\blender.exe"
if not exist "%BLENDER%" (
  echo Blender 5 was not found. Install it with:  winget install BlenderFoundation.Blender
  pause
  exit /b 1
)
set "PARK=%~dp0blender\minoru-park.blend"
if not exist "%PARK%" (
  echo Building the park. This happens once and takes about two minutes...
  "%BLENDER%" -b --python-exit-code 1 -P "%~dp0blender\build.py" -- blend >"%TEMP%\minoru-park-build.txt" 2>&1
)
if not exist "%PARK%" (
  echo The build did not finish. Details: %TEMP%\minoru-park-build.txt
  pause
  exit /b 1
)
start "" "%BLENDER%" "%PARK%" --python "%~dp0blender\walk_in_blender.py"

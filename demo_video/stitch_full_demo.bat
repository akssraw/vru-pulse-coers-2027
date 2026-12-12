@echo off
cd /d "%~dp0"
if not exist "node_modules" (
    echo Installing Remotion dependencies first...
    call npm install
)
if not exist "public\working_demo_70s.mp4" (
    echo.
    echo [!] Missing demo_video\public\working_demo_70s.mp4
    echo     1. Double-click ..\run_app.bat and record a 70-second live demo of the dashboard.
    echo     2. Save it as: demo_video\public\working_demo_70s.mp4
    echo     3. Re-run this script to generate the complete 2:00 VRU_Pulse_CoERS_2027_Demo.mp4!
    pause
    exit /b 1
)
echo Rendering complete 2:00 CoERS 2027 submission video...
call .\node_modules\.bin\remotion render src/index.ts FullDemo2Min out/VRU_Pulse_CoERS_2027_Demo.mp4 --props=stitch_with_clip.json
if %errorlevel% equ 0 (
    echo.
    echo [OK] Rendered: demo_video\out\VRU_Pulse_CoERS_2027_Demo.mp4
)
pause

@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AI Editor - Shorts Batch

echo.
echo ==========================================
echo          AI EDITOR - SHORTS BATCH
echo ==========================================
echo.

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo ERROR: FFmpeg was not found on PATH.
  echo Install FFmpeg and reopen this launcher.
  echo https://ffmpeg.org/download.html
  goto :failed
)
where ffprobe >nul 2>nul
if errorlevel 1 (
  echo ERROR: FFprobe was not found on PATH.
  echo FFprobe is included with most FFmpeg builds.
  goto :failed
)
where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher (py) was not found.
  echo Install Python 3.12 from https://www.python.org/downloads/
  goto :failed
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating the project virtual environment...
  py -3.12 -m venv .venv
  if errorlevel 1 (
    echo ERROR: Could not create a Python 3.12 virtual environment.
    goto :failed
  )
)
set "PYTHON=%CD%\.venv\Scripts\python.exe"

echo Installing or checking local dependencies...
"%PYTHON%" -m pip install --disable-pip-version-check --upgrade pip
if errorlevel 1 goto :failed
"%PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt -r requirements-transcription.txt
if errorlevel 1 goto :failed

if not exist "edit_data\clips" mkdir "edit_data\clips"
if not exist "edit_data\captions" mkdir "edit_data\captions"
if not exist "edit_data\effects" mkdir "edit_data\effects"

echo.
echo Select the folder containing your extracted clips...
set "INPUT="
for /f "delims=" %%I in ('powershell -NoProfile -STA -File "%~dp0select_video_folder.ps1"') do set "INPUT=%%I"
if not defined INPUT (
  echo No folder selected. Nothing was processed.
  goto :failed
)

"%PYTHON%" -c "from pathlib import Path; import sys; p=Path(sys.argv[1]); exts={'.mp4','.mov','.mkv','.m4v','.avi','.webm'}; files=sorted(x for x in p.iterdir() if x.is_file() and x.suffix.lower() in exts); print('Found',len(files),'video clip(s)'); sys.exit(0 if files else 1)" "%INPUT%"
if errorlevel 1 (
  echo ERROR: The selected folder contains no supported video files.
  goto :failed
)

set "DEFAULT_HOOK="
set /p "DEFAULT_HOOK=Shared fallback hook for clips without their own config (Enter to skip): "
for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%I"
set "OUTPUT=Done\batch_%STAMP%"

echo.
echo Source: "%INPUT%"
echo Output: "%OUTPUT%"
echo Per-clip hooks: edit_data\clips\CLIP_FILENAME.json
echo Captions: edit_data\captions
echo Effects: edit_data\effects
echo Gemini: not used
echo.
echo Starting the batch...
if defined DEFAULT_HOOK (
  "%PYTHON%" pipeline.py "%INPUT%" --out "%OUTPUT%" --hook-text "%DEFAULT_HOOK%" --clip-config-dir "edit_data\clips" --captions-dir "edit_data\captions" --effects-dir "edit_data\effects" --transcribe --scan-audio-levels --scan-events --resume
) else (
  "%PYTHON%" pipeline.py "%INPUT%" --out "%OUTPUT%" --clip-config-dir "edit_data\clips" --captions-dir "edit_data\captions" --effects-dir "edit_data\effects" --transcribe --scan-audio-levels --scan-events --resume
)
set "RESULT=%ERRORLEVEL%"

echo.
if "%RESULT%"=="0" (
  echo BATCH FINISHED. Review the MP4s and QA reports in:
  echo "%OUTPUT%"
) else (
  echo BATCH FINISHED WITH ERRORS. Successful clips were kept.
  echo Check pipeline_manifest.json in:
  echo "%OUTPUT%"
)
if exist "%OUTPUT%" explorer "%OUTPUT%"
pause
exit /b %RESULT%

:failed
echo.
pause
exit /b 1

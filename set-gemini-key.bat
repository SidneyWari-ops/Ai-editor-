@echo off
setlocal
echo.
echo  Gemini API key helper (never commit real API keys).
echo  By default, this sets GEMINI_API_KEY for the current shell session only.
echo  Pass --persist if you explicitly want to save it with setx.
echo.
set /p KEY=Paste your Gemini API key, then press Enter: 
if "%KEY%"=="" (
  echo No key entered. Nothing was changed.
  goto :end
)
if /I "%~1"=="--persist" (
  setx GEMINI_API_KEY "%KEY%" >nul && echo. && echo  Saved persistently for your Windows user profile. Restart apps to pick it up.
) else (
  endlocal & set "GEMINI_API_KEY=%KEY%"
  echo.
  echo  Set GEMINI_API_KEY for this terminal session only.
  echo  To persist across restarts, rerun: set-gemini-key.bat --persist
  exit /b 0
)
:end
echo.
pause

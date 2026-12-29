@echo off
echo.
echo  Paste your Gemini API key below (right-click or Ctrl+V ONCE), then press Enter.
echo.
set /p KEY=Key:
if "%KEY%"=="" (
  echo No key entered. Nothing was saved.
) else (
  setx GEMINI_API_KEY "%KEY%" >nul && echo. && echo  Saved! Now fully quit and reopen the Claude app.
)
echo.
pause

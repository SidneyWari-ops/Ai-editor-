@echo off
setlocal
echo.
echo  Secure Gemini API key setup
echo  Your key is entered in a hidden PowerShell prompt.
echo  It is saved only to your Windows user environment, never to this file.
echo.

powershell.exe -NoLogo -NoProfile -Command ^
  "$secure = Read-Host 'Paste your Gemini API key' -AsSecureString; " ^
  "if ($secure.Length -eq 0) { Write-Error 'No key entered; nothing was saved.'; exit 2 }; " ^
  "$ptr = [IntPtr]::Zero; $key = $null; " ^
  "try { $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure); " ^
  "$key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr); " ^
  "[Environment]::SetEnvironmentVariable('GEMINI_API_KEY', $key, 'User'); " ^
  "Write-Output 'Saved GEMINI_API_KEY for your Windows user.' } " ^
  "catch { Write-Error $_; exit 1 } " ^
  "finally { if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }; " ^
  "if ($secure) { $secure.Dispose() }; $key = $null }"

if errorlevel 1 (
  echo.
  echo  Setup failed. No key was saved.
  pause
  exit /b 1
)

echo.
echo  Fully close and reopen your terminal, editor, or Claude app.
echo  The key is stored in Windows user settings, not in this repository.
echo.
pause

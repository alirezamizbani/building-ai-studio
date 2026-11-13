@echo off
setlocal
chcp 65001 >nul
"%~dp0BuildingAIStudio.exe"
if errorlevel 1 (
  echo اجرای استودیو ممکن نشد. همه فایل‌های ZIP را استخراج کنید و دوباره امتحان کنید.
  pause
  exit /b 1
)

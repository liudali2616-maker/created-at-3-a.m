@echo off
chcp 65001 >nul
setlocal
set "PROJECT_DIR=%~dp0"
set "BLENDER54_BIN=F:\BaiduNetdiskDownload\blender-5.4.0-alpha+main.3f4216e1bad1-windows.amd64-release\blender.exe"
if not exist "%BLENDER54_BIN%" (
  echo Blender executable not found. Update BLENDER54_BIN in this launcher.
  pause
  exit /b 1
)
"%BLENDER54_BIN%" "%PROJECT_DIR%02_资产\角色\周砚\周砚_角色主资产_v010.blend"

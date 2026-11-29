@echo off
chcp 65001 >nul
setlocal
set "PROJECT_DIR=%~dp0"
set "BLENDER54_BIN=F:\BaiduNetdiskDownload\blender-5.4.0-alpha+main.3f4216e1bad1-windows.amd64-release\blender.exe"
if not exist "%BLENDER54_BIN%" exit /b 1
echo 当前工程用于三维结构与动作引导；最终外观正在验证SD关键帧流程。
"%BLENDER54_BIN%" "%PROJECT_DIR%02_资产\角色\周砚\在制\周砚_头部重建工作稿_v020.blend"

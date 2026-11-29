$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$sdRoot = 'E:\AI_Train\sd-webui-aki-v4'
$pythonPath = Join-Path $sdRoot 'py310\python.exe'
$modelPath = Join-Path $sdRoot 'models\Stable-diffusion\meinamix_meinaV8.safetensors'
$configDir = Join-Path $taskRoot '配置'
$logDir = Join-Path $taskRoot '日志'
New-Item -ItemType Directory -Path $configDir,$logDir -Force | Out-Null
$existing = Get-NetTCPConnection -State Listen -LocalPort 7860 -ErrorAction SilentlyContinue
if ($existing) {
    @{status='ALREADY_LISTENING'; pid=$existing.OwningProcess} | ConvertTo-Json -Compress
    exit 0
}
if (-not (Test-Path -LiteralPath $modelPath)) { throw 'Expected existing SD1.5 checkpoint not found.' }
$disabled = @(Get-ChildItem -LiteralPath (Join-Path $sdRoot 'extensions') -Directory | Where-Object { $_.Name -ne 'sd-webui-controlnet' } | ForEach-Object { $_.Name })
$settingsPath = Join-Path $configDir 'SD角色验证_独立配置.json'
$settings = @{
    sd_model_checkpoint='meinamix_meinaV8.safetensors'
    sd_vae='Automatic'
    CLIP_stop_at_last_layers=2
    disabled_extensions=$disabled
    disable_all_extensions='none'
    control_net_unit_count=2
    samples_save=$true
    grid_save=$false
    outdir_samples=(Join-Path $taskRoot '验证输出')
    outdir_grids=(Join-Path $taskRoot '验证输出')
}
[System.IO.File]::WriteAllText($settingsPath,($settings | ConvertTo-Json -Depth 5),[System.Text.UTF8Encoding]::new($false))
$env:PYTHONUTF8='1'
$env:PYTHONUNBUFFERED='1'
$env:GRADIO_ANALYTICS_ENABLED='False'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$runStamp=Get-Date -Format 'yyyyMMdd-HHmmss'
$stdout=Join-Path $logDir ('SD-'+$runStamp+'.out.log')
$stderr=Join-Path $logDir ('SD-'+$runStamp+'.err.log')
$argsList=@('launch.py','--skip-prepare-environment','--api','--lowvram','--opt-sdp-attention','--server-name','127.0.0.1','--port','7860','--ckpt',$modelPath,'--ui-settings-file',$settingsPath,'--no-download-sd-model')
$process=Start-Process -FilePath $pythonPath -ArgumentList $argsList -WorkingDirectory $sdRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$record=@{pid=$process.Id;url='http://127.0.0.1:7860';config=$settingsPath;stdout=$stdout;stderr=$stderr;status='STARTING_NOT_YET_VERIFIED';gpu_profile='SD1.5 lowvram, single checkpoint';automatic_generation=$false}
[System.IO.File]::WriteAllText((Join-Path $logDir 'SD启动记录.json'),($record | ConvertTo-Json -Depth 5),[System.Text.UTF8Encoding]::new($false))
$record | ConvertTo-Json -Compress

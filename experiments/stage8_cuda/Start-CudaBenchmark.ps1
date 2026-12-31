# Launch only from the isolated stage8-cuda directory, with host visibility.
param([Parameter(Mandatory=$true)][string]$Reference)
$ErrorActionPreference = 'Stop'
$pc = 'D:\Projects\pcshare\pcshare.py'
$py = 'C:\Python314\python.exe'
if ($PSScriptRoot -ne 'D:\Projects\superperm-runs\stage8-cuda') { throw 'Use the reviewed staging copy' }
if (-not (Get-Process -Name explorer -ErrorAction SilentlyContinue)) { throw 'Host process visibility required' }
& $py $pc status
if ($LASTEXITCODE) {throw 'PC Share status failed'}
$names = @('mixed-eight','stage8-modal','stage8-benchmark','stage8-cuda','stage8-cuda-build','stage8-cuda-control')
foreach ($tag in $names) {
    & $py $pc blocked --owner codex --name $tag
    if ($LASTEXITCODE) { throw "PC Share block on $tag" }
}
foreach ($path in @('D:\Projects\superperm-runs\2026-12-22-takeover\PAUSE-AUTO-RESUME',
                    'D:\Projects\superperm-runs\stage8-benchmark\stage8-dec28\PAUSE',
                    "$PSScriptRoot\PAUSE")) {
    if (Test-Path -LiteralPath $path) { throw "Hold $path" }
}
$state = Get-Content -LiteralPath 'D:\Projects\.pcshare\state.json' -Raw | ConvertFrom-Json
if ($state.restart -or -not $state.gpu_on) {throw 'Check PC Share restart or GPU settings'}
if ($state.jobs | Where-Object { $_.owner -eq 'codex' -and $_.name -in $names -and
      ($_.paused -or $_.pause -or $_.drain -or $_.stop -or $_.name -like 'stage8-cuda*') }) {
    throw 'Paused, saving, or already registered'
}
if ((Get-Process -Name 'Stage8Cuda','CheckPack' -ErrorAction SilentlyContinue) -or
    (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and
        $_.CommandLine -match 'stage8-cuda[\\/]benchmark\.py' })) { throw 'Duplicate process' }
$lock = Get-Content -LiteralPath "$PSScriptRoot\build-lock.json" -Raw | ConvertFrom-Json
foreach ($item in $lock.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $item.Name)).Hash -ne $item.Value) {
        throw "Changed input $($item.Name)"
    }
}
if (-not (Select-String -LiteralPath "$PSScriptRoot\control-replay.log" -Quiet -SimpleMatch 'CPU CONTROL PASS 24 windows')) {throw 'CPU control missing'}
$referenceDir = (Resolve-Path -LiteralPath $Reference).ProviderPath
$manifest = Get-Content -LiteralPath "$PSScriptRoot\cpu-manifest.json" -Raw | ConvertFrom-Json
foreach ($item in $manifest.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $referenceDir ($item.Name + '.bin'))).Hash -ne $item.Value.sha256) {
        throw "CPU reference changed $($item.Name)"
    }
}
$suite = "$PSScriptRoot\runs\local-v1\suite.json"
if ((Test-Path -LiteralPath $suite) -and (Get-Content -LiteralPath $suite -Raw | ConvertFrom-Json).complete) {
    throw 'Suite already completed'
}
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$jobArgs = @($pc,'run','--owner','codex','--name','stage8-cuda','--threads','1','--gpu','--checkpoint',
             '--',$py,'-I','-B',"$PSScriptRoot\benchmark.py",('"' + $referenceDir + '"'))
$wrapper = Start-Process -FilePath $py -ArgumentList $jobArgs -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput "$PSScriptRoot\gpu-$stamp.out" -RedirectStandardError "$PSScriptRoot\gpu-$stamp.err"
"Wrapper PID $($wrapper.Id), log gpu-$stamp.out"

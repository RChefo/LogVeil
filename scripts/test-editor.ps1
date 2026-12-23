param(
  [Parameter(Mandatory=$true)][string]$CodeRoot,
  [string]$Vsix = "target/logveil.vsix"
)
$ErrorActionPreference="Stop"
$root=(Resolve-Path ".").Path
$dir=New-Item -ItemType Directory -Path (Join-Path $root (".local/editor-"+[guid]::NewGuid()))
$user=Join-Path $dir "user"
$ext=Join-Path $dir "extensions"
$null=New-Item -ItemType Directory -Path "$user/User",$ext
'{"telemetry.telemetryLevel":"off","update.mode":"none","extensions.autoUpdate":false,"extensions.autoCheckUpdates":false,"workbench.startupEditor":"none","workbench.enableExperiments":false,"chat.disableAIFeatures":true,"files.hotExit":"off","workbench.localHistory.enabled":false}' |Set-Content "$user/User/settings.json" -Encoding ascii
$cli=Join-Path $CodeRoot "bin/code.cmd"
& $cli --user-data-dir "$user" --extensions-dir "$ext" --disable-telemetry --install-extension (Resolve-Path $Vsix).Path
if ($LASTEXITCODE -ne 0){throw "Local installation failed"}
$installation=Get-ChildItem $ext -Directory -Filter "rchefo.logveil-*" |Select-Object -First 1
if(!$installation){throw "No installed extension"}
$env:LOGVEIL_EDITOR_RESULT=Join-Path $dir "result.json"
$argsList=@("--new-window","--disable-telemetry","--skip-welcome","--skip-release-notes","--disable-updates","--disable-workspace-trust","--disable-gpu","--disable-extensions","--user-data-dir=$user","--extensions-dir=$ext","--extensionDevelopmentPath=$($installation.FullName)","--extensionTestsPath=$root/extensions/vscode/tests/host.cjs")
$proc=Start-Process -FilePath (Join-Path $CodeRoot "Code.exe") -ArgumentList ($argsList|ForEach-Object {'"'+$_+'"'}) -WindowStyle Hidden -PassThru -RedirectStandardOutput "$dir/out.log" -RedirectStandardError "$dir/err.log"
Write-Output "Editor test directory $dir"
if(!$proc.WaitForExit(95000)){
 Stop-Process -Id $proc.Id
 throw "Editor test timeout"
}
if(!(Test-Path $env:LOGVEIL_EDITOR_RESULT)){throw "VS Code host assertions failed"}
Get-Content $env:LOGVEIL_EDITOR_RESULT

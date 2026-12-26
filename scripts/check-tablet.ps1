# Starts the app with the demo flight and one paired tablet, and asks for the panel as that tablet does.
# For the build machine only: it writes the app's own file of paired tablets.
param([Parameter(Mandatory)][string]$App)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false # curl fails until the app listens

$folder = Join-Path $env:APPDATA 'org.scglassorb.app'
$file = Join-Path $folder 'tablets.json'
if (Test-Path $file) { throw "$file exists already; this check would replace it" }
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes('check'))).ToLower()
@{ on = $true; address = $null; tablets = @(@{ id = 'check'; name = 'Check'; keyHash = $hash; controls = $false }) } |
  ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8NoBOM $file

$base = 'http://127.0.0.1:2950'
$cookie = 'Cookie: glassorb=check.check'
$process = Start-Process -PassThru (Resolve-Path $App)
try {
  $page = ''
  foreach ($try in 1..30) {
    Start-Sleep -Seconds 1
    $page = (curl.exe -s "$base/") -join "`n"
    if ($page) { break }
  }
  if ($page -notmatch 'src="(/assets/panel-[^"]+\.js)"') { throw "no panel page at ${base}: $page" }
  $script = curl.exe -s -o NUL -w '%{http_code} %{content_type}' "$base$($Matches[1])"
  if ($script -notmatch '^200 (text|application)/javascript') { throw "the script of the page: $script" }
  $stranger = curl.exe -s -o NUL -w '%{http_code}' "$base/api/me"
  if ($stranger -ne '401') { throw "a tablet that is not paired gets $stranger" }
  $me = curl.exe -s -H $cookie "$base/api/me"
  if ($me -notmatch '"name":"Check"') { throw "the paired tablet gets: $me" }
  # The stream has no end; curl stops after three seconds.
  $stream = (curl.exe -sN --max-time 3 -H $cookie "$base/api/stream") -join "`n"
  foreach ($event in 'settings', 'state', 'ping') {
    if ($stream -notmatch "event: $event") { throw "no $event in the stream: $($stream.Substring(0, [Math]::Min(500, $stream.Length)))" }
  }
  Write-Host "The panel, its script and the live state arrive. $me"
} finally {
  Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
  Remove-Item $file
}
exit 0

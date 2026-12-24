# Holds the quit button of the real app with an injected Windows touch and prints what the page sees.
param([string]$Exe)
$ErrorActionPreference = 'Stop'
Add-Type -Path "$PSScriptRoot/Touch.cs"
[Touch]::Init()
"screen $([Touch]::GetSystemMetrics(0)) x $([Touch]::GetSystemMetrics(1)), digitizer $([Touch]::GetSystemMetrics(94)), touches $([Touch]::GetSystemMetrics(95))"
# The app passes own browser arguments, so the environment variable is ignored; the policy is not.
foreach ($hive in 'HKCU:', 'HKLM:') {
  $key = "$hive\Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments"
  New-Item -Force $key | Out-Null
  Set-ItemProperty $key -Name '*' -Value '--remote-debugging-port=9222 --remote-allow-origins=*'
}
function Page($js) { node "$PSScriptRoot/cdp.mjs" $js }
$watch = @'
(() => { window.seen = []; const t0 = performance.now();
  for (const t of ['pointerdown','pointerup','pointercancel','gotpointercapture','lostpointercapture','contextmenu','click','touchstart','touchend','touchcancel','blur','focus'])
    window.addEventListener(t, (e) => seen.push(Math.round(performance.now() - t0) + ' ' + t + ' ' + (e.pointerType ?? '') + ' b' + (e.button ?? '') + ' ' + (e.target?.className?.baseVal ?? e.target?.className ?? 'window') + (e.defaultPrevented ? ' prevented' : '')), true);
  window.addEventListener('contextmenu', (e) => setTimeout(() => seen.push('  menu ' + (e.defaultPrevented ? 'suppressed' : 'OPENS'))));
  let max = 0; const s = () => { const f = document.querySelector('.quit .fill'); if (f) max = Math.max(max, parseFloat(f.style.width)); window.fill = max; window.word = document.querySelector('.box .word')?.textContent ?? window.word; requestAnimationFrame(s); }; s();
  const r = document.querySelector('.quit').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, dpr: devicePixelRatio, w: innerWidth, h: innerHeight, ua: navigator.userAgent, maxTouch: navigator.maxTouchPoints }; })()
'@
$read = '({ seen: window.seen, fill: window.fill, word: window.word })'
try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch { "resolution: $_" }
Start-Sleep 2
"screen now $([Touch]::GetSystemMetrics(0)) x $([Touch]::GetSystemMetrics(1))"
$shots = New-Item -ItemType Directory -Force shots
Add-Type -AssemblyName System.Drawing
function Shot($name) {
  $w = [Touch]::GetSystemMetrics(0); $h = [Touch]::GetSystemMetrics(1)
  $bmp = New-Object System.Drawing.Bitmap $w, $h
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size)
  $bmp.Save("$shots/$name.png")
}
$clear = 'window.seen = []; window.word = null; window.fill = 0; 1'

function Open-App {
  $script:app = Start-Process $Exe -PassThru
  Start-Sleep 10
  $raw = Page $watch 2>&1; if ("$raw" -notmatch '^{') { throw "no page: $raw" }
  $script:at = $raw | ConvertFrom-Json
  $rect = [Touch]::Rect('SC GlassOrb')
  "panel $rect, page $($at.w) x $($at.h), quit button centre $($at.x),$($at.y)"
  $script:ox = $rect[0]; $script:oy = $rect[1]; $script:scale = $at.dpr * $at.w / 1920
}

# 1. Where the finger lands: design pixels of the 1920 x 720 panel. The button is 1854 to 1904, 8 to 56.
Open-App
$np = Start-Process notepad -PassThru; Start-Sleep 3
foreach ($spot in @('centre', 1879, 32), @('right of it', 1911, 32), @('above it', 1879, 3), @('corner', 1914, 4), @('below it', 1879, 61)) {
  $null = Page $clear
  [Touch]::Hold([int]($ox + $spot[1] * $scale), [int]($oy + $spot[2] * $scale), 1500); Start-Sleep -Milliseconds 700
  "`n=== hold 1.5 s, $($spot[0]) ($($spot[1]),$($spot[2])): $(Page $read)"
  Shot ("hold-" + ($spot[0] -replace ' ', '-'))
  [Touch]::Hold([int]($ox + 700 * $scale), [int]($oy + 712 * $scale), 60); Start-Sleep -Milliseconds 500 # closes a menu
}
Stop-Process -Id $app.Id; Stop-Process -Name notepad -ErrorAction SilentlyContinue; Start-Sleep 2

# 2. A stand-in for the game that owns the mouse, or the processor.
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /out:FakeGame.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll "$PSScriptRoot\FakeGame.cs"
Open-App
foreach ($case in 'clip', 'capture', 'raw', 'load', 'all') {
  $game = Start-Process "$PWD\FakeGame.exe" $case -PassThru; Start-Sleep 3
  $null = Page $clear
  [Touch]::Hold([int]($ox + 1879 * $scale), [int]($oy + 32 * $scale), 1500); Start-Sleep -Milliseconds 700
  "`n=== game '$case', foreground $([Touch]::Foreground()): $(Page $read)"
  Stop-Process -Id $game.Id; Start-Sleep 1
}
$null = Page $clear
[Touch]::Hold([int]($ox + 1879 * $scale), [int]($oy + 32 * $scale), 2600); Start-Sleep 4
"`nhold 2.6 s: app ended = $($app.HasExited)"
if (-not $app.HasExited) { Stop-Process -Id $app.Id }

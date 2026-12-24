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
  let max = 0; const s = () => { const f = document.querySelector('.quit .fill'); if (f) max = Math.max(max, parseFloat(f.style.width)); window.fill = max; window.word = document.querySelector('.box .word')?.textContent ?? window.word; requestAnimationFrame(s); }; s();
  const r = document.querySelector('.quit').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, dpr: devicePixelRatio, w: innerWidth, h: innerHeight, ua: navigator.userAgent, maxTouch: navigator.maxTouchPoints }; })()
'@
$read = '({ seen: window.seen, fill: window.fill, word: window.word })'
foreach ($case in 'desktop', 'notepad') {
  "`n===== $case"
  $app = Start-Process $Exe -PassThru
  Start-Sleep 12
  if ($case -eq 'notepad') { $np = Start-Process notepad -PassThru; Start-Sleep 3 }
  $raw = Page $watch 2>&1; if ("$raw" -notmatch '^{') { throw "no page: $raw" }
  $at = $raw | ConvertFrom-Json
  $at | ConvertTo-Json -Compress
  $rect = [Touch]::Rect('SC GlassOrb'); "panel $rect"
  $x = [int]($rect[0] + $at.x * $at.dpr); $y = [int]($rect[1] + $at.y * $at.dpr)
  "point $x,$y is $([Touch]::At($x, $y)); foreground $([Touch]::Foreground())"
  [Touch]::Hold($x, $y, 1000); Start-Sleep -Milliseconds 300
  "hold 1 s: $(Page $read)"
  "foreground $([Touch]::Foreground())"
  $null = Page 'window.seen = []; window.word = null; window.fill = 0; 1'
  [Touch]::Hold($x, $y, 2600); Start-Sleep 4
  "hold 2.6 s: app ended = $($app.HasExited)"
  if (-not $app.HasExited) { Page $read; Stop-Process -Id $app.Id }
  if ($case -eq 'notepad') { Get-Process notepad -ErrorAction SilentlyContinue | Where-Object Id -eq $np.Id | Stop-Process }
  Start-Sleep 2
}

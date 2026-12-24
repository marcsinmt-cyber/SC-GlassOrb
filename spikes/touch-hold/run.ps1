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
$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $csc /nologo /target:winexe /out:FakeGame.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll "$PSScriptRoot/FakeGame.cs"
foreach ($case in 'clip', 'capture', 'raw', 'load', 'all') {
  "`n===== $case"
  $app = Start-Process $Exe -PassThru
  Start-Sleep 10
  $raw = Page $watch 2>&1; if ("$raw" -notmatch '^{') { throw "no page: $raw" }
  $at = $raw | ConvertFrom-Json
  $rect = [Touch]::Rect('SC GlassOrb')
  $x = [int]($rect[0] + $at.x * $at.dpr); $y = [int]($rect[1] + $at.y * $at.dpr)
  $game = Start-Process ./FakeGame.exe $case -PassThru; Start-Sleep 3
  "point $x,$y is $([Touch]::At($x, $y)); foreground $([Touch]::Foreground())"
  [Touch]::Hold($x, $y, 1500); Start-Sleep -Milliseconds 700
  "hold 1.5 s: $(Page $read)"
  "foreground $([Touch]::Foreground())"
  Stop-Process -Id $game.Id; Start-Sleep 1
  Stop-Process -Id $app.Id; Start-Sleep 2
}

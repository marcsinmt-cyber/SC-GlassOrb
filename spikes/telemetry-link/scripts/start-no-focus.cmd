@echo off
rem Starts the test window so that a tap does not take the focus from the game
rem (for the run with the touchscreen). Typing is not possible then: use the Paste button.
start "" "%~dp0glassorb-telemetry-test.exe" --no-focus

@echo off
rem Starts the test panel non-activating from the first moment (mode 2), as the real app would.
start "" "%~dp0glassorb-touch-test.exe" --no-focus

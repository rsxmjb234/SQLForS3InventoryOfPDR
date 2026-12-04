@echo off
REM  ONE BATCH TO RULE THEM ALL
REM  Copy credentials from any AWS portal tile, then run this.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0aws-login.ps1"

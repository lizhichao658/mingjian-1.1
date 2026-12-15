@echo off
cd /d "%~dp0"
if not defined MJ_HOME set "MJ_HOME=D:\MingJianAI"
"%MJ_HOME%\env\Scripts\python.exe" -X utf8 studio\server.py --open
if errorlevel 1 pause

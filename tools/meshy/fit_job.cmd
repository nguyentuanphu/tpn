@echo off
rem (animals-fit, 10 Dec 2026) One animal, one heavy job: fit, pack, install in the working copy, close shots, quick audit.
rem heavy.ps1 swallows -flags after it, so the queue runs this file:  heavy.ps1 cmd /c tools\meshy\fit_job.cmd <kind> [quick|full] [near.glb]
rem Output: D:\WorkSpace\meshy\fitted\animals-fit\<kind>\ (fit.log, the raw and packed GLBs, shots\, audit\, job.log)
cd /d %~dp0..\..
set K=%1
set Q=-Quick
if "%2"=="full" set Q=
set N=
if not "%3"=="" set N=-Near %3
set O=D:\WorkSpace\meshy\fitted\animals-fit\%K%
if not exist %O% mkdir %O%
powershell -NoProfile -ExecutionPolicy Bypass -File tools\meshy\make_animal.ps1 -Kind %K% -Out %O% -Url http://localhost:8803/ %Q% %N% > %O%\job.log 2>&1
echo exit %ERRORLEVEL% >> %O%\job.log

@echo off
rem Usage: run.bat fridges\Main   (or fridges\Verification, experiments\Factors, ...)
chcp 65001 >nul
cd /d "%~dp0"
java -Dstdout.encoding=UTF-8 "src\%1.java"

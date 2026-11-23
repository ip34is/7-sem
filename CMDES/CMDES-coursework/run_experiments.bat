@echo off
rem Усі експерименти по черзі; результати і рисунки — в теці results.
chcp 65001 >nul
cd /d "%~dp0"
for %%c in (experiments\Transient experiments\Replications experiments\Distribution experiments\Factors experiments\Proposals experiments\Trajectory experiments\Speed) do (
  echo ==== %%c
  java -Dstdout.encoding=UTF-8 "src\%%c.java"
)
python plots.py

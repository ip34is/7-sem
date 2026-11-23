@echo off
rem Перевірка власного алгоритму бібліотекою PetriObjModelPaint (шлях до jar можна задати змінною PETRI_JAR).
chcp 65001 >nul
if "%PETRI_JAR%"=="" set "PETRI_JAR=%USERPROFILE%\Downloads\PetriObjModelPaint\app\petri-swing-ui-windows.jar"
java -Dstdout.encoding=UTF-8 -cp "%PETRI_JAR%" "%~dp0check\LibraryCheck.java"

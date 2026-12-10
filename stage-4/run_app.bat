@echo off
rem Starts the PMO web application on http://127.0.0.1:5000
rem The reasoner needs Java: uses Java on PATH, or the Java bundled with Protege if found.
cd /d "%~dp0"
if exist "%~dp0..\..\Protege-5.6.9-win\Protege-5.6.9\jre\bin\java.exe" set JAVA_EXE=%~dp0..\..\Protege-5.6.9-win\Protege-5.6.9\jre\bin\java.exe
python -m flask --app app run

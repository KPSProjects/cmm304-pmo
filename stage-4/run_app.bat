@echo off
rem Starts the PMO web application on http://127.0.0.1:5000
rem The reasoner needs Java: uses Java on PATH, or the java.exe named by JAVA_EXE if set.
cd /d "%~dp0"
python -m flask --app app run

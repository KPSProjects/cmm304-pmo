@echo off
rem Starts Apache Jena Fuseki 4.10 with the PMO configuration (config.ttl).
rem Needs Java 11 or later: uses Java on PATH, or the java.exe named by JAVA_EXE if set.
cd /d "%~dp0"
set "FUSEKI_HOME=%~dp0apache-jena-fuseki-4.10.0"
set "FUSEKI_BASE=%~dp0run"
set "JAVA=java"
if defined JAVA_EXE set "JAVA=%JAVA_EXE%"
if not exist "%FUSEKI_HOME%\fuseki-server.jar" (
  echo Fuseki not found. Unzip apache-jena-fuseki-4.10.0.zip into this folder first.
  pause
  exit /b 1
)
rem The classpath adds useragent\pmo-useragent.jar, which gives federated (SERVICE) calls a
rem descriptive User-Agent: Wikidata refuses the default "Java-http-client" name.
"%JAVA%" -cp "%FUSEKI_HOME%\fuseki-server.jar;%~dp0useragent\pmo-useragent.jar" org.apache.jena.fuseki.cmd.FusekiCmd --config=config.ttl
echo.
echo Fuseki stopped. Read any error above, then press a key to close.
pause

@echo off
rem Starts Apache Jena Fuseki 4.10 with the PMO configuration (config.ttl).
rem Needs Java 11 or later. Uses the Java bundled with Protege if it sits in the folder
rem above the repository, otherwise Java on PATH.
cd /d "%~dp0"
set "FUSEKI_HOME=%~dp0apache-jena-fuseki-4.10.0"
set "FUSEKI_BASE=%~dp0run"
set "JAVA=java"
if exist "%~dp0..\..\..\Protege-5.6.9-win\Protege-5.6.9\jre\bin\java.exe" set "JAVA=%~dp0..\..\..\Protege-5.6.9-win\Protege-5.6.9\jre\bin\java.exe"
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

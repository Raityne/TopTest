@echo off
cd /d "%~dp0"
docker inspect --format "{{.State.Running}}" backend-api-1 | findstr true >nul
if errorlevel 1 (
 echo Start backend-api-1 in Docker Desktop first.
 pause
 exit /b 1
)
echo Keep this window open. Visit http://localhost:8080
docker run --rm --network backend_default -p 127.0.0.1:8080:8080 -v "%cd%:/web:ro" -w /web -e API_HOST=api backend-api:latest python server.py
pause

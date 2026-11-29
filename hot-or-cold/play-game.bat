@echo off
cd /d "%~dp0"
where python >nul 2>nul && (python serve_game.py) || (py serve_game.py)
pause

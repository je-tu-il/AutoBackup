@echo off
title AutoBackup Suite
cd /d "%~dp0"
python backup_gui.py
if errorlevel 1 (
    echo.
    echo Une erreur est survenue lors du lancement de l'application.
    pause
)

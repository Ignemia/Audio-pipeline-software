@echo off
rem Opens "Voice specialists": networks for one sound each, and the one they become.
cd /d "%~dp0..\.."
start "" /belownormal ".venv-train\Scripts\pythonw.exe" "tools\vad_training\formant_training_cli\__init__.py" studio

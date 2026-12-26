@echo off
rem Opens "Voice specialists", drawn by the graphics card. Opening it starts no training.
cd /d "%~dp0..\.."
rem A shell that hides the graphics card from its tests must not hide it from the trainings.
set "CUDA_VISIBLE_DEVICES="
set "OMP_NUM_THREADS="
start "" /belownormal ".venv-train\Scripts\pythonw.exe" "tools\voice_specialists\__init__.py"

@echo off
rem Opens "Voice specialists": networks for one sound each, and the one they become.
cd /d "%~dp0..\.."
rem A shell that hides the graphics card from its tests must not hide it from the trainings.
set "CUDA_VISIBLE_DEVICES="
set "OMP_NUM_THREADS="
start "" /belownormal ".venv-train\Scripts\pythonw.exe" "tools\vad_training\formant_training_cli\__init__.py" studio

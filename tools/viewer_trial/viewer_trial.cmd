@echo off
rem Opens the trial of the new window. It only reads the trainings; settings in it are a copy.
cd /d "%~dp0..\.."
rem A shell that hides the graphics card from its tests must not hide it from this window.
set "CUDA_VISIBLE_DEVICES="
set "OMP_NUM_THREADS="
start "" /belownormal ".venv-train\Scripts\pythonw.exe" "tools\viewer_trial\__init__.py"

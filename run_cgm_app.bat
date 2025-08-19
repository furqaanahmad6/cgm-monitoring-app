@echo off
echo ========================================
echo    Enhanced CGM Analyzer
echo ========================================
echo.

cd /d "%~dp0"

echo Activating virtual environment...
call cgm_env\Scripts\activate.bat

echo.
echo Starting CGM application...
echo Open your browser to: http://localhost:8501
echo Press Ctrl+C to stop the app
echo.

python -m streamlit run app.py

echo.
echo Application stopped.
pause

"C:/Users/HP/Downloads/CGM Module/new-cgm-app/cgm_env/Scripts/Activate.ps1"
".\run_cgm_app.bat"
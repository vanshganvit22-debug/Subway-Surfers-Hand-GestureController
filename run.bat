@echo off
echo Starting Subway Surfers Hand Gesture Controller using Python 3.12...
"C:\Users\Ganvit Vansh\AppData\Local\Programs\Python\Python312\python.exe" main.py
if %errorlevel% neq 0 (
    echo.
    echo Something went wrong. Checking if standard python command works...
    python main.py
)
pause

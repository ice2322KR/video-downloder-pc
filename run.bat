@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo  동영상 다운로더 - 파이썬으로 바로 실행
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [오류] Python을 찾을 수 없습니다.
    echo        https://www.python.org/downloads/ 에서 Python 3.10 이상을 설치하고
    echo        설치 첫 화면에서 "Add python.exe to PATH" 를 꼭 체크하세요.
    echo.
    pause
    exit /b 1
)

python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 (
    echo [오류] Python 3.9 이상이 필요합니다. 최신 Python을 설치해 주세요.
    echo        https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [1/2] 필요한 패키지를 확인하고 설치합니다...
python -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo [오류] 패키지 설치에 실패했습니다. 인터넷 연결을 확인한 뒤 다시 실행해 주세요.
    echo.
    pause
    exit /b 1
)

echo [2/2] 프로그램을 실행합니다...
python app.py
if errorlevel 1 (
    echo.
    echo [알림] 프로그램이 오류로 종료되었습니다. 위의 메시지를 확인해 주세요.
    echo.
    pause
)

endlocal

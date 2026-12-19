@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ==================================================
echo  동영상 다운로더 - Windows 실행 파일(.exe) 빌드
echo ==================================================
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

echo [1/3] 필요한 패키지(yt-dlp, PyInstaller)를 설치합니다...
python -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo [오류] 패키지 설치에 실패했습니다. 인터넷 연결을 확인한 뒤 다시 실행해 주세요.
    echo.
    pause
    exit /b 1
)

echo [2/3] VideoDownloader.exe 를 빌드합니다. 처음에는 1~3분 정도 걸립니다...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name VideoDownloader --collect-all yt_dlp app.py
if errorlevel 1 (
    echo [오류] 빌드에 실패했습니다. 위의 메시지를 확인해 주세요.
    echo.
    pause
    exit /b 1
)

echo.
echo [3/3] 빌드 완료!
echo       결과 파일: dist\VideoDownloader.exe
echo.
echo  * ffmpeg.exe 를 dist 폴더에 함께 넣으면 고화질 병합과 MP3 변환을 쓸 수 있습니다.
echo    자세한 방법은 README.md 를 참고하세요.
echo.
pause
endlocal

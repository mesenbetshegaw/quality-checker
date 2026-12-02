@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
set "DEVICE=%~1"
set "API_BASE_URL=%ETHIOGUARD_API_BASE_URL%"
if not defined DEVICE set "DEVICE=web-server"

rem Every platform sends scans to the API, which loads the PyTorch checkpoints.
if not exist "%ROOT%ml\exports\retrained\birr_model.pth" (
    echo ERROR: Missing ml\exports\retrained\birr_model.pth
    exit /b 1
)
if not exist "%ROOT%ml\exports\retrained\food_model.pth" (
    echo ERROR: Missing ml\exports\retrained\food_model.pth
    exit /b 1
)
where flutter >nul 2>&1
if errorlevel 1 (
    echo ERROR: Flutter was not found on PATH. Install Flutter or add its bin folder to PATH.
    exit /b 1
)

rem Prefer an existing Python on PATH when it already has the backend packages.
set "PYTHON="
for /f "delims=" %%P in ('where python 2^>nul') do (
    if not defined PYTHON (
        "%%P" -c "import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(name) for name in ('fastapi','uvicorn','numpy','PIL','psycopg','torch','torchvision','cv2')) else 1)" >nul 2>&1
        if not errorlevel 1 set "PYTHON=%%P"
    )
)
if not defined PYTHON set "PYTHON=%ROOT%backend\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo No project Python environment was found. Creating backend\.venv...
    set "BOOTSTRAP=%ROOT%ml\venv\Scripts\python.exe"
    if exist "%BOOTSTRAP%" (
        "%BOOTSTRAP%" -m venv "%ROOT%backend\.venv"
    ) else (
        where py >nul 2>&1
        if not errorlevel 1 (
            py -3 -m venv "%ROOT%backend\.venv"
        ) else (
            where python >nul 2>&1
            if errorlevel 1 (
                echo ERROR: Install Python 3 and add it to PATH.
                exit /b 1
            )
            python -m venv "%ROOT%backend\.venv"
        )
    )
    if errorlevel 1 (
        echo ERROR: Could not create backend\.venv.
        exit /b 1
    )
    set "PYTHON=%ROOT%backend\.venv\Scripts\python.exe"
)

"%PYTHON%" -c "import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(name) for name in ('fastapi','uvicorn','numpy','PIL','psycopg','torch','torchvision','cv2')) else 1)" >nul 2>&1
if errorlevel 1 (
    echo Installing backend Python requirements...
    "%PYTHON%" -m pip install -r "%ROOT%backend\requirements.txt"
    if errorlevel 1 (
        echo ERROR: Backend dependency installation failed.
        exit /b 1
    )
)

if not exist "%ROOT%mobile\.dart_tool\package_config.json" (
    echo Resolving Flutter packages...
    pushd "%ROOT%mobile"
    call flutter pub get
    set "PUB_EXIT=%ERRORLEVEL%"
    popd
    if not "%PUB_EXIT%"=="0" (
        echo ERROR: Flutter package setup failed.
        exit /b %PUB_EXIT%
    )
)

curl.exe --fail --silent --show-error --max-time 2 http://127.0.0.1:8000/openapi.json -o nul >nul 2>&1
if errorlevel 1 (
    echo Starting the backend and bundled ML models on http://127.0.0.1:8000
    start "" /B /D "%ROOT%backend" "%PYTHON%" -m uvicorn main:app --host 0.0.0.0 --port 8000
) else (
    curl.exe --fail --silent --show-error --max-time 2 http://127.0.0.1:8000/model/version | findstr /C:"2.0.0" >nul
    if errorlevel 1 (
        echo ERROR: A backend with a different model version is already running on port 8000.
        echo Stop that backend and run this script again.
        exit /b 1
    )
    echo PyTorch backend 2.0.0 is already responding on http://127.0.0.1:8000
)

echo Starting the mobile app on device: %DEVICE%
pushd "%ROOT%mobile"
if /I "%DEVICE%"=="chrome" (
    call flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5000
) else if /I "%DEVICE%"=="web-server" (
    call flutter run -d web-server --web-hostname 127.0.0.1 --web-port 5000
) else (
    if defined API_BASE_URL (
        call flutter run -d "%DEVICE%" --dart-define=ETHIOGUARD_API_BASE_URL=%API_BASE_URL%
    ) else (
        call flutter run -d "%DEVICE%"
    )
)
set "APP_EXIT=%ERRORLEVEL%"
popd
exit /b %APP_EXIT%

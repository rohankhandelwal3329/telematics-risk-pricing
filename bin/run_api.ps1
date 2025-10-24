param(
    [int]$Port = 8000
)

if (-not (Test-Path -Path "venv")) {
    python -m venv venv
}

./venv/Scripts/python.exe -m pip install --upgrade pip
./venv/Scripts/pip.exe install -r requirements.txt

./venv/Scripts/uvicorn.exe src.app:app --host 0.0.0.0 --port $Port --reload



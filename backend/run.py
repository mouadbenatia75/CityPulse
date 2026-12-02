
import os
import sys
import subprocess
import venv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / "venv"
REQUIREMENTS = BASE_DIR / "requirements.txt"

# Virtual environment Python executable
if os.name == "nt":
    PYTHON = VENV_DIR / "Scripts" / "python.exe"
else:
    PYTHON = VENV_DIR / "bin" / "python"

def setup_environment():
    # Create virtual environment
    if not PYTHON.exists():
        print("Creating virtual environment...")
        venv.create(VENV_DIR, with_pip=True)

    # Upgrade pip
    print("Checking pip...")
    subprocess.check_call([
        str(PYTHON), "-m", "pip",
        "install", "--upgrade", "pip"
    ])

    # Install requirements
    print("Checking project dependencies...")
    subprocess.check_call([
        str(PYTHON), "-m", "pip",
        "install", "-r", str(REQUIREMENTS)
    ])

    print("Environment ready!")

def start_server():
    print("Starting CityPulse API...")

    subprocess.call([
        str(PYTHON), "-m", "uvicorn",
        "main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ], cwd=BASE_DIR)

if __name__ == "__main__":
    try:
        setup_environment()
        start_server()
    except KeyboardInterrupt:
        print("\nCityPulse stopped.")
    except subprocess.CalledProcessError as error:
        print(f"Startup failed: {error}")
        sys.exit(1)

import subprocess
import sys


def main():
    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    )
    ui = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.address", "127.0.0.1", "--server.port", "8501"],
    )
    try:
        api.wait()
        ui.wait()
    finally:
        api.terminate()
        ui.terminate()


if __name__ == "__main__":
    main()

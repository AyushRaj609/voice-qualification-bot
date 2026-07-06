import subprocess
import sys
import time

def main():
    print("Starting system services...")
    
    # Start FastAPI backend
    backend_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
    )
    print("FastAPI Backend running on http://localhost:8000")

    # Give the backend a brief moment to bind to the port
    time.sleep(1.5)

    # Start Streamlit frontend
    frontend_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "streamlit_app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
    )
    print("Streamlit Frontend running on http://localhost:8501")

    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\nReceived stop signal. Shutting down services...")
        backend_process.terminate()
        frontend_process.terminate()
        
        backend_process.wait()
        frontend_process.wait()
        print("All services stopped.")

if __name__ == "__main__":
    main()

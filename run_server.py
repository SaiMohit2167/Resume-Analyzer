"""
run_server.py — Production server launcher for Smart Resume Analyzer.
Serves the Flask app using Waitress (a production-grade WSGI server).
Run this directly, or use start_server.bat to launch it in the background.
"""
import os

from waitress import serve

from app import app

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    threads = int(os.environ.get("THREADS", 4))

    print(f"Smart Resume Analyzer running on http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    serve(app, host=host, port=port, threads=threads)
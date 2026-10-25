"""
RoadSafe Unified Launcher
AI-Powered Road Damage Detection & Accident Risk Assessment Platform
"""

import os
import sys
import webbrowser
import threading
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.connection import init_db
from backend.database.seed import seed_database
from backend.services.detector_service import get_detector


def print_banner(host: str, port: int):
    print("\n" + "=" * 65)
    print("      ROADSAFE — AI Road Damage & Risk Assessment Platform")
    print("                 ML + HCI Project | IIIT Pune")
    print("=" * 65)
    print(f" Web Application URL : http://localhost:{port}")
    print(f" Swagger API Docs    : http://localhost:{port}/docs")
    print(f" API Health Check    : http://localhost:{port}/api/health")
    print(f" Model Status Check  : http://localhost:{port}/api/model-status")
    print("-" * 65)
    print(" Sample test images are available in: sample_images/")
    print(" Press Ctrl+C at any time to stop the server.")
    print("=" * 65 + "\n")


def open_browser_delayed(url: str, delay: float = 1.2):
    def _open():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass
    threading.Thread(target=_open, daemon=True).start()


def main():
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")

    # 1. Initialize DB and seed
    init_db()
    seed_database()

    # 2. Check model status
    detector = get_detector()
    status = detector.get_status()
    if status["loaded"]:
        print(f"[Model] YOLO Road Damage Detector ready (Weights: {status['weights_path']})")
    else:
        print(f"[Model] Notice: {status['message']}")

    # 3. Print Banner
    print_banner(host, port)

    # 4. Open browser
    if os.getenv("NO_BROWSER", "0") != "1":
        open_browser_delayed(f"http://localhost:{port}")

    # 5. Start Uvicorn
    import uvicorn
    uvicorn.run("backend.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()

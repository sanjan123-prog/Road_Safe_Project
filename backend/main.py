import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.connection import init_db
from backend.database.seed import seed_database
from backend.api.routes import router as api_router
from backend.services.detector_service import get_detector


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables and seed if empty
    print("[Startup] Initializing SQLite database...")
    init_db()
    seed_database()
    
    # Initialize / check detector
    detector = get_detector()
    det_status = detector.get_status()
    print(f"[Startup] Detector status: {det_status['message']}")
    
    # Ensure upload directories exist
    (PROJECT_ROOT / "uploads" / "originals").mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "uploads" / "annotated").mkdir(parents=True, exist_ok=True)
    
    yield
    print("[Shutdown] RoadSafe API shutting down.")


app = FastAPI(
    title="RoadSafe API",
    description="AI-Powered Road Damage Detection & Accident Risk Assessment Backend",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_SERVER_ERROR", "detail": str(exc)}
    )

# Include API routes
app.include_router(api_router)

# Mount upload directory for serving original and annotated images
uploads_dir = PROJECT_ROOT / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Mount sample images
sample_dir = PROJECT_ROOT / "sample_images"
sample_dir.mkdir(parents=True, exist_ok=True)
app.mount("/sample_images", StaticFiles(directory=str(sample_dir)), name="sample_images")

# Frontend routes & static serving (with no-cache headers for dev/hot-reloading)
NO_CACHE_HEADERS = {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"}

@app.get("/")
async def serve_index():
    return FileResponse(PROJECT_ROOT / "index.html", headers=NO_CACHE_HEADERS)

@app.get("/styles.css")
async def serve_css():
    return FileResponse(PROJECT_ROOT / "styles.css", media_type="text/css", headers=NO_CACHE_HEADERS)

@app.get("/script.js")
async def serve_js():
    return FileResponse(PROJECT_ROOT / "script.js", media_type="application/javascript", headers=NO_CACHE_HEADERS)

@app.get("/api.js")
async def serve_api_client():
    api_js_path = PROJECT_ROOT / "api.js"
    if api_js_path.exists():
        return FileResponse(api_js_path, media_type="application/javascript", headers=NO_CACHE_HEADERS)
    return JSONResponse(status_code=404, content={"detail": "Not found"})


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)

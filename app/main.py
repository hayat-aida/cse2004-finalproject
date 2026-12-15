import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, ProgrammingError
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import Base, engine
from .models import Recording
from .routers import contribute, dictionary, recordings, translate

app = FastAPI(title="Harari Translator API", version="0.1.0")
log = logging.getLogger("uvicorn.error")


# Turn unexpected errors into a readable message for the website
# (the full traceback is still printed in the terminal).
@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.exception("Error while handling %s %s", request.method, request.url.path)
    if isinstance(exc, OperationalError):
        detail = "Can't reach the database. Check DATABASE_URL in .env (and, for a local database, that Docker Desktop is running)."
    elif isinstance(exc, ProgrammingError) and "does not exist" in str(exc):
        detail = "The database is missing its tables. Run: python scripts/setup_database.py"
    else:
        detail = f"Server error ({type(exc).__name__}): {exc}"[:400]
    return JSONResponse(status_code=500, content={"detail": detail})

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Every API route lives under /api (e.g. POST /api/translate), so it never
# collides with the React pages (/dictionary, /contribute, ...).
app.include_router(translate.router, prefix="/api")
app.include_router(dictionary.router, prefix="/api")
app.include_router(contribute.router, prefix="/api")
app.include_router(recordings.router, prefix="/api")


@app.on_event("startup")
def create_new_tables():
    # Adds tables introduced after the database was first set up (currently: recordings).
    try:
        Base.metadata.create_all(engine, tables=[Recording.__table__])
        with engine.begin() as conn:  # column added after the table was first created
            conn.execute(text("ALTER TABLE recordings ADD COLUMN IF NOT EXISTS audio BYTEA"))
    except Exception as e:  # database not running yet; requests will report it
        log.warning("Couldn't create the recordings table yet: %s", e)


@app.get("/api/health")
def health():
    # The website uses these to hide features the server has turned off.
    return {"status": "ok", "speech_to_text": settings.asr_enabled}


# ---- Serve the built React app (web/dist) in production ----------------------
# During development you run `npm run dev` in web/ instead, and Vite forwards /api here.
DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        file = (DIST / path).resolve()
        if path and file.is_file() and DIST in file.parents:
            return FileResponse(file)
        return FileResponse(DIST / "index.html")  # let React Router handle the page

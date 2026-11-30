from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routers import contribute, dictionary, translate

app = FastAPI(title="Harari Translator API", version="0.1.0")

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


@app.get("/api/health")
def health():
    return {"status": "ok"}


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

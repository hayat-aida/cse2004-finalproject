from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import contribute, dictionary, translate

app = FastAPI(title="Harari Translator API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(translate.router)
app.include_router(dictionary.router)
app.include_router(contribute.router)


@app.get("/health")
def health():
    return {"status": "ok"}

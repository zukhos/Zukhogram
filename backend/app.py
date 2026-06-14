from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.engine import make_url

from .config import settings
from .database import create_tables
from .routes import auth, messages, users
from .storage import ensure_storage


app = FastAPI(title="Zukhogram", version="0.1.0")
app.mount("/static", StaticFiles(directory=settings.frontend_dir), name="static")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(messages.router)


@app.on_event("startup")
def on_startup() -> None:
    ensure_storage()
    create_tables()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(settings.frontend_dir / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "app": settings.app_name,
        "database": make_url(settings.database_url).drivername,
        "dataDir": str(settings.data_dir),
        "maxUploadMb": settings.max_upload_mb,
    }

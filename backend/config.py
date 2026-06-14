import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file() -> None:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    if not value:
        return default

    path = Path(value)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


load_env_file()


@dataclass(frozen=True)
class Settings:
    app_name: str
    database_url: str
    data_dir: Path
    frontend_dir: Path
    max_upload_mb: int

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def export_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings(
    app_name="Zukhogram",
    database_url=os.getenv(
        "ZUKHOGRAM_DATABASE_URL",
        os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/zukhogram"),
    ),
    data_dir=env_path("ZUKHOGRAM_DATA_DIR", BASE_DIR / "server_data"),
    frontend_dir=BASE_DIR / "frontend",
    max_upload_mb=int(os.getenv("ZUKHOGRAM_MAX_UPLOAD_MB", "1024")),
)

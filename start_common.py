import importlib.util
import os
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
PORT = 54321
REQUIRED_MODULES = ("fastapi", "uvicorn", "sqlalchemy", "psycopg", "multipart")


def ensure_dependencies() -> None:
    missing = [name for name in REQUIRED_MODULES if importlib.util.find_spec(name) is None]
    if not missing:
        return

    print("Missing dependencies:", ", ".join(missing))
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")])


def ensure_server_ready() -> None:
    os.chdir(BASE_DIR)
    ensure_dependencies()

    from backend.config import settings
    from backend.database import check_database

    try:
        check_database()
    except RuntimeError as exc:
        print()
        print(exc)
        print(f"Current database URL: {settings.database_url}")
        print(f"Edit database URL in: {BASE_DIR / '.env'}")
        print("Example:")
        print('ZUKHOGRAM_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/zukhogram')
        print("Then run:")
        print(".\\.venv\\Scripts\\python.exe initZukhogramDatabase.py")
        raise SystemExit(1)


def start_server(host: str, database_checked: bool = False) -> None:
    if not database_checked:
        ensure_server_ready()

    import uvicorn

    print()
    print("Zukhogram server is starting...")
    print(f"Local URL:  http://127.0.0.1:{PORT}")
    if host == "0.0.0.0":
        print(f"Public URL: run probros.py, then use the External URL from probros_result.txt")
    print("Press Ctrl+C in this window to stop the server.")
    print()

    uvicorn.run("backend.app:app", host=host, port=PORT)

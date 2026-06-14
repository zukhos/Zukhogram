import subprocess
import sys

from start_common import BASE_DIR, ensure_server_ready, start_server


def main() -> None:
    ensure_server_ready()
    print("Preparing port forwarding...")
    subprocess.call([sys.executable, str(BASE_DIR / "probros.py")])
    start_server("0.0.0.0", database_checked=True)


if __name__ == "__main__":
    main()

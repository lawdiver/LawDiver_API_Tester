"""Start the local LawDiver API Tester.

First run on a fresh clone creates .venv, installs requirements, copies
.env.example to .env, and opens the browser. After that, double-click this
file or run `python run.py`.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PREFERRED_PORT = 8765


def _venv_python() -> Path:
    if os.name == "nt":
        return ROOT / ".venv" / "Scripts" / "python.exe"
    return ROOT / ".venv" / "bin" / "python"


def _same_exe(left: Path, right: Path) -> bool:
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def _pause() -> None:
    # A double-clicked console closes the moment this process exits, which
    # looks like the click did nothing. Wait so the message stays on screen.
    try:
        input("Press Enter to close this window...")
    except EOFError:
        pass


def _deps_ready(python: Path) -> bool:
    probe = subprocess.run(
        [str(python), "-c", "import uvicorn, fastapi, httpx, dotenv, multipart"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return probe.returncode == 0


def _bootstrap() -> None:
    """Create the venv, install dependencies, and re-run inside that venv."""
    venv_python = _venv_python()
    if not venv_python.is_file():
        print("First run: creating .venv ...")
        subprocess.check_call([sys.executable, "-m", "venv", str(ROOT / ".venv")], cwd=ROOT)
    if not _deps_ready(venv_python):
        print("First run: installing dependencies. This can take a minute.")
        subprocess.check_call(
            [str(venv_python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
            cwd=ROOT,
        )
    if not _same_exe(Path(sys.executable), venv_python):
        raise SystemExit(subprocess.call([str(venv_python), str(ROOT / "run.py"), *sys.argv[1:]]))


def _ensure_env() -> None:
    env_path = ROOT / ".env"
    example = ROOT / ".env.example"
    if env_path.is_file() or not example.is_file():
        return
    env_path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
    print("Created .env from .env.example.")
    print("Paste your key from https://lawdiver.com/account?tab=api-keys into .env, then restart.")


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((HOST, port))
        except OSError:
            return False
    return True


def _choose_port() -> int:
    if _port_free(PREFERRED_PORT):
        return PREFERRED_PORT
    for port in range(PREFERRED_PORT + 1, PREFERRED_PORT + 20):
        if _port_free(port):
            return port
    raise RuntimeError(f"No free port from {PREFERRED_PORT} through {PREFERRED_PORT + 19}.")


def main() -> None:
    os.chdir(ROOT)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    _bootstrap()
    _ensure_env()

    import uvicorn

    port = _choose_port()
    url = f"http://{HOST}:{port}/"
    if port != PREFERRED_PORT:
        print(f"Port {PREFERRED_PORT} is already in use, so the tester is starting at {url}")
    else:
        print(f"LawDiver API Tester: {url}")

    def _open_browser() -> None:
        time.sleep(0.8)
        webbrowser.open(url)

    threading.Thread(target=_open_browser, daemon=True).start()
    # Watch only the app, not .venv. A fresh install's virtualenv is large
    # enough that watching the whole folder keeps the first start from finishing.
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=port,
        reload=True,
        reload_dirs=[str(ROOT / "app"), str(ROOT / "static")],
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except SystemExit:
        raise
    except Exception as exc:
        print(f"The API tester did not start: {exc}")
        _pause()
        raise SystemExit(1) from exc

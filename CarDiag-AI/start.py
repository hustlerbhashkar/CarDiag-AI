"""Start the prebuilt local application. Run with Python 3.11 or newer."""

from pathlib import Path
import hashlib
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
URL = "http://127.0.0.1:8000"


def install_and_launch():
    python = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = ENV / ".cardiag-requirements"
    signature = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    if not python.is_file():
        print("Creating a private Python environment for CarDiag-AI…", flush=True)
        venv.EnvBuilder(with_pip=True).create(ENV)
    if not marker.exists() or marker.read_text() != signature:
        print(
            "Installing the Python dependencies. First-time setup requires internet.",
            flush=True,
        )
        subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-r",
                str(REQUIREMENTS),
            ],
            check=True,
        )
        marker.write_text(signature)
    return subprocess.call(
        [str(python), str(Path(__file__).resolve()), "--serve"], cwd=ROOT
    )


def serve():
    import uvicorn

    if not (ROOT / "frontend/dist/index.html").exists():
        raise SystemExit(
            "The web build is missing. Extract the complete project archive, or rebuild frontend using npm run build."
        )
    if not os.getenv("CARDIAG_ADMIN_PASSWORD"):
        os.environ["CARDIAG_ADMIN_PASSWORD"] = secrets.token_urlsafe(16)
        print(
            "Local administrator password for this run:",
            os.environ["CARDIAG_ADMIN_PASSWORD"],
            flush=True,
        )
    elif len(os.environ["CARDIAG_ADMIN_PASSWORD"]) < 12:
        raise SystemExit("Use at least 12 characters for CARDIAG_ADMIN_PASSWORD.")
    # Reserve the port before opening a browser so a busy port cannot open an unrelated site.
    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", 8000))
        sock.listen(128)
    except OSError as e:
        sock.close()
        raise SystemExit(
            "Port 8000 is unavailable. Close the earlier CarDiag-AI server or use the manual startup instructions."
        ) from e

    def open_when_ready():
        for _ in range(60):
            try:
                with urllib.request.urlopen(URL + "/openapi.json", timeout=0.5) as res:
                    if res.status == 200:
                        break
            except OSError:
                time.sleep(0.2)
        else:
            return
        webbrowser.open(URL)

    if not os.getenv("CARDIAG_NO_BROWSER"):
        threading.Thread(target=open_when_ready, daemon=True).start()
    print(
        "CarDiag-AI is available at",
        URL,
        "\nKeep this window open. Press Ctrl+C to stop.",
        flush=True,
    )
    try:
        uvicorn.Server(
            uvicorn.Config("backend.app:app", host="127.0.0.1", port=8000)
        ).run(sockets=[sock])
    finally:
        sock.close()
    return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    if sys.version_info < (3, 11):
        sys.exit("Install Python 3.11 or newer, then run this launcher again.")
    try:
        sys.exit(serve() if "--serve" in sys.argv else install_and_launch())
    except subprocess.CalledProcessError as exc:
        sys.exit(
            f"Installation failed (exit {exc.returncode}). Check the connection and rerun the launcher."
        )
    except KeyboardInterrupt:
        pass

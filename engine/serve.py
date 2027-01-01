"""Start the loopback web server and local worker."""

import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def wait_ready(process, predicate, label):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and process.poll() is None:
        try:
            if predicate():
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.1)
    raise SystemExit(f"{label} did not start. Check the console and port.")


def main(port=8765, browser=True, stop=None):
    if not 1024 <= port <= 65535:
        raise SystemExit("Choose a port from 1024 to 65535.")
    if sys.version_info[:2] < (3, 12):
        raise SystemExit("Python 3.12 or newer is required.")
    php = shutil.which("php")
    if php is None:
        raise SystemExit("PHP CLI was not found on PATH.")
    check = subprocess.run(
        [
            php,
            "-r",
            "exit(PHP_VERSION_ID >= 80300 && extension_loaded('session') ? 0 : 1);",
        ],
        check=False,
    )
    if check.returncode:
        raise SystemExit("PHP CLI 8.3 or newer with sessions is required.")
    url = f"http://127.0.0.1:{port}/"
    with contextlib.ExitStack() as stack:
        instance = uuid.uuid4().hex
        group = (
            {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
            if os.name == "nt"
            else {"start_new_session": True}
        )
        worker = subprocess.Popen(
            [sys.executable, "-u", "engine/worker.py", "--instance", instance],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            **group,
        )

        def stop_worker():
            worker.stdin.close()
            worker.wait()

        stack.callback(stop_worker)
        heartbeat = ROOT / "workspace" / "heartbeat.json"
        wait_ready(
            worker,
            lambda: json.loads(heartbeat.read_bytes()).get("instance") == instance,
            "The local worker",
        )
        server = subprocess.Popen(
            [
                php,
                "-d",
                "display_errors=0",
                "-d",
                "upload_max_filesize=20M",
                "-d",
                "post_max_size=22M",
                "-d",
                "session.use_strict_mode=1",
                "-S",
                f"127.0.0.1:{port}",
                "-t",
                "public",
            ],
            cwd=ROOT,
            env=dict(os.environ, DIGIVOX_PORT=str(port)),
            stdin=subprocess.DEVNULL,
            **group,
        )

        def stop_server():
            if server.poll() is None:
                server.terminate()
            server.wait()

        stack.callback(stop_server)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def responds():
            with opener.open(url + "?health=1", timeout=1) as response:
                return json.load(response).get("instance") == instance

        wait_ready(server, responds, "The local web server")
        print(f"Digivox SEO Workbench ready at {url} (Ctrl+C to stop)", flush=True)
        if browser:
            webbrowser.open(url)
        while server.poll() is None and worker.poll() is None:
            if stop is not None and stop.wait(0.5):
                return
            if stop is None:
                time.sleep(0.5)
        raise SystemExit("A local process stopped. Check the console.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        main(port=args.port, browser=not args.no_browser)
    except KeyboardInterrupt:
        pass

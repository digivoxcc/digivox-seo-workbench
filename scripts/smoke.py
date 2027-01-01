"""Run an HTTP smoke test with synthetic data in an isolated workspace."""

import io
import json
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib import error, request
from uuid import uuid4
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class NoPostRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, message, headers, url):
        if req.get_method() == "POST":
            return None
        return super().redirect_request(req, fp, code, message, headers, url)


def verify(root, url):
    opener = request.build_opener(
        request.ProxyHandler({}), request.HTTPCookieProcessor(), NoPostRedirect()
    )
    jobs = root / "workspace" / "jobs"

    def get(route=""):
        for attempt in range(3):
            try:
                with opener.open(url + route, timeout=8) as response:
                    return response.read()
            except (ConnectionResetError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(0.2)

    def expect_403(req):
        try:
            opener.open(req, timeout=8).close()
        except error.HTTPError as failure:
            if failure.code == 403:
                return
            raise
        raise AssertionError("Expected HTTP 403.")

    def submit(action, file=None, **fields):
        before = set(jobs.glob("*.json"))
        boundary = uuid4().hex
        fields.update(csrf=csrf, action=action)
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
            for key, value in fields.items()
        ]
        if file:
            parts.extend(
                [
                    f'--{boundary}\r\nContent-Disposition: form-data; name="upload"; filename="{file}"\r\n'
                    f"Content-Type: text/csv\r\n\r\n".encode(),
                    (root / "examples" / file).read_bytes(),
                    b"\r\n",
                ]
            )
        parts.append(f"--{boundary}--\r\n".encode())
        req = request.Request(
            url,
            data=b"".join(parts),
            headers={
                "Content-Type": "multipart/form-data; boundary=" + boundary,
            },
        )
        try:
            opener.open(req, timeout=8).close()
        except error.HTTPError as response:
            response.close()
            if response.code != 303:
                raise
        else:
            raise AssertionError("Expected HTTP 303 after form submission.")
        created = set(jobs.glob("*.json")) - before
        if len(created) != 1:
            raise AssertionError(f"Expected one job for {action}.")
        job = created.pop()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            value = json.loads(job.read_bytes())
            if value["status"] == "done":
                return value["id"]
            if value["status"] != "queued" and value["status"] != "running":
                raise AssertionError(
                    f"{action} did not complete: {value.get('error', value['status'])}"
                )
            time.sleep(0.1)
        raise TimeoutError(action)

    deadline = time.monotonic() + 25
    while True:
        try:
            home = get()
            break
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.2)
    assert b'<html lang="en">' in home and b"Create project" in home
    assert b"Digivox SEO Workbench help" in get("?page=help")
    assert "Проекты сайтов".encode() in get("?lang=ru")
    assert b'<html lang="en">' in get("?lang=en")
    csrf = re.search(rb'name="csrf" value="([^"]+)"', home)[1].decode()
    expect_403(request.Request(url, headers={"Host": "example.invalid"}))
    expect_403(request.Request(url, data=b"action=project_create"))
    assert not list(jobs.glob("*.json"))
    parent = submit("project_create", host="example.org", title="Example Coffee")
    revision = submit("project_import", "pages.csv", project=parent)
    providers = {}
    for source in ("gsc", "ga4", "metrika"):
        providers[source] = submit(
            "project_source",
            source + ".csv",
            project=parent,
            revision=revision,
            source=source,
            period="October 2026",
        )
    gsc = providers["gsc"]
    submit(
        "project_enrich",
        "wordstat.csv",
        project=parent,
        revision=revision,
        gsc_revision=gsc,
    )
    project = root / "workspace" / "projects" / parent
    current = json.loads((project / "current.json").read_bytes())
    bundle = next(item for item in current["packages"] if len(item["urls"]) == 2)
    filename = submit(
        "project_build",
        project=parent,
        revision=revision,
        gsc_revision=gsc,
        bundle=bundle["id"],
        brief="Write for independent reviewers.",
    )
    with ZipFile(io.BytesIO(get(f"?project_file={parent}/{filename}"))) as result:
        assert result.testzip() is None
        assert {
            "ga4.csv",
            "metrika.csv",
            "wordstat_semantics.json",
            "RUN_CHATGPT.md",
        } <= set(result.namelist())
        assert b"Write for independent reviewers." in result.read("USER_BRIEF.md")
    try:
        get(f"workspace/projects/{parent}/project.json")
    except error.HTTPError as response:
        assert response.code == 404
    else:
        raise AssertionError("Workspace data is inside the web root.")


def main():
    sys.path.insert(0, str(ROOT / "engine"))
    import serve

    with tempfile.TemporaryDirectory(prefix="digivox-smoke-") as directory:
        root = Path(directory)
        for folder in ("public", "engine", "examples"):
            shutil.copytree(
                ROOT / folder,
                root / folder,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        shutil.copyfile(ROOT / "VERSION", root / "VERSION")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        serve.ROOT = root
        stop = threading.Event()

        def run_server():
            try:
                serve.main(port=port, browser=False, stop=stop)
            except SystemExit as exc:
                print(exc, file=sys.stderr)

        running = threading.Thread(target=run_server, daemon=True)
        running.start()
        try:
            verify(root, f"http://localhost:{port}/")
        finally:
            stop.set()
            running.join(25)
            if running.is_alive():
                raise RuntimeError("The smoke-test processes did not stop.")
    print(
        "HTTP smoke passed: EN/RU, rejected cross-host and missing CSRF, all imports, ZIP, private workspace."
    )


if __name__ == "__main__":
    main()

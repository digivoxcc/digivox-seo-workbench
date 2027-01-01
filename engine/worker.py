"""Process queued project jobs in a single local worker."""

import argparse
import os
import sys
import threading
import time
from pathlib import Path

import projects
from store import Store


ROOT = Path(__file__).resolve().parents[1]


def execute(store, job):
    if not projects.IDENT.fullmatch(job["id"]):
        raise ValueError("Invalid job ID.")
    if job["action"] == "project_create":
        projects.create(store, job)
    elif job["action"] in {
        "project_import",
        "project_source",
        "project_enrich",
        "project_build",
    }:
        projects.run(store, job)
    else:
        raise ValueError("Unsupported project action.")


def queued_files(store, directory):
    for path in directory.glob("*.json"):
        if not projects.IDENT.fullmatch(path.stem):
            continue
        job = store.readj(path)
        if (
            isinstance(job, dict)
            and path.stem == job.get("id")
            and isinstance(job.get("created"), (int, float))
        ):
            yield path, job


def run_worker(store, instance):
    workspace = store.W
    jobs = workspace / "jobs"
    jobs.mkdir(parents=True, exist_ok=True)
    (workspace / "uploads").mkdir(exist_ok=True)
    stopping = threading.Event()

    def pulse():
        while not stopping.is_set():
            store.putj(
                workspace / "heartbeat.json",
                {"time": time.time(), "instance": instance},
            )
            stopping.wait(2)

    def monitor():
        sys.stdin.buffer.read(1)
        stopping.set()

    with (workspace / "worker.lock").open("a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if not lock.tell():
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit("Another worker owns this workspace.") from None
        heartbeat = threading.Thread(target=pulse, daemon=True)
        threading.Thread(target=monitor, daemon=True).start()
        for path, job in queued_files(store, jobs):
            if job.get("status") == "running":
                job.update(
                    status="interrupted",
                    error="The worker stopped. Submit the operation again.",
                )
                store.putj(path, job)
        heartbeat.start()
        try:
            while not stopping.is_set():
                pending = (
                    (path, job)
                    for path, job in queued_files(store, jobs)
                    if job.get("status") == "queued"
                )
                item = min(
                    pending, key=lambda x: (x[1]["created"], x[1]["id"]), default=None
                )
                if item is None:
                    stopping.wait(0.35)
                    continue
                path, job = item
                job["status"] = "running"
                store.putj(path, job)
                try:
                    execute(store, job)
                except ValueError as exc:
                    job.update(status="failed", error=str(exc)[:300])
                except (OSError, KeyError, TypeError):
                    job.update(
                        status="failed",
                        error="The workspace or job is invalid. Check free disk space and input files.",
                    )
                else:
                    job["status"] = "done"
                job["finished"] = time.time()
                store.putj(path, job)
        finally:
            stopping.set()
            heartbeat.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", required=True)
    args = parser.parse_args()
    run_worker(Store(ROOT / "workspace"), args.instance)

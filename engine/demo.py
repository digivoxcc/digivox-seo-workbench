"""Build an example editorial ZIP without starting PHP."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

from store import Store
from worker import execute


ROOT = Path(__file__).resolve().parents[1]


def build(output):
    with tempfile.TemporaryDirectory(prefix="digivox-demo-") as directory:
        workspace = Path(directory)
        (workspace / "uploads").mkdir()
        store = Store(workspace)
        pid, revision, gsc, ga4, metrika, wordstat, export = (
            key * 32 for key in "abcdef0"
        )

        def job(action, job_id, sample=None, **options):
            if sample:
                shutil.copyfile(
                    ROOT / "examples" / sample,
                    workspace / "uploads" / (job_id + ".csv"),
                )
            execute(store, {"id": job_id, "project": pid, "action": action, **options})

        job("project_create", pid, host="example.org", title="Example Coffee")
        job("project_import", revision, "pages.csv")
        for source, job_id in (("gsc", gsc), ("ga4", ga4), ("metrika", metrika)):
            job(
                "project_source",
                job_id,
                source + ".csv",
                revision=revision,
                source=source,
                period="October 2026",
            )
        job(
            "project_enrich",
            wordstat,
            "wordstat.csv",
            revision=revision,
            gsc_revision=gsc,
        )
        project = workspace / "projects" / pid
        plan = json.loads((project / "current.json").read_bytes())
        package = next(
            package for package in plan["packages"] if len(package["urls"]) == 2
        )
        job(
            "project_build",
            export,
            revision=revision,
            gsc_revision=gsc,
            bundle=package["id"],
        )
        archive = project / "exports" / (export + ".zip")
        with ZipFile(archive) as check:
            if check.testzip() is not None:
                raise RuntimeError("Demo archive did not pass CRC verification.")
        with archive.open("rb") as source, output.open("xb") as target:
            shutil.copyfileobj(source, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Path to a new ZIP file")
    args = parser.parse_args()
    try:
        build(args.output)
    except FileExistsError:
        parser.exit(2, "Choose an output path that does not already exist.\n")
    print(f"Demo ZIP written to {args.output}")

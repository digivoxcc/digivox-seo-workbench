"""Audit the release manifest and optionally build a reproducible source ZIP."""

import argparse
import ast
import re
import subprocess
import sys
import zipfile
from hashlib import sha256
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
LIST = "scripts/release_files.txt"
DOC_HOSTS = {
    "127.0.0.1",
    "localhost",
    "example.org",
    "example.com",
    "example.net",
    "example.invalid",
    "www.php.net",
    "www.python.org",
    "www.apache.org",
    "opensource.org",
    "docs.github.com",
    "github.com",
}
PATTERNS = {
    "potential credential": re.compile(
        "(?:gh[pousr]_|github_pat_|AIza|xox[baprs]-|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}|"
        r"\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    ),
    "email address": re.compile(r"[\w.+%\-]+@[\w.\-]+\.[A-Za-z]{2,}\b"),
    "absolute Windows user path": re.compile(
        r"(?:[A-Za-z]:[\\/])(?:Users|Documents and Settings)[\\/]", re.I
    ),
    "private database or state file": re.compile(
        r"\b(?:credentials|token|private_key)\.json\b|\.sqlite\b", re.I
    ),
}
URL = re.compile(r'https?://[^\s<>"\x27)\x60]+', re.I)


def release_files():
    names = (ROOT / LIST).read_text(encoding="utf-8-sig").split()
    if not names or len(set(names)) != len(names) or LIST not in names:
        raise ValueError("Invalid or incomplete release manifest.")
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name:
            raise ValueError(f"Invalid release path: {name}")
        current = ROOT
        for part in path.parts:
            current /= part
            if current.is_symlink() or current.is_junction():
                raise ValueError(f"Symbolic link or junction in release path: {name}")
        if not current.is_file() or current.stat().st_size > 1024**2:
            raise ValueError(f"Invalid release member: {name}")
    return sorted(names)


def public_audit(names):
    local_modules = {
        Path(name).stem
        for name in names
        if name.startswith("engine/") and name.endswith(".py")
    }
    findings = []
    for name in names:
        body = (ROOT / name).read_text(encoding="utf-8-sig")
        if name != "scripts/release.py":
            for line_number, line in enumerate(body.splitlines(), 1):
                for label, pattern in PATTERNS.items():
                    if pattern.search(line):
                        findings.append(f"{name}:{line_number}: {label}")
                for url in URL.findall(line):
                    host = urlsplit(url).hostname
                    if host not in DOC_HOSTS:
                        findings.append(f"{name}:{line_number}: unreviewed host")
                    elif host == "github.com" and not url.startswith(
                        "https://github.com/actions/"
                    ):
                        findings.append(
                            f"{name}:{line_number}: unreviewed GitHub reference"
                        )
        if name.startswith("engine/") and name.endswith(".py"):
            for node in ast.walk(ast.parse(body, filename=name)):
                if isinstance(node, ast.Import):
                    imports = [alias.name.split(".")[0] for alias in node.names]
                elif (
                    isinstance(node, ast.ImportFrom) and node.module and node.level == 0
                ):
                    imports = [node.module.split(".")[0]]
                else:
                    continue
                for module in imports:
                    if module not in sys.stdlib_module_names | local_modules:
                        findings.append(
                            f"{name}:{node.lineno}: non-standard runtime dependency"
                        )
    if findings:
        raise ValueError("\n".join(sorted(set(findings))))
    print(f"Reviewed {len(names)} textual release files and runtime imports.")


def git_audit(names):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE)

    staged = set(git("ls-files", "-z").decode("utf-8").rstrip("\x00").split("\x00"))
    if staged.symmetric_difference(names):
        raise ValueError(
            "The Git path list does not match the reviewed release manifest."
        )
    if subprocess.run(["git", "diff", "--quiet", "--", *names], cwd=ROOT).returncode:
        raise ValueError(
            "Stage reviewed changes before comparing the Git index to the release files."
        )
    count = len(git("rev-list", "--all").splitlines())
    print(f"Git index matches release manifest. Reachable commits: {count}.")


def build(names, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    prefix = (
        "digivox-seo-workbench-"
        + (ROOT / "VERSION").read_text(encoding="utf-8-sig").strip()
    )
    if not re.fullmatch(
        r"digivox-seo-workbench-\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?", prefix
    ):
        raise ValueError("Invalid version string.")
    with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            meta = zipfile.ZipInfo(f"{prefix}/{name}", date_time=(2020, 1, 1, 0, 0, 0))
            archive.writestr(
                meta, (ROOT / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    with zipfile.ZipFile(output) as archive:
        expected = [f"{prefix}/{name}" for name in names]
        if archive.namelist() != expected or archive.testzip() is not None:
            raise ValueError("Release ZIP verification failed.")
    digest = sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".sha256").write_text(
        f"{digest}  {output.name}\n", encoding="ascii"
    )
    print(f"Verified {output.name} and SHA-256 sidecar.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--git", action="store_true", help="Compare the reviewed list to the Git index"
    )
    parser.add_argument("--build", type=Path, help="Build and verify a new source ZIP")
    args = parser.parse_args()
    try:
        names = release_files()
        public_audit(names)
        if args.git:
            git_audit(names)
        if args.build:
            build(names, args.build)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Release check failed: {exc}\n")


if __name__ == "__main__":
    main()

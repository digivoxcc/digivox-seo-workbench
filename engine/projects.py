"""Independent, file-driven projects and editorial exports."""

import csv
import hashlib
import re
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

import project_sources as sources
import prompts

IDENT = re.compile(r"[0-9a-f]{32}\Z")
MAX_PAGES = 4000
MAX_ROWS = 100000
PACKAGE_SIZE = 20
GENERIC = {
    "blog",
    "articles",
    "статьи",
    "stati",
    "news",
    "новости",
    "index",
    "html",
    "page",
    "about",
    "www",
    "что",
    "это",
    "как",
    "для",
    "когда",
    "можно",
    "сайт",
}


def project_root(w, pid):
    if not IDENT.fullmatch(pid or ""):
        raise ValueError("Invalid project ID.")
    root = w.W / "projects" / pid
    if not root.joinpath("project.json").is_file():
        raise ValueError("Project not found.")
    return root


def domain(value):
    value = value.strip()
    try:
        u = urlsplit(value if "://" in value else "https://" + value)
        host = (u.hostname or "").rstrip(".").encode("idna").decode("ascii").lower()
        if (
            u.scheme not in ("http", "https")
            or u.username
            or u.password
            or u.port
            or u.path not in ("", "/")
            or u.query
            or u.fragment
            or len(host) > 253
            or not re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+",
                host,
            )
        ):
            raise ValueError()
    except (ValueError, UnicodeError):
        raise ValueError("Enter a domain or a site root URL without a path.") from None
    return host


def rows(path):
    if not path.is_file() or path.stat().st_size > 20 * 1024**2:
        raise ValueError("Provide a CSV file up to 20 MiB.")
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            first = stream.readline()
            if not first.strip():
                raise ValueError("The CSV file is empty.")
            delimiter = max((",", ";", "\t"), key=first.count)
            stream.seek(0)
            reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
            keys = [key.strip().casefold() for key in reader.fieldnames or []]
            if not keys or len(set(keys)) != len(keys):
                raise ValueError("CSV header names must be unique.")
            for number, row in enumerate(reader, 2):
                if number > MAX_ROWS + 1 or None in row or None in row.values():
                    raise ValueError(
                        f"CSV row {number} is invalid or the row limit was exceeded."
                    )
                yield (
                    number,
                    {
                        key.strip().casefold(): value.strip()
                        for key, value in row.items()
                    },
                )
    except (UnicodeError, csv.Error):
        raise ValueError("Use a valid UTF-8 CSV file.") from None


def number(value, line):
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,14}", value):
        raise ValueError(f"Row {line}: metrics must be non-negative integers.")
    return int(value)


def site_url(value, host, line):
    try:
        u = urlsplit(value)
        if (
            not value
            or len(value) > 4000
            or re.search(r"[\s\\\x00-\x1f]", value)
            or u.scheme not in ("http", "https")
            or u.username
            or u.password
            or u.port
            or u.fragment
            or (u.hostname or "").encode("idna").decode("ascii").lower() != host
        ):
            raise ValueError()
        return u._replace(netloc=host, path=u.path or "/").geturl()
    except (ValueError, UnicodeError):
        raise ValueError(
            f"Row {line}: the URL does not belong to the project host."
        ) from None


def load_pages(path, host):
    pages, seen = {}, set()
    for line, row in rows(path):
        url = site_url(
            row.get("url") or row.get("page") or row.get("страница") or "", host, line
        )
        phrase = row.get("query") or row.get("запрос") or ""
        if len(phrase) > 400:
            raise ValueError(f"Row {line}: query is too long.")
        identity = (url, phrase)
        if identity in seen:
            raise ValueError(
                f"Row {line}: repeated URL and query. Use one aggregated row per period."
            )
        seen.add(identity)
        page = pages.setdefault(
            url, dict(url=url, title="", text="", topic="", queries=[])
        )
        if len(pages) > MAX_PAGES:
            raise ValueError("Import at most 4,000 pages at a time.")
        for field, cap in (("title", 500), ("text", 50000), ("topic", 160)):
            value = row.get(field, "")
            if len(value) > cap:
                raise ValueError(f"Row {line}: {field} exceeds {cap} characters.")
            if value and page[field] and page[field] != value:
                raise ValueError(
                    f"Row {line}: conflicting values for {field} on a single URL."
                )
            if value:
                page[field] = value
        if phrase:
            page["queries"].append(
                dict(
                    query=phrase,
                    clicks=number(row.get("clicks", row.get("клики", "")), line),
                    impressions=number(
                        row.get("impressions", row.get("показы", "")), line
                    ),
                )
            )
    if not pages:
        raise ValueError("The CSV file contains no pages.")
    return pages


def tokens(value):
    return {
        t
        for t in re.findall(r"[^\W_]+", unquote(value).casefold().replace("ё", "е"))
        if len(t) >= 3 and not t.isdigit() and t not in GENERIC
    }


def ranked(queries):
    return sorted(
        queries,
        key=lambda x: (-(x["impressions"] or 0), -(x["clicks"] or 0), x["query"]),
    )


def package_pages(pages):
    inverted = defaultdict(list)
    signals = defaultdict(dict)
    for url, page in pages.items():
        path = [s for s in urlsplit(url).path.split("/") if s]
        for word in tokens(page["title"] + " " + (path[-1] if path else "")):
            signals[url]["word:" + word] = 1
        if len(path) > 1 and path[0].casefold() not in GENERIC:
            signals[url]["section:" + path[0].casefold()] = 3
        for item in ranked(page["queries"])[:10]:
            query = " ".join(re.findall(r"[^\W_]+", item["query"].casefold()))
            if len(tokens(query)) >= 2:
                signals[url]["query:" + query] = 6
        if page["topic"]:
            signals[url] = {"topic:" + page["topic"].casefold(): 20}
        for key in signals[url]:
            inverted[key].append(url)
    available = set(pages)
    packages = []
    for seed in sorted(pages):
        if seed not in available:
            continue
        peers = Counter()
        for key, weight in signals[seed].items():
            matches = inverted[key]
            if key.startswith(("word:", "query:")) and len(matches) > max(
                3, min(30, len(pages) // 4)
            ):
                continue
            for other in matches:
                if other != seed and other in available:
                    peers[other] += weight
        members = [seed] + [
            url
            for url, score in sorted(peers.items(), key=lambda x: (-x[1], x[0]))
            if score >= 2
        ][: PACKAGE_SIZE - 1]
        available.difference_update(members)
        common = set(signals[seed])
        for url in members[1:]:
            common.intersection_update(signals[url])
        shared = max(common, key=lambda key: (signals[seed][key], key), default="")
        if len(members) == 1 and not pages[seed]["topic"]:
            shared = ""
        label = (
            pages[seed]["topic"]
            or (shared.partition(":")[2] if shared else "")
            or pages[seed]["title"]
            or urlsplit(seed).path
        )
        packages.append(
            dict(
                id=f"P{len(packages) + 1:04d}",
                title=label,
                urls=members,
                basis=shared.partition(":")[0] if shared else "review",
            )
        )
    return packages


def csv_file(path, fields, records):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, delimiter=";", extrasaction="ignore"
        )
        writer.writeheader()
        for record in records:
            writer.writerow({field: csv_cell(record.get(field)) for field in fields})


def csv_cell(value):
    """Keep potentially active spreadsheet cells as text."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def enrich(path, allowed):
    result = []
    for line, row in rows(path):
        if not {"seed", "phrase", "count"} <= row.keys():
            raise ValueError("Wordstat CSV requires seed, phrase and count.")
        if row["seed"] in allowed and row["phrase"]:
            if len(row["phrase"]) > 400:
                raise ValueError(f"Row {line}: Wordstat phrase is too long.")
            result.append(
                dict(
                    seed=row["seed"],
                    phrase=row["phrase"],
                    count=number(row["count"], line),
                    kind=row.get("kind", ""),
                    region=row.get("region", ""),
                    retrieved_at=row.get("retrieved_at", ""),
                )
            )
    if not result:
        raise ValueError("The Wordstat file does not match any current seed phrases.")
    return result


def seed_rows(pages):
    return [
        dict(
            url=page["url"],
            seed=q["query"],
            impressions=q["impressions"],
            clicks=q["clicks"],
        )
        for page in pages
        for q in ranked(page["queries"])[:10]
    ]


def create(w, job):
    host = domain(job["host"])
    title = job.get("title", "").strip() or host
    if len(title) > 100 or re.search(r"[\x00-\x1f]", title):
        raise ValueError("Use at most 100 characters for the project name.")
    base = w.W / "projects"
    for path in base.glob("*/project.json"):
        if (w.readj(path) or {}).get("host") == host:
            raise ValueError("A project for this domain already exists.")
    pid = job["project"]
    if pid != job["id"] or not IDENT.fullmatch(pid):
        raise ValueError("Invalid project ID.")
    w.putj(base / pid / "project.json", dict(id=pid, host=host, title=title))
    print("Created project:", host)


def run(w, job):
    pid, jid = job["project"], job["id"]
    root = project_root(w, pid)
    config = w.readj(root / "project.json")
    action = job["action"]
    current_path = root / "current.json"
    if action == "project_import":
        period = job.get("period", "")
        if len(period) > 80:
            raise ValueError("Use at most 80 characters for the observation period.")
        upload = w.W / "uploads" / (jid + ".csv")
        pages = load_pages(upload, config["host"])
        packages = package_pages(pages)
        revision = root / "revisions" / jid
        revision.mkdir(parents=True)
        w.putj(revision / "pages.json", pages)
        upload.replace(revision / "source.csv")
        snapshot = dict(
            revision=jid,
            packages=packages,
            pages=len(pages),
            queries=sum(len(p["queries"]) for p in pages.values()),
            period=period,
            source_sha256=hashlib.sha256(
                (revision / "source.csv").read_bytes()
            ).hexdigest(),
        )
        w.putj(current_path, snapshot)
        print(f"Imported {len(pages)} pages into {len(packages)} packages.")
        return
    current = w.readj(current_path)
    if not current or current["revision"] != job.get("revision"):
        raise ValueError(
            "Reload the project and resubmit against its current page revision."
        )
    revision = root / "revisions" / current["revision"]
    pages = w.readj(revision / "pages.json")
    gsc = current.get("gsc")
    gsc_revision = gsc["revision"] if gsc else ""
    if gsc:
        observations = sources.read(w, revision, "gsc", gsc)
        for url, page in pages.items():
            page["queries"] = observations[url]
    if action == "project_source":
        source = job.get("source")
        period = job.get("period", "")
        if source not in ("gsc", *sources.TRAFFIC) or len(period) > 80:
            raise ValueError("Invalid source or observation period.")
        upload = w.W / "uploads" / (jid + ".csv")

        def normalize_url(value, line):
            return site_url(value, config["host"], line)

        if source == "gsc":
            records, count = sources.gsc(rows(upload), pages, normalize_url, number)
            for url, page in pages.items():
                page["queries"] = records[url]
            marker = sources.save(
                w, revision, jid, source, upload, records, count, period
            )
            w.putj(
                current_path,
                dict(
                    current,
                    gsc=marker,
                    packages=package_pages(pages),
                    queries=count,
                    period=period,
                ),
            )
        else:
            records, count = sources.traffic(
                rows(upload), source, pages, normalize_url, number
            )
            marker = sources.save(
                w, revision, jid, source, upload, records, count, period
            )
            w.putj(revision / (source + ".json"), marker)
        print(f"Imported {source}: {count} rows")
        return
    if job.get("gsc_revision", "") != gsc_revision:
        raise ValueError(
            "The GSC snapshot changed. Reload the project and submit again."
        )
    if action == "project_enrich":
        upload = w.W / "uploads" / (jid + ".csv")
        records = enrich(upload, {x["seed"] for x in seed_rows(pages.values())})
        w.putj(revision / "enrichment" / (jid + ".json"), records)
        upload.replace(revision / "enrichment" / (jid + ".csv"))
        w.putj(
            revision / "wordstat.json",
            dict(revision=jid, rows=len(records), gsc_revision=gsc_revision),
        )
        print(f"Imported {len(records)} Wordstat observations.")
        return
    if action != "project_build":
        raise ValueError("Unknown project operation.")
    selected = next(
        (x for x in current["packages"] if x["id"] == job.get("bundle")), None
    )
    if not selected:
        raise ValueError("Project package not found.")
    chosen = [pages[u] for u in selected["urls"]]
    seeds = seed_rows(chosen)
    allowed = {x["seed"] for x in seeds}
    marker = w.readj(revision / "wordstat.json", {})
    if marker.get("gsc_revision", "") != gsc_revision:
        marker = {}
    wordstat = [
        r
        for r in w.readj(
            revision / "enrichment" / (marker.get("revision", "") + ".json"), []
        )
        if r["seed"] in allowed
    ]
    exports = root / "exports"
    exports.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        dest = Path(temp)
        w.putj(dest / "pages.json", chosen)
        reports = {}
        for source, metric in sources.TRAFFIC.items():
            metadata = w.readj(revision / (source + ".json"))
            if not metadata:
                continue
            data = sources.read(w, revision, source, metadata)
            matching = [
                dict(url=url, **{metric: data[url]})
                for url in selected["urls"]
                if url in data
            ]
            reports[source] = dict(metadata, package_rows=len(matching))
            if matching:
                csv_file(dest / (source + ".csv"), ["url", metric], matching)
        w.putj(
            dest / "manifest.json",
            dict(
                project=pid,
                host=config["host"],
                site_revision=current["revision"],
                source_sha256=current["source_sha256"],
                package=selected,
                gsc_period=current["period"] or None,
                gsc_source=gsc,
                traffic_sources=reports,
                wordstat_rows=len(wordstat),
                association_status="editor_review_required",
                note="Query rows can omit anonymized data; impressions are not Wordstat frequency.",
            ),
        )
        csv_file(
            dest / "wordstat_seeds.csv", ["url", "seed", "impressions", "clicks"], seeds
        )
        if wordstat:
            w.putj(dest / "wordstat_semantics.json", wordstat)
            csv_file(
                dest / "wordstat_semantics.csv",
                ["seed", "phrase", "count", "kind", "region", "retrieved_at"],
                wordstat,
            )
        prompts.write(dest, job.get("brief", ""), language=job.get("language", "en"))
        tmp = exports / (jid + ".tmp")
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                for file in sorted(dest.iterdir()):
                    z.write(file, file.name)
            tmp.replace(exports / (jid + ".zip"))
        finally:
            tmp.unlink(missing_ok=True)
    print(f"Built {selected['id']} with {len(chosen)} pages.")

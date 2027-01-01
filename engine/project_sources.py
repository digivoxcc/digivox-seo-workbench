"""Normalized, local analytics attachments for project packages."""

from datetime import datetime, timezone
import hashlib


TRAFFIC = {"ga4": "sessions", "metrika": "visits"}


def gsc(rows, pages, normalize_url, number):
    seen = set()
    result = {url: [] for url in pages}
    for line, row in rows:
        if not {"url", "query", "impressions", "clicks"} <= row.keys():
            raise ValueError("GSC CSV requires url, query, impressions, clicks.")
        url = normalize_url(row["url"], line)
        query = row["query"]
        if url not in pages or not query or len(query) > 400 or (url, query) in seen:
            raise ValueError(
                f"GSC row {line}: unknown URL, invalid query or duplicate URL/query."
            )
        seen.add((url, query))
        clicks = number(row["clicks"], line)
        impressions = number(row["impressions"], line)
        if clicks is None and impressions is None:
            raise ValueError(f"GSC row {line}: provide clicks or impressions.")
        result[url].append(dict(query=query, clicks=clicks, impressions=impressions))
    if not seen:
        raise ValueError("GSC CSV contains no observations.")
    return result, len(seen)


def traffic(rows, source, pages, normalize_url, number):
    metric = TRAFFIC[source]
    result = {}
    for line, row in rows:
        if not {"url", metric} <= row.keys():
            raise ValueError(f"{source} CSV requires url and {metric}.")
        url = normalize_url(row["url"], line)
        value = number(row[metric], line)
        if url not in pages or url in result or value is None:
            raise ValueError(
                f"{source} row {line}: unknown or duplicate URL, or missing {metric}."
            )
        result[url] = value
    if not result:
        raise ValueError(f"{source} CSV contains no observations.")
    return result, len(result)


def save(w, revision, jid, source, upload, records, count, period):
    folder = revision / "analytics" / source
    digest = hashlib.sha256(upload.read_bytes()).hexdigest()
    w.putj(folder / (jid + ".json"), records)
    upload.replace(folder / (jid + ".csv"))
    return dict(
        revision=jid,
        rows=count,
        period=period or None,
        imported_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        sha256=digest,
        transport="normalized_csv",
        coverage="unknown",
    )


def read(w, revision, source, marker):
    return w.readj(revision / "analytics" / source / (marker["revision"] + ".json"))

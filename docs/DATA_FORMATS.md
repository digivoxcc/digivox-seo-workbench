# Data formats and integrations

Use UTF-8 CSV with a header. Commas, semicolons and tabs are accepted. Each file may contain up to 100,000 rows and occupy up to 20 MiB. A project inventory supports up to 4,000 pages. An editorial package contains at most 20 URLs. Import an already aggregated report for one observation period at a time.

| Input | Columns | Behavior |
|---|---|---|
| Page inventory | url, plus optional title, text, topic, query, clicks, impressions | Enter an absolute URL on the project host. Keep title, text and topic consistent across repeated URLs. Use one row per URL and query. |
| Google Search Console | url, query, clicks, impressions | Use one row per page and query. Provide at least one of the two metrics. The latest separate GSC report becomes the active set. |
| Google Analytics 4 | url, sessions | Use one row per landing page. Provide a count, including zero when observed. |
| Yandex Metrica | url, visits | Use one row per landing page. Provide a count, including zero when observed. |
| Yandex Wordstat | seed, phrase, count, plus optional kind, region, retrieved_at | Use the exact seed as it occurs in the source query. Keep related phrases distinct from direct expansions using kind. |

URLs are compared within the exact project host. Path, scheme and query-string differences can prevent a match. Coverage is limited to the data supplied. Include the period when you import a report. Wordstat receives up to ten candidate seeds per URL, ranked by impressions and then clicks. An active GSC update requires reattaching Wordstat observations.

## ZIP structure

- manifest.json records the project revision, package membership, imported source metadata and coverage where available.
- pages.json contains package URLs, page text and original source queries.
- wordstat_seeds.csv is a convenience view. Wordstat observations are available as wordstat_semantics.json and wordstat_semantics.csv when present.
- ga4.csv and metrika.csv are produced when a package contains matching landing pages.
- RUN_CHATGPT.md, README_PACKAGE.md and USER_BRIEF.md describe the manual handoff and review output.

The XLS-compatible CSV conveniences prefix spreadsheet formula-like text with an apostrophe. Use pages.json for exact seed queries and wordstat_semantics.json for original phrase values when integrating another tool. Inspect source data and exports before sharing them with an external service. The workbench does not anonymize the contents of imported pages or reports.

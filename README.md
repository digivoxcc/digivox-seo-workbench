# Digivox SEO Workbench

A local workspace for technical SEO reviews and editorial planning. Import a page inventory, group related URLs, attach search and traffic observations, and export a review package for an editor or an AI tool of your choice.

The workflow is designed for technical SEO specialists, small editorial teams, agencies, and developers building reporting adapters. It is useful for reviewing overlapping content, preparing updates by topic, and handing off evidence without granting access to analytics accounts or a CMS.

## Quick start

Use Python 3.12+ and PHP CLI 8.3+ with sessions. On Windows, run INSTALL.bat and START.bat. On Linux or macOS, run the launcher from the repository root.

~~~sh
python3 engine/serve.py --no-browser
~~~

Open [the local workspace](http://127.0.0.1:8765/). The interface starts in English. Use **RU** for Russian. Run python3 engine/serve.py --help for available options. For example, --port 8766 lets a separate copy use a different local port.

## Try it with sample data

1. Create a project for example.org.
2. Upload [the sample page inventory](examples/pages.csv). Refresh after the job finishes.
3. Import the sample GSC, GA4 and Metrica reports under **Analytics sources**. The sample observation period is October 2026.
4. Import examples/wordstat.csv under **Yandex Wordstat**.
5. Under **Editorial packages**, build the package with two coffee-brewing pages. Download its ZIP from **Project jobs**.

A page inventory is enough to build a package. The other files add optional evidence. For a terminal-only demo, run python3 engine/demo.py example-review.zip. This command uses temporary storage and does not change your active workspace.

See the [demo walkthrough](docs/DEMO.md) for the expected output and [installation](docs/INSTALLATION.md) for runtime and storage details.

## What the Workbench does

- Groups pages using explicit topics, shared search queries, site sections and title or slug terms. Review the suggested groups before using them.
- Keeps Search Console clicks and impressions, GA4 sessions, Metrica visits, and Wordstat observations separate. A missing measurement stays missing and an observed zero stays zero.
- Produces a ZIP with normalized data, a source manifest, a file guide, a reusable editorial prompt, and an optional audience and style brief.
- Runs on the local computer with no account, provider key, external package installation, or telemetry. The operator decides what to share.

The release candidate uses CSV inputs. Web crawling, live provider synchronization, automated publication, and AI model calls are outside the current public workflow. See [CSV and export contracts](docs/DATA_FORMATS.md) for adapter integration.

## Development

Run python -m unittest discover -s tests -v for the offline tests and python scripts/smoke.py for the end-to-end loopback test. See [architecture](docs/ARCHITECTURE.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md), and the [roadmap](ROADMAP.md).

## License

Digivox SEO Workbench is distributed under the [Apache License 2.0](LICENSE).

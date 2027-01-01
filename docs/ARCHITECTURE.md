# Architecture

PHP serves the UI and queues a validated request as JSON. Python processes jobs in a single worker. The launcher supervises both children, binds PHP to loopback, uses a heartbeat to verify readiness, and stops the server before signaling the worker to finish its current job. A filesystem lock serializes changes within an installation.

~~~mermaid
flowchart LR
  Browser -->|Local form| PHP
  PHP -->|JSON job and staged CSV| Queue
  Queue --> Worker
  Worker -->|Validated import| Revision
  Revision -->|Selected group| ZIP
  ZIP -->|Operator-controlled handoff| Reviewer
~~~

Every project has its own directory. Page inventories establish revisions. A new GSC report may change the package plan and seed phrases. Its snapshot reference and plan take effect through one atomic state update. Wordstat enrichment is bound to the current GSC snapshot. Stale build or enrichment jobs ask the operator to refresh before resubmitting. GA4 and Metrica reports stay independent and are filtered by package URLs at export time.

## Extension points

Write a provider adapter as a separate script that emits one of the normalized schemas in [Data formats](DATA_FORMATS.md). Keep provider authorization and API credentials in the adapter's own environment. The Workbench imports its output as a named source. Update engine/project_sources.py, the project queue handler and UI source list when adding a new metric family directly. Cover zeros, omitted fields, duplicate URLs and source date ranges with synthetic fixtures.

Package construction lives in engine/projects.py and conversational instructions in engine/prompts.py. ZIP members form the handoff contract. Add optional members compatibly or describe breaking changes in the changelog. Do not have an adapter or model publish content as a side effect of building a package.

## Boundaries

The app is intended for one trusted local OS account. A local process with read/write access to the workspace can inspect or replace its files. The app does not fetch imported URLs or execute spreadsheet formulas or instructions from a source report. The recipient of an export may process its contents independently.

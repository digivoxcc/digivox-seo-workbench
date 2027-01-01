# Contributing

Start with the included coffee-site data. Read the [CSV contract](docs/DATA_FORMATS.md) before changing an import or export. Use synthetic URLs and content in all public fixtures.

1. Report the concrete use case or defect and the steps that reproduce it.
2. Keep changes small and cover the behavior with a regression test when appropriate.
3. Run python -m unittest discover -s tests -v, python scripts/smoke.py and PHP syntax checks before review.
4. For a new source adapter, document where its source fields, date ranges and metrics map. Never put API keys, client material or credentials in a patch.

Review feedback should focus on a concrete behavior, design constraint, or maintenance cost. Maintainers are responsible for accepting changes and documenting changes to interchange formats. By submitting a contribution, you agree to license it under the [project license](LICENSE).

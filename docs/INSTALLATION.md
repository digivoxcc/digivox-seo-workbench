# Installation and configuration

## Requirements

Use a maintained patch release of [CPython](https://www.python.org/downloads/) 3.12 or later and [PHP CLI](https://www.php.net/supported-versions.php) 8.3 or later with sessions enabled. The application uses the Python standard library and built-in PHP facilities. There is no dependency installation step for the runtime.

On Windows, extract the archive to a writable folder and run INSTALL.bat followed by START.bat. The installation script creates an isolated Python environment without pip. TEST.bat runs the offline tests.

On Linux or macOS, put python3 and php on PATH and run python3 engine/serve.py from the repository root. Add --no-browser to skip opening a browser, or --port 8766 to change the loopback port. Run the server as your regular user and stop it with Ctrl+C. Finish outstanding jobs before backing up the workspace.

## Workspace

The launch location owns a workspace directory containing projects, upload staging, queued jobs, sessions, and archives. Keep this directory private. The public directory is the HTTP document root. Unsuccessful imports may leave their upload in workspace/uploads for troubleshooting. Back up or clean up that directory with the app stopped. Preserve the full workspace to keep project revisions and their source reports together.

Provider settings and secrets are unnecessary. Most configuration is supplied per project through the UI and per analytics report through the import form. No .env file is used.

For upgrade testing, extract the new build into a separate directory and use a copy of a compatible workspace. This edition provides no migration for an installation that uses a bespoke editorial catalog or reverse-archive workflow.

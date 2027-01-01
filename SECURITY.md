# Security policy

This project is distributed as a release candidate. Keep the application bound to loopback and use supported PHP and Python patch releases. Treat the workspace and every export as potentially confidential.

For a suspected vulnerability, use **Security → Report a vulnerability** in the published repository when private reporting is enabled. Otherwise use the maintainer's published private contact. Include the version and minimal steps using synthetic data, with secrets removed. Please keep investigation details private until the maintainer can coordinate disclosure.

Security fixes should include a defensive regression test when practical. If a secret ever enters public history, revoke and rotate it first. Coordinate the extent of exposure, history cleanup, mirrors and release artifacts with the repository owners. Git history rewriting requires explicit maintainer approval. See [GitHub's sensitive-data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

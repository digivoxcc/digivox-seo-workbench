# Publication checklist

- [ ] Obtain the rights holder's approval for the license, source provenance and brand assets. Add LICENSE and record any required notices.
- [ ] Confirm the repository owner, name, public identity and private security-reporting contact.
- [ ] Initialize from the local candidate's reviewed stage. Keep the working installation and private development files outside this repository.
- [ ] Review the complete staged diff. Build and verify the source archive with python scripts/release.py --git --build dist/digivox-seo-workbench-0.7.0-rc.1.zip. Inspect the archive and check ignored runtime files before staging new material.
- [ ] Run PHP lint, offline tests and the local HTTP smoke check from a freshly unpacked artifact.
- [ ] After publication is authorized, push to GitHub. Verify CI, enable private vulnerability reporting, and protect the main branch.
- [ ] Tag v0.7.0-rc.1 and attach the reviewed ZIP and SHA-256 file as a prerelease. Verify the downloads and published metadata using a clean browser session.
- [ ] Invite opt-in pilot use and record independent results. Submit program applications only after a separate approval and an eligibility recheck.

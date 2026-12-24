# Safar security checks (S10–S12, S19)

Run the backend from `backend/` with Python 3.12. In a fresh environment,
install one lock, then run `python -m pip check`.

| Environment | Command |
| --- | --- |
| Runtime and S18 image | `python -m pip install --require-hashes --only-binary=:all: -r requirements.lock` |
| Development and CI | `python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock` |

The dev lock includes runtime dependencies. Run `python -m pytest` from
`backend/`. No editable install is needed. The optional speech extra is outside
these two environments. Both Flutter pubspec locks remain tracked.

## Updating dependencies

1. Review changes to `pyproject.toml` with the module owner. From `backend/`,
   run the following with uv 0.11.14. The second resolution uses the first as
   constraints so CI tests the runtime versions.

   ```sh
   uv pip compile pyproject.toml --python-version 3.12 --universal --generate-hashes --no-header --no-emit-index-url -o requirements.lock
   uv pip compile pyproject.toml --extra dev -c requirements.lock --python-version 3.12 --universal --generate-hashes --no-header --no-emit-index-url -o requirements-dev.lock
   ```

2. Existing pins are preferred. To refresh a specific dependency add
   `--upgrade-package NAME` to the applicable command and regenerate the dev
   lock after any runtime change. Review version, marker and hash changes.
   Dependabot proposals for Python manifests still require lock regeneration.
3. Repeat each install in two new environments. Compare sorted
   `python -m pip freeze` output for each pair on the same platform. Run
   migrations, tests and both audits. Include the manifest and both affected
   locks in the PR. Keep S18's Docker build context at `backend/`.
4. Review action updates against their upstream release commits before
   replacing full SHAs. Check upstream SHA-256 digests when changing Gitleaks
   or Trivy archives. Review pip-audit and Bandit version pins separately.

## Review checks

Both workflows run on pull requests with read-only contents access. The
security workflow also supports manual runs and a weekly schedule. Scheduled
runs and Dependabot configuration require the files on GitHub's default branch.
Dependabot targets the team integration branch for weekly version proposals.

| Proposed required check | Failure policy | Follow-up |
| --- | --- | --- |
| Audit Python locks | Install, hash, dependency or known advisory failure | Dependency owner updates pins and tests both locks |
| Gitleaks | Any detected secret in PR commits | Author removes exposure, credential owner revokes and rotates any real secret |
| Bandit | Medium or high severity | Backend owner reviews the indicated file and rule |
| Backend image (Trivy) | Build error or high/critical vulnerability once S18 exists | Image owner rebuilds and verifies the corrected image |

Require the existing backend, Flutter and contract checks alongside these
checks after release-lead review. No branch protection changes are made here.
Record any approved exception with finding, scope, reason, owner and expiry
in the review. No exceptions are configured. Keep credentials, source snippets,
child data and signed URLs out of reports.

The first Bandit scan found four low B101 assertions in admin, auth, tutor
and Week 1 code and one low B105 development sentinel in auth/tokens.py.
The backend owner should verify that assertions never enforce access and
that startup continues to reject the sentinel outside development.

## Verification

Use a temporary directory outside Git. For each negative check require both a
nonzero exit and the expected finding. A scanner startup error fails the test.

- Audit a file pinning requests 2.19.0 with `pip-audit --no-deps --disable-pip -r FILE`.
  Do not install this fixture.
- Run `bandit -ll FILE` against a disposable Python example using MD5 for a
  security purpose and expect B324.
- Run `gitleaks dir --redact=100 DIRECTORY` against a randomly generated
  token-shaped placeholder and confirm no token value appears in output.
- Scan a scratch image containing only synthetic requests 2.19.0 package
  metadata. Expect a high severity finding. Remove the image after testing.

Until S18 adds `backend/Dockerfile`, check the job summary for the missing
image warning. On the combined branch require an actual successful build
and Trivy scan before release. The job never pushes an image.

To roll back, revert the workflow, lock and documentation changes together
and rerun CI. No database migration or data rollback is involved.

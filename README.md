# meridian-provider-sharadar

This repository holds the Sharadar (Nasdaq Data Link) market-data plug-in of
Meridian.

## Develop

You need Python 3.12 and Node 22 or later. To change a lock file, you also
need `uv`.

```sh
make install
make hooks
make check
```

To change a dependency, edit `requirements.txt` or `requirements-dev.txt`.
For runtime packages, follow the [Meridian version rule](AGENTS.md#money).
Then run:

```sh
make lock
make install
make check
make dependencies
```

`main` takes a change only through a pull request, with the required checks,
a linear history and no bypass. It requires 0 approvals, because this
repository has one maintainer and GitHub does not let the author of a pull
request approve it. When a second person gets write access, require 1
approval. This README does not prove the live settings.
`gh api repos/lgmr-dev/meridian-provider-sharadar/rules/branches/main` reads
them.
`gh api repos/lgmr-dev/meridian-provider-sharadar/rulesets/<ruleset_id> --jq .bypass_actors` reads
the bypass list, with the `ruleset_id` that the first command returns.
GitHub returns the list only to an account that can edit the ruleset, and `[]`
shows no bypass.

## Copied Meridian files

`contracts/` and `tests/reference/` hold byte copies of Meridian files. Each
`SOURCE.json` lists the copied files.

Copy the files from the new Meridian commit. Then update these records:

- the source commit and the file blob IDs in each affected `SOURCE.json`
- the commit constant in `tests/test_source_pins.py`
- for a new `PROVIDER_COMMIT`, the pins in `requirements.txt` and its
  `MERIDIAN_LOCKS` entry in `tests/test_source_pins.py`, from the Meridian
  `requirements.lock` of that commit. Then run `make lock`.
- each other file that names the old commit, as `git grep` for its first
  seven characters shows

For each changed source, the reviewer compares the recorded blob IDs with the
IDs from `git ls-tree`:

```sh
git -C <meridian checkout> ls-tree -r <meridian_commit>
```

## Release

1. Push a tag `v<version>` on a commit of `main`, for example `v1.0.0-rc.2`.
   The workflow does not check that the commit is on `main`.
2. Wait for the `release` workflow to create a draft release.
3. Download both archives from the draft release. Compare the SHA-256 digest
   of each archive with its digest in the draft notes. Check the `licenses/`
   folder in each archive.
4. Publish the draft:

   ```sh
   gh release edit v<version> -R lgmr-dev/meridian-provider-sharadar --draft=false
   ```

To change the CPython patch version that the archives bundle, change these pins
together:

- the Debian image digest in both workflows
- the patch check of the `linux` job
- the `uv python install` and `uv python find` lines of `release.yml`

Then add `Doc/license.rst` of that CPython tag as
`notices/cpython-<version>/license.rst`.

For a new uv Python build, get the matching
`cpython-<version>+<build>-<target>-pgo+lto-full.tar.zst` of
python-build-standalone. Copy the contents of its `python/licenses/` folder
into `notices/python-build-standalone/<build>-<target>/`.

## Install a release in Meridian

In the commands below, `<target>` is one of these:

- `aarch64-apple-darwin`: Apple silicon Mac, macOS 14 or later (a limit of
  the NumPy wheel)
- `x86_64-unknown-linux-gnu`: x86-64 Linux, glibc 2.36 or later

1. Quit Meridian.
2. Download the archive of your platform:

   ```sh
   gh release download v<version> -R lgmr-dev/meridian-provider-sharadar -p '*<target>.tar.gz'
   ```

3. Compare the SHA-256 digests of your archive from the release notes, the
   GitHub API and `shasum`. Remove the `sha256:` prefix from the API value.
   The three values must be equal.

   ```sh
   gh release view v<version> -R lgmr-dev/meridian-provider-sharadar
   gh api repos/lgmr-dev/meridian-provider-sharadar/releases/tags/v<version> \
     --jq '.assets[] | .name + " " + .uploader.login + " " + .digest'
   shasum -a 256 meridian-provider-sharadar-<version>-<target>.tar.gz
   ```

4. Check the provenance. Read the tag commit and compare it with `main`:

   ```sh
   gh api repos/lgmr-dev/meridian-provider-sharadar/commits/v<version> --jq .sha
   gh api repos/lgmr-dev/meridian-provider-sharadar/compare/main...v<version> --jq .status
   ```

   Continue only when both of these are true:

   - The uploader of each asset in step 3 is `github-actions[bot]`.
   - The compare status is `identical` or `behind`, so the tag commit is on
     `main`.

   A release from the current `release.yml` has a GitHub artifact
   attestation. Verify it with the tag commit from the first command:

   ```sh
   gh attestation verify meridian-provider-sharadar-<version>-<target>.tar.gz \
     -R lgmr-dev/meridian-provider-sharadar \
     --signer-workflow lgmr-dev/meridian-provider-sharadar/.github/workflows/release.yml \
     --source-ref refs/tags/v<version> --source-digest <tag commit> \
     --deny-self-hosted-runners
   ```

   When the command passes, the build provenance is verified. Skip the run
   and log checks below. Releases up to v1.0.0 have no attestation, so the
   command fails for them. For such a release, do the run and log checks.

   Then look for the `release` run of the tag:

   ```sh
   gh run list -R lgmr-dev/meridian-provider-sharadar --workflow release.yml \
     --branch v<version> --json databaseId,event,conclusion,headSha
   ```

   If the list is empty, the build provenance stays unverified, but you can
   continue on the uploader and compare checks. Otherwise, continue only when
   one run has the event `push`, the conclusion `success` and the tag commit
   as `headSha`. Then search the log of that run:

   ```sh
   gh run view <databaseId> -R lgmr-dev/meridian-provider-sharadar --log | grep <digest>
   ```

   If the log is available, continue only when it contains the digest of
   your archive. If GitHub deleted the log, the build provenance stays
   unverified, but you can continue on the other checks. On another error,
   stop and try again later.

   GitHub deletes workflow runs and logs after at most 90 days, and an
   administrator can delete a log earlier. A matching log entry ties the
   archive to a `release` build from `main`.

   The checks do not prove which job uploaded the asset. Another workflow
   with write permission can upload as `github-actions[bot]`, and a user with
   write access can replace an asset.

5. Install the archive with the SHA-256 digest that you verified in step 3.
   On macOS:

   ```sh
   /Applications/Meridian.app/Contents/MacOS/meridian-backend plugin install meridian-provider-sharadar-<version>-<target>.tar.gz --sha256 <digest>
   ```

   From a Meridian checkout:

   ```sh
   python -m server.plugins install <archive> --sha256 <digest>
   ```

6. Start Meridian.

## License

Copyright (c) Luis Ribeiro.

This plug-in is under the GNU Affero General Public License, version 3 only
(`LICENSE`). The files in `contracts/` are copies of the Meridian plug-in
contracts, under the Apache License, version 2.0 (`contracts/LICENSE`).

The Linux archive holds the NumPy copies of OpenBLAS, `libgfortran` and
`libquadmath`, unchanged and as separate files. `libquadmath` is under
LGPL-2.1-or-later. The NumPy notice in `licenses/numpy/` gives the license and
source location of each library, and `licenses/LGPL-2.1.txt` holds the LGPL
text.

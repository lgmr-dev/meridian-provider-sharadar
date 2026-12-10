# meridian-provider-sharadar

## Commands

```sh
make install
make hooks
make check
.venv/bin/python -m pytest tests/test_parity.py::test_sf1_zero_rows_give_a_zero_row_table
VERSION=0.0.0-dev make archive
```

Run `make hooks` once in each clone, before the first commit.

## Public repository

- Use only synthetic data in tests and in each file, commit, branch name, PR,
  issue, comment, CI log, artifact and release.
- Never open the Meridian data directory or copy an owner value.
- Commit no statement, screenshot, cloud path or local config.
- Write no home folder path, machine name or private Meridian text.
- Do not use `git commit --no-verify` or `git push --no-verify`. GitHub makes
  a pushed commit public at once, so the `pre-push` hook is the last check.
- In `.github/workflows/release.yml`, keep the uv Python outside the home
  folder, and keep user names out of its path. The archive stores that path.

## Money

- Missing financial input is unavailable. Do not replace it with zero, a
  default or an estimate. A value that is not finite fails closed.
- Each financial value must equal the value of the Meridian in-tree provider
  in `tests/reference/`, to each decimal. A change to a financial value needs
  owner approval.
- Do not edit `contracts/` or `tests/reference/`. To update a copy, follow
  [Copied Meridian files](README.md#copied-meridian-files).
- `requirements.txt` pins each runtime package to its version in the Meridian
  `requirements.lock`, so that the numbers stay equal. Use the lock at the
  commit that `tests/reference/SOURCE.json` lists for
  `server/sharadar_provider.py`.

## API key

- The key comes only from the stdin handshake. Add no code that reads
  `.secrets.json` or an environment variable for it.
- `SharadarProvider` reads `SHARADAR_API_KEY` when it gets no key. Never
  construct one without a key.
- Never put a key or a candidate key in a log, file, URL, response or error.

## Code

- Give each new function full type hints.
- Tickers become file names. Validate them with
  `meridian_provider_sharadar/identity.py`.
- Do not send provider exception text to a client.
- Keep the Ruff target at `py310`, as Meridian does, so that the provider
  code stays as Meridian wrote it.
- Keep the three `--exclude-module` options of `release/build_archive.py`.
  The `readline` exclusion keeps the GPL `libreadline` out of the Linux
  archive.

## Commits

- Use the PR title as the squash commit subject.
- End the commit message with a `Signed-off-by` line.

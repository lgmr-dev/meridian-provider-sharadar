# meridian-provider-sharadar

A wrong number from this plug-in can change the tax filings and retirement
decisions of a household.

## Commands

```sh
make install
make hooks
make check
make fmt
make secrets
make dependencies
make lock
.venv/bin/python -m pytest tests/test_parity.py::test_sf1_zero_rows_give_a_zero_row_table
VERSION=0.0.0-dev make archive
```

Run `make hooks` once in each new clone, before the first commit. The
`pre-push` hook is the last privacy check before a commit is public.

## Public repository

- Each file, commit, branch name, PR, issue, comment, CI log, artifact and
  release is public.
- Never open the Meridian data directory.
- The financial values of the owner, machine names and Meridian text that this
  repository does not hold are private data.
- Use only synthetic financial values in this repository and in each PR, issue
  and comment.
- In `.github/workflows/release.yml`, keep the uv Python outside the home
  folder. The archive stores that path.

## Money

- Missing financial input is unavailable. Do not replace it with zero, a
  default or an estimate. A value that is not finite fails closed.
- Each financial value must equal the value of the Meridian provider in
  `tests/reference/`, to each decimal. A change to a financial value needs
  owner approval.
- `tests/test_source_pins.py` passes when a file in `contracts/` or
  `tests/reference/` and its `SOURCE.json` entry change together. Change these
  files only with a copy from Meridian, as `README.md` says.
- `requirements.txt` pins each runtime package to its version in the Meridian
  `requirements.lock`, so that the numbers stay equal. Use the lock at the
  commit that `tests/reference/SOURCE.json` lists for
  `server/sharadar_provider.py`.

## API key

- The key comes only from the stdin handshake. Add no code that reads
  `.secrets.json` or an environment variable for it.
- `SharadarProvider` reads `SHARADAR_API_KEY` when it gets no key. Never
  construct one without a key.
- Never put a key or a candidate key in a URL, a response or an error.

## Code

- Tickers become file names. Validate them with
  `meridian_provider_sharadar/identity.py`.
- Do not send provider exception text to a client.
- Give each new function outside `tests/` full type hints.
- Keep the Ruff target at `py310`, as Meridian does. Then the provider code
  stays as Meridian wrote it.
- Keep the three `--exclude-module` options of `release/build_archive.py`.
  The `readline` exclusion keeps the GPL `libreadline` out of the Linux
  archive.

## Pull requests

- Use the PR title as the squash commit subject.
- End the commit message with a `Signed-off-by` line.

# Shipping `windows-keylogger` — design

**Date:** 2026-11-29
**Status:** awaiting approval
**Scope:** take the finished consent-based recorder at
`E:\Cybersecurity\Workspace\keylogger` from "feature-complete on a feature
branch" to "published, installable, documented for peers".

---

## 1. Intent and the why

The tool exists: a consent-based keyboard and mouse recorder for Windows,
written to a local log file, with no network code, no concealment features,
and a mandatory system-tray icon. The code is complete and the suite is
green (141 passed, 1 skipped at commit `9f6c31f`).

What is missing is the *ship*: a public repository named `windows-keylogger`,
under a name that matches the project, with a README that a peer developer can
follow from a cold clone to a running recorder without asking a question, and
the CI, packaging and metadata that make the repository look and behave like a
finished project.

**The audience is fellow developers, reading for education.** The README is
therefore not marketing copy and not a legal waiver — it is a teaching
document that says what the code does, shows how to run it, and shows how to
detect it.

**Success looks like:** a peer clones the repo, follows the README's install
steps verbatim, runs `--dry-run`, sees their own keystrokes on stdout, and
understands *why* the code is shaped the way it is.

## 2. Goals, non-goals, anti-goals

### Goals

1. Rename the project end-to-end so that repo, distribution, import path and
   command all say `windows-keylogger`.
2. Rewrite the README for an educational audience with a copy-pasteable
   install-and-run path that starts with the safe `--dry-run` mode.
3. Add the repository hygiene a public project needs: CI, templates,
   changelog, dependabot, editor/line-ending config, complete package
   metadata.
4. Resolve the two deferred minors from the final review and add the missing
   `--version` flag.
5. Publish the repository as a **public** GitHub repo named
   `windows-keylogger`.

### Non-goals

- Not publishing to PyPI. The name stays free for whoever wants it.
- Not shipping a prebuilt executable.
- Not adding features to the recorder. The behaviour is frozen; this work is
  packaging, documentation and hygiene.
- Not changing the capture semantics. Spec §5.3 (modifier prefixing, the
  canonical modifier order) stays exactly as written.

### Anti-goals

The following are **not** in scope and are actively refused, per
`CONTRIBUTING.md` and `SECURITY.md`:

- Any concealment feature: process hiding, name spoofing, autorun stealth,
  tray-icon suppression, AV/EDR evasion.
- A `--no-tray` flag. The tray icon is the visible indicator of running state.
- Any network code, telemetry, or upload. The existing no-network test must
  keep passing.
- Backdoors of any kind (an "admin" mode, a remote-control channel, an
  unlock code).

## 3. Constraints

| Constraint | Source | Effect on the design |
| --- | --- | --- |
| The suite runs headless and must stay green | `CONTRIBUTING.md` | CI runs `pytest`; no display, tray or input device needed. |
| The no-network test scans every first-party module | commit `dc02461` | The rename and every new module must keep that test passing. No new runtime dependency may be a networking library. |
| The tray icon is mandatory | `CONTRIBUTING.md` | No flag or flag-like affordance that suppresses it. |
| Python ≥ 3.11, `pynput`/`pystray`/`Pillow` | `pyproject.toml` | Dependencies unchanged; `requirements.txt` unchanged. |
| `pip install` from PyPI is blocked in this session by the tool classifier | environment | `ruff`, `mypy`, `build`, `twine` **cannot be installed or run locally**. CI can run them, but the first CI run is unverified. See §6, risk R1. |
| The GitHub MCP plugin reads an unset env var (`GITHUB_PERSONAL_ACCESS_TOKEN`), so its requests fail with HTTP 400 | environment | The `gh` CLI authenticates from the `GITHUB_TOKEN` that is already exported and works; all GitHub steps run through `gh`. The plugin's one-line fix is in §7. |
| No git remote is configured | `git remote -v` | Same hand-off. |
| `README.md` content is asserted by `keylogger/tests/test_docs.py` | test suite | The README rewrite must keep every asserted phrase. §6 lists them. |

## 4. Approaches considered

### 4.1 Package identity

- **A1 — distribution name only.** `pyproject` name and console script become
  `windows-keylogger`; the import stays `from keylogger.capture import …`.
- **A2 — full rename.** The package directory becomes `windows_keylogger/`,
  so the import, the distribution name, the command and the repository all
  agree.

A2 was chosen. A1 leaves every source file and every test importing a package
whose name does not match the project it lives in, which is friction on every
file a peer opens. A2 is a mechanical rename across ~11 modules and ~10 test
files; the code does not change, only the name it is imported under.

### 4.2 Distribution channel

- **B1 — GitHub Releases only.** Versioned source zip; install from a clone.
- **B2 — plus a PyInstaller executable.** One file to double-click.
- **B3 — plus PyPI.** `pip install windows-keylogger`.

B1 was chosen. B2 produces an unsigned binary named after a keylogger, which
is precisely the artifact antivirus heuristics quarantine — bad for a project
whose whole thesis is transparency. B3 permanently claims a PyPI name that is
currently free; a published name is very hard to reclaim. B1 teaches a peer
how the thing actually runs.

### 4.3 CI matrix

- **C1 — Windows only** (`windows-latest`).
- **C2 — Windows + Linux**.

C1 was chosen. The tool uses `os.startfile`, the Win32 layout module and a
`.pyw` launcher; it is Windows-specific by design and the repository name
says so. The suite has never been run on Linux in this environment, so C2
would most likely land a red matrix on the repository's first public
appearance.

### 4.4 Deliverable set

One bundle, all parts included: rename + packaging polish + repo hygiene +
README rewrite + the three code-polish items. These are not independent
choices; shipping a renamed project with a stale README or without CI is not
shipping.

## 5. The design

### 5.1 Identity and naming

| Thing | Before | After |
| --- | --- | --- |
| Repository | `keylogger` | `windows-keylogger` |
| Distribution name | `keylogger` | `windows-keylogger` |
| Import package | `keylogger/` | `windows_keylogger/` |
| Console command | `keylogger-monitor` | `windows-keylogger` |
| `argparse` `prog=` | `keylogger-monitor` | `windows-keylogger` |
| Default log folder (Windows) | `%LOCALAPPDATA%\Keylogger\` | `%LOCALAPPDATA%\WindowsKeylogger\` |
| Default log folder (POSIX) | `~/.local/share/keylogger/` | `~/.local/share/windows-keylogger/` |
| Log file name | `keylog.log` | `keylog.log` (unchanged) |
| Tray tooltip | `Keylogger - capturing` / `- paused` | `Windows Keylogger - capturing` / `- paused` |
| Tray icon identifier | `keylogger` | `windows-keylogger` |
| Background launcher | `run_background.pyw` | `run_background.pyw` (unchanged) |

**Ruling (builder review, question 3):** *every* user-visible string moves
with the rename, not only the CLI banner. The README's "How to detect this
tool" section quotes observable artifacts — tray titles, the process command
line, the log path, the launcher file — so any string that changed in code
must change in the README in the same commit, or the section becomes a false
claim. Two names are deliberately **not** changed: the log *file* stays
`keylog.log` (it describes the content, not the brand) and the launcher stays
`run_background.pyw` (it describes the mechanism, not the brand).

The version number is `1.0.0` — unreleased, so there is no compatibility
burden and the old command name is dropped rather than kept as an alias.
The default log folder changes name so that a log's location tells you which
tool wrote it; this is a pre-release project with no users to migrate.

**Rename mechanics:** `git mv keylogger windows_keylogger`, then update every
absolute import, the `pyproject.toml` package list, `pytest`'s `pythonpath`,
the `.pyw` launcher, and the test suite's own imports. No module contents
change except the imports themselves.

### 5.2 Single source of version truth

`pyproject.toml` stops carrying a literal version and reads it from the
package:

```toml
[project]
dynamic = ["version"]

[tool.setuptools.dynamic]
version = { attr = "windows_keylogger.__version__" }
```

`windows_keylogger/__init__.py` keeps `__version__ = "1.0.0"`. The new
`--version` flag prints that same value. One place to bump.

### 5.3 Packaging metadata

Complete `[project]` metadata for a public repo: description, `readme`,
`requires-python`, `license` as a PEP 639 licence *expression*
(`license = "MIT"`) with `license-files = ["LICENSE"]` — the current
`license = { file = "LICENSE" }` form is deprecated — plus `authors`,
`keywords`, `classifiers` (including the Windows-only and "education"
classifiers), and `urls` pointing at the repository, issues and security
policy.

**Ruling (builder review, question 4):** `build-system.requires` is raised
from `setuptools>=68` to `setuptools>=77`, because the PEP 639 licence
expression and `license-files` need setuptools 77 or newer, and the build
job runs in an isolated environment that resolves the floor. Relying on
"pip installs the newest setuptools anyway" is not a decision a build system
should depend on.

`[project.optional-dependencies]` keeps `dev = ["pytest>=8.0,<9.0"]`
and gains `lint = ["ruff==0.14.4"]` and `build = ["build>=1.2,<2.0",
"twine>=5.1,<6.0"]`.

### 5.4 Command line

Add `--version`, which prints `windows-keylogger 1.0.0` and exits 0, using
`argparse`'s `action="version"`. The banner text is updated to say
"Windows Keylogger" and keeps its existing consent warning verbatim.

### 5.5 Code polish (the three items)

1. **`--version`** — as above.
2. **`LogWriter.__del__`** — the deferred minor: the writer relies on
   `close()` being called; add a `__del__` that closes the handle if it is
   still open, guarded so it never raises during interpreter shutdown.
3. **Config error messages** — the deferred minor: a `ConfigError` must name
   the offending key *and* the rejected value, e.g. `max_bytes must be an
   integer of at least 1, got 0`, so a peer can fix their JSON without
   reading the source.

### 5.6 Repository hygiene

New files:

- `.github/workflows/ci.yml` — Windows-only, three jobs:
  - `test`: install `.[dev,lint]`, run `python -m pytest windows_keylogger/tests -v`;
  - `lint`: run `ruff check` and `ruff format --check`;
  - `build`: run `python -m build`, then `twine check dist/*` and assert the
    sdist and wheel contain the renamed package.
- `.github/workflows/release.yml` — triggered by a `v*` tag push; builds the
  sdist and wheel, and creates the GitHub Release with them attached
  (`permissions: contents: write`, `gh release create` with
  `GITHUB_TOKEN`). The `build` job of `ci.yml` uploads the same two
  artifacts as workflow artifacts, so a failed release can be re-run from a
  successful build.

**Ruling (builder review, question 4):** the `test` job runs a **matrix of
Python 3.11 and 3.13** — the declared floor and the current release. One
interpreter would be safer against a first-run red matrix, but `3.11` alone
would leave the README's "3.11 or newer" claim narrower than what is
verified. Two versions, no more.

**Ruling (builder review, question 2):** shipping *does* include a tagged
release: `v1.0.0` is tagged and published as a GitHub Release carrying the
sdist and the wheel, matching §4.2's "versioned source zip" channel. The
deliverable is therefore "repo is public **and** `v1.0.0` is released", not
"repo is public".
- `.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`,
  `config.yml` — the config one states that requests for concealment
  features are out of scope, matching `SECURITY.md`.
- `.github/PULL_REQUEST_TEMPLATE.md` — checklist: tests first, no-network
  test green, no concealment features.
- `.github/dependabot.yml` — weekly pip + github-actions updates.
- `.editorconfig` — 4-space indent, UTF-8, LF for text, trailing newline.
- `.gitattributes` — `* text=auto eol=lf`, `*.py text eol=lf`,
  `*.bat text eol=crlf`, `*.png binary`.
- `CHANGELOG.md` — Keep a Changelog format, `1.0.0` entry dated 2026-11-29.

**Ruling (builder review, question 6):** the repository publishes its design
documentation, but under a name that makes sense to a public reader: the
internal `docs/superpowers/specs/` tree moves to `docs/design/`. `.gitignore`
gains `.serena/` (a tool-local cache), `.superpowers/` (the SDD ledger, whose
own `.gitignore` already excludes it) and `.remember/`; `.pytest-out.txt` is
already ignored. The working tree must be clean of untracked noise before the
public push, because "no unexplained files in the repository" is part of what
this work is for.

**Ruling (builder review, minor):** `requirements.txt` keeps the three
runtime dependencies and **drops** `pytest`, which belongs to the `dev`
extra. `CONTRIBUTING.md` is updated to install `pip install -e ".[dev,lint]"`
once, instead of the current two-step that installs the project and then
installs the requirements file on top of it.

### 5.7 README rewrite

Structure, in order:

1. Title and one-paragraph description ("a Windows keylogger written to be
   read, not to be hidden").
2. **Consent and legal notice** — must survive the rewrite; the test asserts
   the heading, the words "password" and "authorized".
3. **What it does not do** — must keep the exact phrases "no network access"
   and "does not hide from task manager" (the test asserts them).
4. **Requirements** — Windows 10/11, Python 3.11+.
5. **Install** — clone, `pip install -e .`; note that it is not on PyPI and
   why.
6. **Quick start** — the copy-pasteable path, deliberately ordered:
   `--dry-run` first, then a real run, then the background run.
7. **Usage** — flag table including the new `--version`.
8. **Log format**, **Configuration**, **How the code works** (a short
   module-by-module map — this is the educational part), **How to detect this
   tool**, **Troubleshooting**, **Legal and safety**, **Contributing**,
   **License**.

Every command-line flag must appear in the README (asserted by
`test_readme_documents_every_command_line_flag`), and the README must keep
"no `--no-tray`" and "no `--no-console`" (asserted by
`test_readme_does_not_offer_the_removed_flags`). The "How to detect this
tool" heading must stay (asserted).

The "How the code works" section is new and is the main education payload: one
short paragraph per module — `capture.py` (pynput → events), `events.py`
(modifier composition and rendering), `win32_layout.py` (why Windows reports
ctrl+letter as a control code and how the character is recovered),
`writer.py` (rotation), `tray.py` (the mandatory indicator), `config.py`,
`cli.py` (wiring) — plus a "try this" experiment per module.

### 5.8 Testing

The existing suite is the regression net for the rename: the rename touches
every import in it, so a green suite proves the rename was complete. Two
**edits** to existing test files (not new files):

- `test_package.py`: the console-script assertion changes from
  `keylogger-monitor == "keylogger.cli:main"` to
  `windows-keylogger == "windows_keylogger.cli:main"`; the distribution-name
  assertion is added; and the version test is rewritten to assert that
  `pyproject.toml` declares the version dynamically from
  `windows_keylogger.__version__` rather than repeating it.
- `test_cli.py`: `--version` prints the version and exits 0.

The no-network test is not modified; it is the proof that the shipping work
added no network code.

### 5.9 What the CI green build proves

`pytest` green (the rename is complete and behaviour is unchanged),
`ruff` clean (the code is consistent), `python -m build` + `twine check`
green (the package is installable and its metadata is valid), and the built
wheel contains `windows_keylogger/`.

## 6. Risks

| # | Risk | Mitigation |
| --- | --- | --- |
| R1 | `ruff`/`build`/`twine` cannot be installed in this session, so the CI configuration is unverified and the first CI run may be red on lint or metadata. | The lint config is written conservatively (`select = ["E","F","I","UP","B"]`, per-file ignores for the test doubles). If CI's first run fails only on lint, the fix is a config line or a `ruff --fix` pass, not a redesign. Fallback if it stays awkward: demote `lint` to a non-required job and say so in the README. |
| R2 | The README rewrite breaks `test_docs.py`. | The asserted phrases are enumerated in §5.7 and are checked before the rewrite is committed; the suite is the gate. |
| R3 | The rename misses a reference (a `.pyw` launcher, a doc string, a `subprocess` call in a test). | The suite, plus `python -m build` and a `grep` for the old package name over the tree, catches every one. |
| R4 | The default log folder name changes, so a stale `%LOCALAPPDATA%\Keylogger\` folder is orphaned. | Unreleased project: no migration needed. The README documents the new path; `config.py`'s default is the only place it appears. |
| R5 | The GitHub repo must be created before the `urls` metadata can point at it. | The owner (`Ahmed-M-Ezzat`) and the free name are verified (§7); the metadata uses `https://github.com/Ahmed-M-Ezzat/windows-keylogger`, and the repository is created with `gh repo create` at the end of the plan. |

## 7. The hand-off: creating the public repository

The GitHub MCP plugin is misconfigured — its `.mcp.json` sends
`Authorization: Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}` and that variable is
unset, so the request goes out as `Bearer ` and GitHub answers with HTTP 400
"Authorization header is badly formatted". The same personal access token is
exported as `GITHUB_TOKEN`, and the **GitHub CLI works with it**
(`gh api user` succeeds), so the shipping steps run through `gh` rather than
through the MCP server. Fixing the plugin is a one-line change to
`~/.claude/settings.json` (alias the variable) plus a restart, and is
orthogonal to this work.

```bash
# 1. make the completed branch the public main.  History is preserved --
#    no squash, no orphan branch.  A public repository whose history shows
#    the project being built in the open is a feature for an educational
#    project, not a problem.
git switch main
git merge --ff-only feature/keylogger-v1
git branch -d feature/keylogger-v1

# 2. publish
git remote add origin https://github.com/Ahmed-M-Ezzat/windows-keylogger.git
git push -u origin main

# 3. cut the release -- the tag push runs .github/workflows/release.yml,
#    which builds the sdist and wheel and creates the GitHub Release
git tag -a v1.0.0 -m "Windows Keylogger 1.0.0"
git push origin v1.0.0
```

The repository itself is created with the GitHub CLI, which authenticates from
the `GITHUB_TOKEN` already present in the environment:

```bash
gh repo create windows-keylogger --public --source . --remote origin --push \
  --description "Consent-based keyboard and mouse activity recorder for Windows, for education."
```

with the repository itself created in the GitHub UI (or with `gh repo create
windows-keylogger --public --source . --remote origin --push`, if the user
has `gh` available in their own shell).

**Preconditions — both resolved:**

1. **The GitHub owner/account: `Ahmed-M-Ezzat`.** Verified with
   `gh api user`. The name `windows-keylogger` was checked and is **free**
   under that account (`gh repo view` and `gh search repos` both find
   nothing), so the repository name in §5.1 stands. The owner segment is
   substituted into the `urls` metadata, the README's clone and issue links,
   the issue-template config, the `SECURITY.md` advisory link and the
   `git remote add` command.
2. **Private security reporting: GitHub's private advisory form**, at
   `https://github.com/Ahmed-M-Ezzat/windows-keylogger/security/advisories/new`.
   The user chose not to publish an email address. `SECURITY.md` currently
   says "report this privately" but names no channel at all; that works for a
   single author and fails the moment the repository is public, because the
   most likely first issue filed by a peer is a security bug with nowhere to
   go. The advisory form is a real private channel — it opens a private
   thread visible only to the reporter and the maintainer — so
   `SECURITY.md` points at it, and the bug-report template points at it too
   instead of at a public issue.

## 8. Left to the builder

- The exact `ruff` rule selection, tuned against the existing code style
  (the codebase is already PEP 8-ish, single-quoted strings, four spaces).
- The exact wording of the README's "How the code works" module map.
- The `CHANGELOG.md` entry body.
- The bug-report template's field list.
- Whether `requirements.txt` stays as-is — **decided in §5.6**: runtime deps
  only; `pytest` moves to the `dev` extra.

## 9. References

- Behavioural spec: `E:\Cybersecurity\Workspace\docs\superpowers\specs\2026-11-28-keylogger-design.md`
  §5.3 (key naming), §5.9 (testing), §5.10 (documentation).
- Implementation plan to date: `E:\Cybersecurity\Workspace\docs\superpowers\plans\2026-11-28-keylogger.md`
  (Tasks 1–9).
- Ledger: `.superpowers/sdd/2026-11-28-keylogger/progress.md` (gitignored).
- House rules: `CONTRIBUTING.md`, `SECURITY.md`.

# os-autoinst-scripts Agent Guidelines

Collection of scripts (Bash, Python, Perl) for os-autoinst and openQA.

## Build & Test Commands

- `make test`: Run all unit tests (Bash and Python).
- `make test-bash`: Run only Bash tests (uses `prove` and `test-tap-bash`).
- `make test-python`: Run only Python tests (uses `pytest`).
- `make checkstyle`: Run all style checks (shellcheck, shfmt, yamllint, ruff, `ty`, vulture, gitlint).
- `make shfmt`: Automatically format shell scripts.
- `make update-deps`: Update dependencies based on `dependencies.yaml`.
- `make test-with-coverage`: Run the Python tests with coverage of the scripts and
  `openqa_llm_investigate`.

## Quality Gates

- Coverage must stay at 100% (`fail_under = 100` in `pyproject.toml`) and
  `vulture --min-confidence 80` rejects unused constants and helpers, so every new
  rule needs a test that exercises it.
- `check-conventions` fails on `@patch` decorators in `tests/`; use `mocker` from
  `pytest-mock`.
- `tests/data/analysis/golden/<job>/` replays recorded openQA routes and compares
  `analyze_job` output byte-for-byte: re-record `expected.txt` whenever the analysis
  text changes, and record new jobs with an `httpx` route-dump wrapper.
- Commit messages are checked by `make test-gitlint` with conventional commits, e.g.
  scope `llm-investigate` for `openqa-llm-investigate`.

## Conventions

- Code style: For shell scripts, use `make shfmt`. For Python, use `ruff` (via `make checkstyle`).
- Linting: Always run `make checkstyle` before claiming completion.
- Testing: Add tests for new features or bug fixes in `test/` (for Bash) or `tests/` (for Python).
- Dependencies: Update `dependencies.yaml` and run `make update-deps`.
- Prompt changes in `openqa-llm-investigate` need re-evaluation on the production
  gemma model plus a control job of the opposite class (see the `openqa` skill);
  prompt-only rules are not enough for small models, enforce verdicts in code.

## Constraints

- `tasks/`: Read/write for planning. Never run git operations on this
  directory.
- Never run git clean or any command that deletes unversioned files. Ask for
  confirmation.

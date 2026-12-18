# Contributing

Thank you for helping. Issues and pull requests in English are preferred.

## Reporting a problem

Use the issue forms. When the spec and the live API disagree, include the
full request URL and the status and body you got back: every fix is decided
by what api.gleif.org actually does, not by what its documentation says.

## Development

```bash
uv sync
uv run pytest                        # offline tests
uv run pytest -o addopts= -m live    # contract tests against api.gleif.org (60 requests/minute)
uv run ruff check src tests scripts
uv run ruff format src tests scripts
```

`dist/` and `docs/fixes.md` are generated. Never edit them or
`src/gleif_openapi/upstream/original.yaml` by hand; change the code and run

```bash
uv run gleif-openapi build-all
uv run gleif-openapi docs -o docs/fixes.md
```

The tests fail when the generated files are out of date.

### Adding or changing a fix

1. Write a function in `src/gleif_openapi/fixes/` and register it with
   `@fix(id, category=..., summary=..., requires=[...])`.
2. Add its ID to `ORDER` in `src/gleif_openapi/fixes/__init__.py`, after the
   fixes it builds on.
3. Explain in the docstring why the fix is right and how it was verified.
   The docstring becomes its entry in `docs/fixes.md`.
4. If a bundled profile disables a fix that yours requires, disable yours
   there too.
5. If the fix adds a new object or enum, give it a name in
   `src/gleif_openapi/fixes/codegen.py`; the tests say which.
6. Rebuild `dist/` and `docs/fixes.md`, and add a line to `CHANGELOG.md`
   under `[Unreleased]`.

Pull requests that change `dist/` or `tests/live/` also run the live
contract tests.

## Commit messages and pull request titles

This repository follows [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <description in lower case>
```

for example `fix(sort): allow descending values in the sort enum` or
`ci: test Python 3.11 to 3.15`. Common types are `feat`, `fix`, `docs`,
`test`, `ci`, `refactor` and `chore`.

Pull requests are squash-merged, and the commit on `main` takes the pull
request's title, so the title is what counts. The **PR title** workflow
checks it on every pull request.

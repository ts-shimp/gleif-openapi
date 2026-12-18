# gleif-openapi

[![CI](https://github.com/ts-shimp/gleif-openapi/actions/workflows/ci.yml/badge.svg)](https://github.com/ts-shimp/gleif-openapi/actions/workflows/ci.yml)
[![Weekly check](https://github.com/ts-shimp/gleif-openapi/actions/workflows/weekly.yml/badge.svg)](https://github.com/ts-shimp/gleif-openapi/actions/workflows/weekly.yml)

[日本語](README.ja.md)

A corrected, validated and configurable OpenAPI specification for the
[GLEIF API](https://www.gleif.org/en/lei-data/gleif-api), the free public API
for Legal Entity Identifier (LEI) data.

GLEIF documents its API in [Postman](https://documenter.getpostman.com/view/7679680/SVYrrxuU).
The OpenAPI file derived from that documentation is not valid OpenAPI, has a
wrong export path, describes filters only in prose, leaves out fields that
every live response contains, and repeats the same schemas dozens of times.
That makes it hard to generate clients or tools from it.

This project keeps the upstream file untouched and applies a list of
**fixes** to it. Each fix has an ID, so you can choose which ones you want.
Every fix that changes what the spec says about the API's behaviour was
checked against the live API, and a weekly job compares the built spec with
the live API again.

## Download

Ready-built specifications are in [`dist/`](dist/) and attached to each
[release](https://github.com/ts-shimp/gleif-openapi/releases):

| File | Profile | Use it when |
|---|---|---|
| [`openapi.yaml`](dist/openapi.yaml) | `default` | You want everything. Start here. |
| [`openapi.no-deep-object.yaml`](dist/openapi.no-deep-object.yaml) | `no-deep-object` | Your code generator handles `style: deepObject` poorly. |
| [`openapi.minimal.yaml`](dist/openapi.minimal.yaml) | `minimal` | You want only the error fixes and a file close to upstream. |

All are OpenAPI 3.0.3.

## What is fixed

See [docs/fixes.md](docs/fixes.md) for the full list, with the reason for
each fix. In short:

- **Correctness**: the export path typo, the empty `responses` that makes the
  upstream file invalid, success responses declared as `default`, wrong
  content types.
- **Completeness**: fields and relationships the live API returns but the
  upstream file omits, pagination/filter/sort on endpoints where they were
  verified to work, and the 400/404 error responses.
- **Validation**: `pattern` for every kind of `{id}`, enums for export formats
  and completion fields, and patterns for the entity category and
  registration status filters that still accept the filter operators
  (`!LAPSED`, `ISSUED,LAPSED`).
- **Style**: `page[size]`/`page[number]` and `filter[...]` as `deepObject`
  parameters, so clients get typed `page` and `filter` arguments.
- **Structure**: identical inline schemas moved to `components` and shared
  with `$ref`.
- **Codegen**: an `operationId` for every operation, one tag per operation,
  and a named component for every object and enum, with names that say what
  they are (`LeiRecord`, `LeiRecordListResponse`, `CountryResponse`), so
  generated classes and methods get readable, stable names.

## Build your own

Requires Python 3.11+.

```bash
pip install git+https://github.com/ts-shimp/gleif-openapi
# or, from a clone: uv sync && uv run gleif-openapi ...

gleif-openapi list                     # all fixes, with categories
gleif-openapi profiles                 # bundled profiles
gleif-openapi build -o openapi.yaml    # default profile
gleif-openapi build -p minimal --enable id-path-patterns -o openapi.yaml
gleif-openapi build --disable category:style --disable filter-other-endpoints -o openapi.yaml
```

A profile is a small YAML file. Pass its path with `-p`:

```yaml
# my-profile.yaml
description: Everything except the schema deduplication.
extends: default            # optional
enable: [all]               # fix IDs, "category:<name>" or "all"
disable: [dedupe-schemas]
```

If a fix needs another one that you disabled, the build stops and says
which.

## How it stays correct

- `tests/test_build.py` validates every profile, every fix on its own, and
  the spec with each fix left out. It also fails when a fix stops changing
  the upstream file, for example because GLEIF fixed the problem.
- `tests/live/` calls every GET endpoint of the live API and checks that the
  status and body match the spec, and that the body has no undocumented
  fields. It runs every Monday and opens an issue when something differs.
- `scripts/check_upstream.py` watches GLEIF's Postman documentation and opens
  a pull request when it changes.

## Development

```bash
uv sync
uv run pytest                    # offline tests
uv run pytest -o addopts= -m live   # contract tests against api.gleif.org
uv run gleif-openapi build-all   # rebuild dist/
uv run gleif-openapi docs -o docs/fixes.md
```

To add a fix, write a function in `src/gleif_openapi/fixes/`, register it
with `@fix(...)`, add its ID to `ORDER` in `fixes/__init__.py`, then rebuild
`dist/` and `docs/fixes.md`. Explain in the docstring why the fix is right
and how it was verified; the docstring becomes its documentation.

## Contributing

Bug reports are welcome, especially where the spec and the live API disagree:
open an [issue](https://github.com/ts-shimp/gleif-openapi/issues/new/choose)
with the request you sent and what came back. See
[CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

The code is under the [MIT License](LICENSE). The specification is derived
from GLEIF's public API documentation; GLEIF is not affiliated with this
project. LEI data itself is published by GLEIF under CC0.

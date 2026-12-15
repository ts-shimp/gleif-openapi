# Changelog

## Unreleased

- First version, migrated from `gleif-api-mod`. The default profile produces the
  same specification as before, with descriptions in English.
- Every modification is now a fix with an ID; profiles choose which fixes run.
- Bundled profiles: `default`, `minimal`, `no-deep-object`.
- Weekly contract tests against the live API and a watch on GLEIF's documentation.
- Fixes from the first live run: `unify-lei-records`, `lei-record-optional-fields`,
  `entity-other-names`, `jsonapi-meta-and-links`, `nullable-attributes`,
  `resource-attributes`, `bogus-formats`; `mic` is an array; 404 bodies are JSON:API
  errors; one `{id}` parameter per resource.

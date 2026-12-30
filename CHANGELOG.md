# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.4.0] - 2026-12-30

Response schemas match the live API more closely: fields that had no type get
one, and more fields are nullable. Regenerate clients that were built from
v0.3.0; values that were unknown are now strings, lists or objects, and some
fields that were always present may be `null`.

### Added

- `spec-metadata` fix (new `metadata` category): `info.description` starts
  with a notice that the spec is unofficial and says where to report
  problems; `info.contact`, `info.termsOfService` and `externalDocs` (GLEIF's
  Postman documentation) are added. API directories such as APIs.guru show
  these fields to readers.
- `untyped-fields` fix (`completeness`): fields that upstream declares without
  a type, because its example was `null` or an empty list, now have one:
  `entity.category`, `entity.legalName.language`, `entity.otherAddresses`,
  `entity.successorEntity`, `valueOld` and `context` of field modifications,
  `enum` and `resource` of field definitions, and others. Generated clients
  expose them as strings, lists or the new `OtherEntityAddress` and
  `FieldModificationContext` classes instead of unknown values.

### Fixed

- `openSupplyHub` of LEI records is an array of `OpenSupplyHubReference`
  objects (`osid`, `entityLevel`) or `null`. It had no type, so generated
  clients exposed it as an unknown value.
- The live contract tests report a value found where the spec gives no type.
  Such a schema accepts everything, so the wrong `openSupplyHub` went
  unnoticed.
- `nullable-attributes` covers more fields that are `null` on some live
  records: `website`, `internationalOrganizationName` and `jurisdictions` of
  registration authorities, `country`, `countryCode` and `names` of entity
  legal forms, `valueNew` of field modifications, and the `language` of region
  names. Clients that validate responses failed on them.
- `lei-record-attributes` adds `validatedAt.other` to
  `registration.otherValidationAuthorities`.
- The live contract tests read every page of the shorter lists, and 200 LEI
  records for each of several countries, statuses and categories, so that rare
  values are noticed.

### Changed

- The `default` profile applies all 34 fixes (32 in v0.3.0).

## [0.3.0] - 2026-12-19

Filters on `/api/v1/lei-records` accept the operators the API supports. The
`EntityCategory` and `RegistrationStatus` schemas are removed, so regenerate
clients that were built from v0.2.0 and pass these filters as strings.

### Added

- `filter-value-patterns` fix (`validation`): `filter[entity.category]` and
  `filter[registration.status]` of `/api/v1/lei-records` are checked with a
  pattern that accepts the filter operators: negation (`!LAPSED`), any of
  (`ISSUED,LAPSED`) and none of (`!ISSUED,LAPSED`).
- Issue forms, a fuller contributing guide and project URLs in `pyproject.toml`.

### Fixed

- `filter-deep-object` no longer puts an `enum` on `entity.category` and
  `registration.status`: it rejected valid filter values with operators. The
  values are listed in the descriptions. The `EntityCategory` and
  `RegistrationStatus` schemas are gone; generated clients take a string.
- `CANCELLED` and `TRANSFERRED` are no longer listed as
  `filter[registration.status]` values: the API rejects them with 400
  "Invalid enum value".
- The Japanese README and explanation are up to date with v0.2.0.

### Changed

- The `default` profile applies all 32 fixes (31 in v0.2.0).

## [0.2.0] - 2026-12-17

Generated clients get readable, stable class names. Class names differ from
v0.1.0, so regenerate clients that were built from it.

### Added

- `schema-names` fix (`codegen`): component schemas are named after what
  they are, looked up from where they are used, instead of the automatic
  names from `dedupe-schemas`. For example `LeiRecordsSchema2` is now
  `LeiRecordListResponse`, `SchemaData` is `LeiRecord` and `ItemsAttributes4`
  is `EntityLegalFormAttributes`. The filter schemas use the singular
  (`LeiRecordFilter`, `CountryFilter`, ...).
- `inline-schema-names` fix (`codegen`): the objects and enums that were
  still inline (response bodies, `links`, `meta`, relationships, enums) are
  named components, such as `CountryResponse`, `SelfLinks`, `GoldenCopyMeta`
  and `RelatedRelationship`. Code generators no longer invent numbered class
  names such as `Links9` or `LeiIssuer1`. Where upstream describes a resource
  differently in its list and single responses, the component accepts both.
  The `/api/v1/fields` schemas are named `FieldDefinition...`, since `Field`
  clashes with names in common libraries (Pydantic's `Field`).

### Changed

- Python 3.11 or later is required. Python 3.10 reached its end of life on
  2026-10-01. CI tests every supported version, 3.11 to 3.15.
- The `default` profile applies all 31 fixes (29 in v0.1.0).

## [0.1.0] - 2026-12-16

First release. Migrated from `gleif-api-mod`.

### Added

- Every modification of the upstream specification is a fix with an ID and a
  category; profiles choose which fixes run (`gleif-openapi build`, `list`,
  `profiles`, `build-all`, `docs`).
- Bundled profiles: `default` (all 29 fixes), `minimal` (obvious errors only)
  and `no-deep-object` (for generators that handle `style: deepObject` poorly).
  The built files are in `dist/` and attached to the release.
- `codegen` fixes: an `operationId` for every operation, and one tag per
  operation.
- `sort` accepts descending values (`-code`, `-name`) in its enum.
- Fixes found by checking the live API: `unify-lei-records`,
  `lei-record-optional-fields`, `entity-other-names`, `jsonapi-meta-and-links`,
  `nullable-attributes`, `resource-attributes`, `bogus-formats`.
- Offline tests validating every profile and every fix, and live contract
  tests against `api.gleif.org`, run weekly, on changes to the spec and on pull
  requests.
- A weekly watch on GLEIF's Postman documentation.
- README in English and Japanese, fix catalogue (`docs/fixes.md`) and a
  Japanese explanation for beginners (`docs/ja/explanation.md`).

### Changed (compared with `gleif-api-mod`)

- Descriptions are in English.
- `mic` is an array of strings, not a string.
- 404 responses are JSON:API errors; plain text only for some malformed paths.
- The `{id}` path parameter is defined once per resource (`LeiRecordId`,
  `LeiIssuerId`, ...).

[Unreleased]: https://github.com/ts-shimp/gleif-openapi/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/ts-shimp/gleif-openapi/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/ts-shimp/gleif-openapi/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ts-shimp/gleif-openapi/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ts-shimp/gleif-openapi/releases/tag/v0.1.0

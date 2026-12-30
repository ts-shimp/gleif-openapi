"""All fixes. Importing this package registers them.

The order of ``ORDER`` is the order in which fixes run. Some fixes look at
what earlier ones produced (for example ``error-responses`` adds a 400
response to every operation that has query parameters, so it runs after
every fix that adds parameters).
"""

from . import codegen, completeness, correctness, metadata, parameters, structure, validation, version  # noqa: F401

ORDER = [
    # correctness
    "export-path-typo",
    "default-response-to-200",
    "isins-response",
    "vnd-api-content-type",
    "export-content-types",
    "bogus-formats",
    # completeness of response schemas
    "unify-lei-records",
    "lei-record-attributes",
    "entity-fields",
    "lei-record-relationships",
    "entity-other-names",
    "lei-record-optional-fields",
    "nullable-attributes",
    "resource-attributes",
    "untyped-fields",
    # validation
    "id-path-patterns",
    "export-format-enum",
    "completion-params",
    # parameters
    "page-deep-object",
    "pagination-other-endpoints",
    "filter-deep-object",
    "filter-value-patterns",
    "filter-other-endpoints",
    "sort-params",
    "jsonapi-meta-and-links",
    # structure
    "shared-id-parameters",
    "error-responses",
    "dedupe-schemas",
    # codegen
    "schema-names",
    "inline-schema-names",
    "operation-ids",
    "single-tags",
    # metadata
    "spec-metadata",
    # version
    "openapi-3-0-3",
]

"""Additions for things the live API returns but upstream does not describe."""

from __future__ import annotations

import copy

from ..registry import fix
from ._util import LEI_PATTERN, add_missing_properties, components, operations

# Sources:
# - Responses of the live API (GET /api/v1/lei-records/{id}).
# - GLEIF's own change log, "GLEIF API Changes":
#   https://www.gleif.org/content/4_lei-data/1_access-and-use-lei-data/6_supporting-documents/GLEIF-API-Changes-Documentation.html

_UNDOCUMENTED = "Returned by the live API but missing from the upstream spec."

LEI_RECORD_ATTRIBUTES = {
    "mic": {
        "type": "string",
        "nullable": True,
        "description": f"ISO 10383 Market Identifier Code (MIC). {_UNDOCUMENTED}",
    },
    "ocid": {
        "type": "string",
        "nullable": True,
        "description": f"OpenCorporates ID. {_UNDOCUMENTED}",
    },
    "qcc": {
        "type": "string",
        "nullable": True,
        "description": f"Qichacha (QCC) company ID. {_UNDOCUMENTED}",
    },
    "gem": {
        "type": "string",
        "nullable": True,
        "description": f"Global Energy Monitor (GEM) ID. {_UNDOCUMENTED}",
    },
    "spglobal": {
        "type": "array",
        "nullable": True,
        "items": {"type": "string"},
        "description": f"S&P Global company IDs. {_UNDOCUMENTED}",
    },
    "conformityFlag": {
        "type": "string",
        "nullable": True,
        "description": "Whether the record conforms to the current LEI data quality "
        f"rules (Common Data File format). {_UNDOCUMENTED}",
    },
}


@fix(
    "lei-record-attributes",
    category="completeness",
    summary="Add `mic`, `ocid`, `qcc`, `gem`, `spglobal` and `conformityFlag` to LEI record attributes.",
)
def lei_record_attributes(spec, ctx):
    """These attributes appear in every LEI record returned by the live API
    but are not described upstream. They are nullable."""
    add_missing_properties(spec, {"entity", "registration"}, LEI_RECORD_ATTRIBUTES)


_FROM_CHANGELOG = "Listed in GLEIF's \"GLEIF API Changes\" document but missing from the upstream spec."

ENTITY_FIELDS = {
    "creationDate": {
        "type": "string",
        "format": "date-time",
        "nullable": True,
        "description": f"Date the legal entity was created. {_FROM_CHANGELOG}",
    },
    "subCategory": {
        "type": "string",
        "nullable": True,
        "description": f"Sub-category of the legal entity. {_FROM_CHANGELOG}",
    },
    "successorEntities": {
        "type": "array",
        "description": (
            "Successor entities. Added to support more than one successor; the "
            "singular `successorEntity` is kept for backward compatibility and "
            f"holds the first successor. {_FROM_CHANGELOG}"
        ),
        "items": {
            "type": "object",
            "properties": {
                "lei": {"type": "string", "nullable": True, "pattern": LEI_PATTERN},
                "name": {"type": "string", "nullable": True},
                "lang": {"type": "string", "nullable": True},
            },
        },
    },
    "eventGroups": {
        "type": "array",
        "description": (
            "Legal entity events (mergers, name changes, ...) grouped by the "
            "`group_id` of `lei:LegalEntityEvent` in the CDF XML. "
            f"{_FROM_CHANGELOG}"
        ),
        "items": {
            "type": "object",
            "properties": {
                "groupType": {"type": "string"},
                "events": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "validationDocuments": {"type": "string", "nullable": True},
                            "validationReference": {"type": "string", "nullable": True},
                            "effectiveDate": {"type": "string", "format": "date-time", "nullable": True},
                            "recordedDate": {"type": "string", "format": "date-time", "nullable": True},
                            "type": {"type": "string"},
                            "status": {"type": "string"},
                            "affectedFields": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "value": {"type": "string"},
                                        "xpath": {"type": "string"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}


@fix(
    "entity-fields",
    category="completeness",
    summary="Add `creationDate`, `subCategory`, `successorEntities` and `eventGroups` to `entity`.",
)
def entity_fields(spec, ctx):
    """Fields added to `entity` for CDF 3.1, documented in GLEIF's change log
    and present in live responses."""
    add_missing_properties(
        spec, {"legalName", "legalAddress", "headquartersAddress", "legalForm"}, ENTITY_FIELDS
    )


def _uri_links(*keys: str) -> dict:
    return {
        "type": "object",
        "properties": {
            "links": {
                "type": "object",
                "properties": {k: {"type": "string", "format": "uri"} for k in keys},
            }
        },
    }


LEI_RECORD_RELATIONSHIPS = {
    "ultimate-children": _uri_links("relationship-records", "related"),
    "associated-entity": _uri_links("related"),
    "successor-entity": _uri_links("related"),
    "successor-entities": _uri_links("related"),
    "field-modifications": _uri_links("related"),
    "fund-manager": _uri_links("lei-record", "relationship-record"),
    "managed-funds": _uri_links("related", "relationship-records"),
    "umbrella-fund": _uri_links("lei-record", "relationship-record"),
    "sub-funds": _uri_links("related", "relationship-records"),
    "master-fund": _uri_links("lei-record", "relationship-record"),
    "feeder-funds": _uri_links("related", "relationship-records"),
    "head-office": _uri_links("lei-record", "relationship-record"),
    "branches": _uri_links("related", "relationship-records"),
}


@fix(
    "lei-record-relationships",
    category="completeness",
    summary="Add the fund, branch, successor and other relationship links of LEI records.",
)
def lei_record_relationships(spec, ctx):
    """Relationship links listed in GLEIF's change log (fund relationships from
    RR CDF 3.1, international branches from RR CDF 2.1, successors, ...). A
    link only appears when the record has that relationship, so none is
    required."""
    add_missing_properties(spec, {"direct-parent", "lei-issuer"}, LEI_RECORD_RELATIONSHIPS)


ERROR_SCHEMA = {
    "type": "object",
    "description": (
        "One error returned by the GLEIF API. Which keys are present depends on "
        "the kind of error (a sort error has only `source`, a missing required "
        "parameter has `status`/`title`/`detail`/`source`, a field error has "
        "`status`/`code`/`title`/`detail`), so all of them are optional."
    ),
    "properties": {
        "status": {"type": "string", "description": "HTTP status code, as a string.", "example": "400"},
        "code": {"type": "string", "description": "Machine-readable error code."},
        "title": {"type": "string", "description": "Short summary of the error."},
        "detail": {"type": "string", "description": "Detailed explanation of the error."},
        "source": {
            "type": "object",
            "description": "The parameter that caused the error.",
            "properties": {"parameter": {"type": "string", "example": "page.size"}},
        },
    },
}

ERROR_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {"errors": {"type": "array", "items": {"$ref": "#/components/schemas/Error"}}},
    "required": ["errors"],
}

RESPONSE_400 = {
    "description": (
        "Invalid query parameter (page[size] out of range, sort or filter "
        "value not allowed, required parameter missing, ...)."
    ),
    "content": {"application/vnd.api+json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
}

RESPONSE_404 = {
    "description": (
        "No resource matches the identifier. The body is the plain text "
        "`404 Not Found`, not JSON."
    ),
    "content": {"text/plain": {"schema": {"type": "string"}, "example": "404 Not Found"}},
}


@fix(
    "error-responses",
    category="completeness",
    summary="Add the 400 and 404 error responses observed on the live API.",
)
def error_responses(spec, ctx):
    """Upstream defines no error responses. On the live API:

    - every invalid query parameter returns 400 with a JSON:API style
      `{"errors": [...]}` body;
    - an unknown or malformed identifier in the path returns 404 with the
      plain-text body `404 Not Found`.
    """
    schemas = components(spec, "schemas")
    schemas["Error"] = copy.deepcopy(ERROR_SCHEMA)
    schemas["ErrorResponse"] = copy.deepcopy(ERROR_RESPONSE_SCHEMA)
    param_defs = spec.get("components", {}).get("parameters", {})

    def is_query_param(p) -> bool:
        if not isinstance(p, dict):
            return False
        if "$ref" in p:
            return param_defs.get(p["$ref"].rsplit("/", 1)[-1], {}).get("in") == "query"
        return p.get("in") == "query"

    for path, method, op, item in operations(spec):
        if method != "get":
            continue
        params = (op.get("parameters") or []) + (item.get("parameters") or [])
        responses = op.setdefault("responses", {})
        if any(is_query_param(p) for p in params) and "400" not in responses:
            responses["400"] = copy.deepcopy(RESPONSE_400)
        if "{id}" in path and "404" not in responses:
            responses["404"] = copy.deepcopy(RESPONSE_404)

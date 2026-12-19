"""Pagination, filter and sort parameters."""

from __future__ import annotations

import copy

from ..registry import fix
from ._util import LEI_PATTERN, PAGE_PARAM_REF, add_pagination, components, ensure_page_component, operations


@fix(
    "page-deep-object",
    category="style",
    summary="Merge `page[size]` and `page[number]` into one `page` parameter with `style: deepObject`.",
)
def page_deep_object(spec, ctx):
    """OpenAPI describes `page[size]=10&page[number]=2` as one object parameter
    `page` serialized with `style: deepObject`. Clients then get a single
    `page` argument with `size` and `number`, and the bounds (1-200 for size,
    at least 1 for number) are machine-readable.

    Turn this off if your code generator handles deepObject poorly; the
    original two parameters are then kept, and other fixes that add
    pagination add those two parameters instead."""
    for _path, _method, op, _item in operations(spec):
        params = op.get("parameters")
        if not params:
            continue
        is_page = lambda p: isinstance(p, dict) and p.get("name") in ("page[size]", "page[number]")
        if not any(is_page(p) for p in params):
            continue
        op["parameters"] = [p for p in params if not is_page(p)] + [{"$ref": PAGE_PARAM_REF}]
        ensure_page_component(spec)


# `/api/v1/registration-agents` ignores page[] and always returns every
# agent, so it is deliberately not listed.
UNDOCUMENTED_PAGINATED_ENDPOINTS = [
    "/api/v1/lei-issuers",
    "/api/v1/vlei-issuers",
    "/api/v1/fields",
    "/api/v1/countries",
    "/api/v1/entity-legal-forms",
    "/api/v1/official-organizational-roles",
    "/api/v1/jurisdictions",
    "/api/v1/regions",
    "/api/v1/registration-authorities",
    # Its responses are paginated (15 per page), with page[number] and
    # page[size] in the pagination links.
    "/api/v1/lei-records/{id}/field-modifications",
]


@fix(
    "pagination-other-endpoints",
    category="completeness",
    summary="Add pagination to ten list endpoints where the live API supports it.",
)
def pagination_other_endpoints(spec, ctx):
    """Upstream documents `page[size]` / `page[number]` only on
    `/api/v1/lei-records`, but sending `page[size]=3` to the other list
    endpoints shows that they paginate too. `/api/v1/registration-agents`
    ignores the parameters and is left out."""
    for path in UNDOCUMENTED_PAGINATED_ENDPOINTS:
        add_pagination(spec, spec["paths"][path]["get"], ctx)


# Values of the LEI record fields that take a fixed set of values. They are
# listed in the descriptions; `filter-value-patterns` turns them into
# patterns that also accept the filter operators (`!X`, `X,Y`).
ENTITY_CATEGORIES = [
    "FUND",
    "BRANCH",
    "SOLE_PROPRIETOR",
    "GENERAL",
    "RESIDENT_GOVERNMENT_ENTITY",
    "INTERNATIONAL_ORGANIZATION",
]
# CANCELLED and TRANSFERRED are registration statuses in the LEI data format
# (CDF), but the API rejects them as filter values ("Invalid enum value"),
# so they are not listed.
REGISTRATION_STATUSES = [
    "ISSUED",
    "LAPSED",
    "MERGED",
    "RETIRED",
    "ANNULLED",
    "PENDING_TRANSFER",
    "PENDING_ARCHIVAL",
    "DUPLICATE",
]

LEI_RECORDS_FILTER_SCHEMA = {
    "type": "object",
    "description": (
        "Search conditions. Values accept these operators: exact match `abc`, "
        "negation `!abc`, OR over several values `abc,def`, range `123..456` "
        "(dates as `YYYYMMDD`), and comparisons `>123` / `>=123` / `<123` / `<=123`."
    ),
    "properties": {
        "fulltext": {"type": "string", "description": "Full-text search over all fields of the LEI record."},
        "lei": {
            "type": "string",
            "description": "LEI code; several can be given, separated by commas.",
            "example": "529900W18LQJJN6SJ336",
        },
        "bic": {"type": "string", "description": "SWIFT BIC code."},
        "isin": {"type": "string", "description": "ISIN code."},
        "owns": {"type": "string", "description": "Find the parents of the given LEI."},
        "ownedBy": {"type": "string", "description": "Find the children of the given LEI."},
        "entity.legalName": {"type": "string", "description": "Legal name of the entity."},
        "entity.category": {
            "type": "string",
            "description": "Entity category: " + ", ".join(f"`{v}`" for v in ENTITY_CATEGORIES) + ".",
            "example": "FUND",
        },
        "entity.legalAddress.country": {
            "type": "string",
            "description": "ISO 3166-1 alpha-2 country code of the legal address.",
            "example": "DE",
        },
        "entity.expiration.date": {
            "type": "string",
            "description": "Expiration date of the entity (YYYYMMDD).",
        },
        "registration.status": {
            "type": "string",
            "description": "LEI registration status: "
            + ", ".join(f"`{v}`" for v in REGISTRATION_STATUSES)
            + ".",
            "example": "ISSUED",
        },
    },
    "additionalProperties": {
        "type": "string",
        "description": (
            "Other fields can be filtered too. `/api/v1/fields` lists every field that can be used."
        ),
    },
}


@fix(
    "filter-deep-object",
    category="style",
    summary="Define `filter[...]` of `/api/v1/lei-records` as one `filter` parameter with `style: deepObject`.",
)
def filter_deep_object(spec, ctx):
    """Upstream explains `filter[entity.legalName]=...` and friends only in
    prose, so clients cannot send filters without hand-written code. This
    defines them as an object parameter `filter` with the documented fields
    as properties."""
    components(spec, "schemas")["LeiRecordsFilter"] = copy.deepcopy(LEI_RECORDS_FILTER_SCHEMA)
    op = spec["paths"]["/api/v1/lei-records"]["get"]
    op.setdefault("parameters", []).insert(
        0,
        {
            "name": "filter",
            "in": "query",
            "style": "deepObject",
            "explode": True,
            "description": "Filter conditions for LEI records.",
            "schema": {"$ref": "#/components/schemas/LeiRecordsFilter"},
        },
    )


# Verified one by one on the live API. Endpoints that are not listed either
# reject `filter` or, worse, silently ignore it and return everything
# (vlei-issuers, registration-authorities, entity-legal-forms, regions).
# Only keys that actually change the result are listed.
OTHER_FILTERS = {
    "/api/v1/official-organizational-roles": {
        "description": "Filter conditions for Official Organizational Role (OOR) codes.",
        "properties": {
            "name": {"type": "string", "description": "Role name (for example manager, director)."},
            "countryCode": {
                "type": "string",
                "description": "ISO 3166-1 alpha-2 country code.",
                "example": "US",
            },
        },
    },
    "/api/v1/fields": {
        "description": "Filter conditions for field definitions.",
        "properties": {
            "data_type": {
                "type": "string",
                "description": "Data type of the field.",
                "enum": ["STRING", "ENUM", "DATE", "RESOURCE"],
            },
        },
    },
    "/api/v1/countries": {
        "description": "Filter conditions for countries. Only `name` works, not `code`.",
        "properties": {
            "name": {"type": "string", "description": "Country name in English.", "example": "Germany"},
        },
    },
    "/api/v1/jurisdictions": {
        "description": (
            "Filter conditions for jurisdictions. Only `name` works, not `code` "
            "(only country-level jurisdictions have a name; subdivisions usually have `null`)."
        ),
        "properties": {
            "name": {"type": "string", "description": "Jurisdiction name in English.", "example": "Ukraine"},
        },
    },
    "/api/v1/registration-agents": {
        "description": "Filter conditions for registration agents.",
        "properties": {
            "lei": {
                "type": "string",
                "pattern": LEI_PATTERN,
                "description": "The registration agent's own LEI, if it has one.",
            },
        },
    },
}


@fix(
    "filter-other-endpoints",
    category="completeness",
    summary="Add `filter` to five more endpoints where filtering was verified on the live API.",
    requires=["filter-deep-object"],
)
def filter_other_endpoints(spec, ctx):
    """Filtering is not documented outside `/api/v1/lei-records`, but these
    endpoints accept the listed filter keys. Endpoints that silently ignore
    `filter` are deliberately left out."""
    schemas = components(spec, "schemas")
    for path, filter_spec in OTHER_FILTERS.items():
        name = "".join(w.title() for w in path.rsplit("/", 1)[-1].split("-")) + "Filter"
        schemas[name] = {
            "type": "object",
            "description": filter_spec["description"],
            "properties": copy.deepcopy(filter_spec["properties"]),
        }
        op = spec["paths"][path]["get"]
        op.setdefault("parameters", []).insert(
            0,
            {
                "name": "filter",
                "in": "query",
                "style": "deepObject",
                "explode": True,
                "description": filter_spec["description"],
                "schema": {"$ref": f"#/components/schemas/{name}"},
            },
        )


# Endpoints where sorting works, with the fields verified for each.
# Every other endpoint answers "Sort parameter ... is not allowed."
SORT_FIELDS = {
    "/api/v1/countries": ["code", "name"],
    "/api/v1/jurisdictions": ["code", "name"],
}


@fix(
    "sort-params",
    category="completeness",
    summary="Add the `sort` parameter to `/api/v1/lei-records`, `/api/v1/countries` and `/api/v1/jurisdictions`.",
)
def sort_params(spec, ctx):
    """Sorting is described only in prose upstream. It works on these three
    endpoints. A field sorts in ascending order; prefixed with `-` it sorts
    in descending order, as in JSON:API. On countries and jurisdictions the
    accepted values are listed as an enum, both directions included."""
    spec["paths"]["/api/v1/lei-records"]["get"].setdefault("parameters", []).append(
        {
            "name": "sort",
            "in": "query",
            "description": "Field to sort by. Prefix with `-` for descending order (for example `-entity.legalName`).",
            "schema": {"type": "string"},
            "example": "entity.legalName",
        }
    )
    for path, fields in SORT_FIELDS.items():
        spec["paths"][path]["get"].setdefault("parameters", []).append(
            {
                "name": "sort",
                "in": "query",
                "description": "Field to sort by: "
                + " or ".join(f"`{f}`" for f in fields)
                + ". Prefix with `-` for descending order.",
                "schema": {"type": "string", "enum": fields + [f"-{f}" for f in fields]},
                "example": fields[-1],
            }
        )

"""Constraints (enum / pattern / minLength) that let clients validate input."""

from __future__ import annotations

from ..registry import fix
from ._util import LEI_PATTERN

_LEI_ID_PATHS = [
    "/api/v1/lei-records/{id}",
    "/api/v1/lei-records/{id}/direct-parent-relationship",
    "/api/v1/lei-records/{id}/direct-parent-reporting-exception",
    "/api/v1/lei-records/{id}/ultimate-parent-relationship",
    "/api/v1/lei-records/{id}/ultimate-parent-reporting-exception",
    "/api/v1/lei-records/{id}/ultimate-parent",
    "/api/v1/lei-records/{id}/direct-parent",
    "/api/v1/lei-records/{id}/ultimate-child-relationships",
    "/api/v1/lei-records/{id}/direct-child-relationships",
    "/api/v1/lei-records/{id}/ultimate-children",
    "/api/v1/lei-records/{id}/direct-children",
    "/api/v1/lei-records/{id}/lei-issuer",
    "/api/v1/lei-records/{id}/associated-entity",
    "/api/v1/lei-records/{id}/successor-entity",
    "/api/v1/lei-records/{id}/managing-lou",
    "/api/v1/lei-records/{id}/isins",
    "/api/v1/lei-records/{id}/field-modifications",
    "/api/v1/lei-issuers/{id}",
    "/api/v1/lei-issuers/{id}/jurisdictions",
    "/api/v1/vlei-issuers/{id}",
]

ID_PATTERNS = {
    **{path: LEI_PATTERN for path in _LEI_ID_PATHS},
    "/api/v1/fields/{id}": r"^[A-Z][A-Z0-9_]*$",
    "/api/v1/countries/{id}": r"^[A-Z]{2}$",
    "/api/v1/entity-legal-forms/{id}": r"^[A-Z0-9]{4}$",
    "/api/v1/official-organizational-roles/{id}": r"^[A-Z0-9]{4,8}$",
    "/api/v1/jurisdictions/{id}": r"^[A-Z]{2}(-[A-Z0-9]{1,3})?$",
    "/api/v1/regions/{id}": r"^[A-Z]{2}-[A-Z0-9]{1,3}$",
    "/api/v1/registration-authorities/{id}": r"^RA[0-9]{6}$",
    # Not a Registration Authority code: the live API uses IDs such as
    # "5d10d4dc929ab6.72309473" (14 hex digits, a dot, 8 digits).
    "/api/v1/registration-agents/{id}": r"^[0-9a-f]{14}\.[0-9]{8}$",
}

# Upstream's example is an empty string; this is a real ID from the live API.
ID_EXAMPLES = {"/api/v1/registration-agents/{id}": "5d10d4dc929ab6.72309473"}


@fix(
    "id-path-patterns",
    category="validation",
    summary="Add a `pattern` to every `{id}` path parameter (LEI, country code, RA code, ...).",
)
def id_path_patterns(spec, ctx):
    """Each `{id}` is a well-defined code: an ISO 17442 LEI, an ISO 3166 country
    or subdivision code, an ISO 20275 ELF code, an RA code, and so on. The
    patterns let clients reject malformed IDs before sending a request. The
    registration agent ID format was taken from live responses."""
    for path, item in spec["paths"].items():
        pattern = ID_PATTERNS.get(path)
        if not pattern:
            continue
        params = item.get("parameters") or item.get("get", {}).get("parameters") or []
        for param in params:
            if isinstance(param, dict) and param.get("name") == "id" and param.get("in") == "path":
                schema = param.setdefault("schema", {})
                schema["type"] = "string"
                schema["pattern"] = pattern
                example = ID_EXAMPLES.get(path)
                if example and not param.get("example"):
                    param["example"] = example


@fix(
    "export-format-enum",
    category="validation",
    summary="Restrict the export `format` path parameter to `csv`, `xlsx`, `json` and `xml`.",
    requires=["export-path-typo"],
)
def export_format_enum(spec, ctx):
    """The export endpoint accepts only these four formats."""
    item = spec["paths"]["/export/v1/lei-records.{format}"]
    for param in item["get"].get("parameters", []) or item.get("parameters", []):
        if isinstance(param, dict) and param.get("name") == "format":
            param["schema"] = {"type": "string", "enum": ["csv", "xlsx", "json", "xml"]}
            param["example"] = "json"


COMPLETION_FIELDS = {
    "/api/v1/fuzzycompletions": ["entity.legalName", "fulltext", "owns", "ownedBy"],
    "/api/v1/autocompletions": ["fulltext", "owns", "ownedBy"],
}


@fix(
    "completion-params",
    category="validation",
    summary="Make `field` and `q` of the completion endpoints required, with an enum for `field`.",
)
def completion_params(spec, ctx):
    """Both completion endpoints return 400 when `field` or `q` is missing, and
    accept only the listed fields."""
    for path, enum in COMPLETION_FIELDS.items():
        for param in spec["paths"][path]["get"].get("parameters", []):
            if not isinstance(param, dict):
                continue
            param["required"] = True
            schema = param.setdefault("schema", {})
            if param.get("name") == "field":
                schema["type"] = "string"
                schema.setdefault("enum", enum)
            elif param.get("name") == "q":
                schema["type"] = "string"
                schema["minLength"] = 1


def operator_pattern(values: list[str]) -> str:
    """A pattern for a filter value made of known values with the filter
    operators: `A`, `!A`, `A,B` (any of) and `!A,B` (none of)."""
    one = "(" + "|".join(values) + ")"
    return f"^!?{one}(,{one})*$"


@fix(
    "filter-value-patterns",
    category="validation",
    summary="Check `filter[entity.category]` and `filter[registration.status]` values, operators included.",
    requires=["filter-deep-object"],
)
def filter_value_patterns(spec, ctx):
    """`entity.category` and `registration.status` take a fixed set of
    values, but a filter value can also carry operators: `!LAPSED` (not),
    `ISSUED,LAPSED` (any of) and `!ISSUED,LAPSED` (none of). An `enum` would
    reject those valid requests, so the values are checked with a `pattern`
    such as `^!?(ISSUED|LAPSED|...)(,(ISSUED|LAPSED|...))*$` instead. The
    live contract tests send each operator and check the results."""
    from .parameters import ENTITY_CATEGORIES, REGISTRATION_STATUSES

    props = spec["components"]["schemas"]["LeiRecordsFilter"]["properties"]
    props["entity.category"]["pattern"] = operator_pattern(ENTITY_CATEGORIES)
    props["registration.status"]["pattern"] = operator_pattern(REGISTRATION_STATUSES)

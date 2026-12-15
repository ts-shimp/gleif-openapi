"""Helpers shared by several fixes."""

from __future__ import annotations

import copy
from collections.abc import Callable, Iterator

LEI_PATTERN = r"^[A-Z0-9]{18}[0-9]{2}$"
HTTP_METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")


def operations(spec: dict) -> Iterator[tuple[str, str, dict, dict]]:
    """Yield ``(path, method, operation, path_item)`` for every operation."""
    for path, item in spec["paths"].items():
        for method in HTTP_METHODS:
            op = item.get(method)
            if isinstance(op, dict):
                yield path, method, op, item


def walk_object_schemas(node, callback: Callable[[dict], None]) -> None:
    """Call ``callback`` for every ``type: object`` schema with ``properties``."""
    if isinstance(node, dict):
        props = node.get("properties")
        if node.get("type") == "object" and isinstance(props, dict):
            callback(node)
        for value in node.values():
            walk_object_schemas(value, callback)
    elif isinstance(node, list):
        for value in node:
            walk_object_schemas(value, callback)


def add_missing_properties(spec: dict, signature: set[str], additions: dict) -> None:
    """Add ``additions`` to every object schema under ``paths`` whose
    properties include all keys in ``signature``. Existing keys are kept."""

    def callback(schema: dict) -> None:
        props = schema["properties"]
        if signature.issubset(props.keys()):
            for key, value in additions.items():
                props.setdefault(key, copy.deepcopy(value))

    walk_object_schemas(spec["paths"], callback)


def components(spec: dict, section: str) -> dict:
    return spec.setdefault("components", {}).setdefault(section, {})


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------
# Several fixes add pagination to an endpoint. The way pagination is written
# depends on whether the ``page-deep-object`` fix is enabled, so they all go
# through this helper.
PAGE_PARAM_REF = "#/components/parameters/PageParam"

PAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 200,
            "default": 15,
            "description": "Number of items per page. Must be between 1 and 200.",
        },
        "number": {
            "type": "integer",
            "minimum": 1,
            "default": 1,
            "description": "Page number to return (1-based).",
        },
    },
    "additionalProperties": False,
}


def ensure_page_component(spec: dict) -> None:
    components(spec, "parameters").setdefault(
        "PageParam",
        {
            "name": "page",
            "in": "query",
            "style": "deepObject",
            "explode": True,
            "description": "Pagination of the result set.",
            "schema": copy.deepcopy(PAGE_SCHEMA),
        },
    )


def is_page_param(p) -> bool:
    if not isinstance(p, dict):
        return False
    if p.get("$ref") == PAGE_PARAM_REF:
        return True
    return p.get("name") in ("page", "page[size]", "page[number]")


def _classic_page_params(ctx) -> list[dict]:
    """The ``page[size]`` / ``page[number]`` parameters as upstream writes them
    for ``/api/v1/lei-records``, without the endpoint-specific examples."""
    op = ctx.original["paths"]["/api/v1/lei-records"]["get"]
    result = []
    for p in op.get("parameters", []):
        if isinstance(p, dict) and p.get("name") in ("page[size]", "page[number]"):
            p = copy.deepcopy(p)
            p.pop("example", None)
            p["description"] = p["description"].replace("LEI Records", "items")
            result.append(p)
    return result


def add_pagination(spec: dict, op: dict, ctx) -> None:
    """Add pagination parameters to ``op`` unless it already has them."""
    params = op.setdefault("parameters", [])
    if any(is_page_param(p) for p in params):
        return
    if ctx.is_enabled("page-deep-object"):
        ensure_page_component(spec)
        params.append({"$ref": PAGE_PARAM_REF})
    else:
        params.extend(_classic_page_params(ctx))


# ---------------------------------------------------------------------------
# Schema union
# ---------------------------------------------------------------------------
def merge_schemas(a: dict, b: dict) -> dict:
    """Return a schema that accepts what either ``a`` or ``b`` describes.

    Upstream derives schemas from examples, so the same object is described
    differently in different places: a field missing in one, typed in one
    and only ``nullable`` (because its example was null) in another. The
    union keeps every property, is nullable if either side is, and keeps a
    property required only if both sides require it.
    """
    if "$ref" in a or "$ref" in b:
        return copy.deepcopy(a)
    result = copy.deepcopy(a)
    for key, value in b.items():
        if key not in result:
            result[key] = copy.deepcopy(value)
    if a.get("nullable") or b.get("nullable"):
        result["nullable"] = True
    if isinstance(a.get("properties"), dict) or isinstance(b.get("properties"), dict):
        props = dict(copy.deepcopy(a.get("properties") or {}))
        for name, schema in (b.get("properties") or {}).items():
            props[name] = merge_schemas(props[name], schema) if name in props else copy.deepcopy(schema)
        result["properties"] = props
    if isinstance(a.get("items"), dict) and isinstance(b.get("items"), dict):
        result["items"] = merge_schemas(a["items"], b["items"])
    if "required" in a or "required" in b:
        required = [r for r in a.get("required", []) if r in b.get("required", [])]
        if required:
            result["required"] = required
        else:
            result.pop("required", None)
    return result


def collect_object_schemas(node, predicate) -> list[dict]:
    """All object schemas under ``node`` for which ``predicate(properties)`` is true."""
    found: list[dict] = []

    def callback(schema: dict) -> None:
        if predicate(schema["properties"]):
            found.append(schema)

    walk_object_schemas(node, callback)
    return found


def unify(node, predicate) -> dict | None:
    """Replace every object schema matching ``predicate`` with the union of all of them."""
    schemas = collect_object_schemas(node, predicate)
    if not schemas:
        return None
    union = schemas[0]
    for schema in schemas[1:]:
        union = merge_schemas(union, schema)
    union = copy.deepcopy(union)
    for schema in schemas:
        schema.clear()
        schema.update(copy.deepcopy(union))
    return union


def success_schema(spec: dict, path: str) -> dict | None:
    """The JSON:API body schema of ``GET path``'s 200 response, if inline."""
    op = spec["paths"].get(path, {}).get("get") or {}
    resp = (op.get("responses") or {}).get("200") or {}
    schema = ((resp.get("content") or {}).get("application/vnd.api+json") or {}).get("schema")
    return schema if isinstance(schema, dict) and "$ref" not in schema else None


def resource_part(spec: dict, path: str, part: str) -> dict | None:
    """``data.attributes`` (or another member of the resource object) of the
    200 response of ``GET path``, for single and list responses alike."""
    body = success_schema(spec, path)
    data = ((body or {}).get("properties") or {}).get("data")
    if not isinstance(data, dict):
        return None
    if data.get("type") == "array":
        data = data.get("items") or {}
    member = (data.get("properties") or {}).get(part)
    return member if isinstance(member, dict) and "$ref" not in member else None

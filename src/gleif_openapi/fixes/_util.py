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


def _is_page_param(p) -> bool:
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
    if any(_is_page_param(p) for p in params):
        return
    if ctx.is_enabled("page-deep-object"):
        ensure_page_component(spec)
        params.append({"$ref": PAGE_PARAM_REF})
    else:
        params.extend(_classic_page_params(ctx))

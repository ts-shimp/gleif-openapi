"""Fixes for obvious errors in the upstream specification."""

from __future__ import annotations

import copy

from ..registry import fix
from ._util import LEI_PATTERN, add_pagination, operations

EXPORT_PATH = "/export/v1/lei-records.{format}"


@fix(
    "export-path-typo",
    category="correctness",
    summary="Fix the export path `/export/v1/lei-records./{format}` to `/export/v1/lei-records.{format}`.",
)
def export_path_typo(spec, ctx):
    """Upstream writes the export path with a stray `/` after the dot. The live
    API only answers on `/export/v1/lei-records.{format}` (for example
    `/export/v1/lei-records.csv`)."""
    paths = spec["paths"]
    old = "/export/v1/lei-records./{format}"
    if old in paths:
        paths[EXPORT_PATH] = paths.pop(old)


@fix(
    "default-response-to-200",
    category="correctness",
    summary="Use `200` instead of `default` for responses whose description says HTTP 200.",
)
def default_response_to_200(spec, ctx):
    """Several operations put their success response under `default`, although
    the description says "Successful Request with HTTP Response Code 200".
    `default` means "any status code not listed", so code generators treat
    these operations as having no success response."""
    for _path, _method, op, _item in operations(spec):
        responses = op.get("responses")
        if not responses or "default" not in responses:
            continue
        resp = responses["default"]
        if "200" in (resp.get("description") or ""):
            resp["description"] = "Successful Request"
            responses["200"] = resp
            del responses["default"]


ISINS_RESPONSE = {
    "200": {
        "description": "The ISINs (International Securities Identification Numbers) "
        "reported as associated with this LEI Record.",
        "content": {
            "application/vnd.api+json": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "meta": {
                            "type": "object",
                            "properties": {
                                "pagination": {
                                    "type": "object",
                                    "properties": {
                                        "currentPage": {"type": "integer"},
                                        "perPage": {"type": "integer"},
                                        "from": {"type": "integer"},
                                        "to": {"type": "integer"},
                                        "total": {"type": "integer"},
                                        "lastPage": {"type": "integer"},
                                    },
                                }
                            },
                        },
                        "links": {
                            "type": "object",
                            "properties": {
                                "first": {"type": "string"},
                                "prev": {"type": "string"},
                                "next": {"type": "string"},
                                "last": {"type": "string"},
                            },
                        },
                        "data": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "type": {"type": "string", "enum": ["isins"]},
                                    "id": {
                                        "type": "string",
                                        "format": "uuid",
                                        "description": "Unique ID of the ISIN-LEI mapping, assigned by GLEIF.",
                                    },
                                    "attributes": {
                                        "type": "object",
                                        "properties": {
                                            "lei": {"type": "string", "pattern": LEI_PATTERN},
                                            "isin": {
                                                "type": "string",
                                                "pattern": r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$",
                                                "description": "ISO 6166 ISIN code.",
                                            },
                                        },
                                        "required": ["lei", "isin"],
                                    },
                                },
                                "required": ["type", "id", "attributes"],
                            },
                        },
                    },
                    "required": ["data"],
                },
                "example": {
                    "meta": {
                        "pagination": {
                            "currentPage": 1,
                            "perPage": 15,
                            "from": 1,
                            "to": 15,
                            "total": 15,
                            "lastPage": 1,
                        }
                    },
                    "links": {
                        "first": "https://api.gleif.org/api/v1/lei-records/529900W18LQJJN6SJ336/isins?page%5Bnumber%5D=1&page%5Bsize%5D=15"
                    },
                    "data": [
                        {
                            "type": "isins",
                            "id": "3a5f8085-7f84-49fb-9d2d-065339e37905",
                            "attributes": {
                                "lei": "529900W18LQJJN6SJ336",
                                "isin": "DE000FG1GQD1",
                            },
                        }
                    ],
                },
            }
        },
    }
}


@fix(
    "isins-response",
    category="correctness",
    summary="Define the empty `responses` of `GET /api/v1/lei-records/{id}/isins`.",
)
def isins_response(spec, ctx):
    """Upstream leaves `responses` empty (`{}`), which is invalid OpenAPI. The
    response shape was taken from the live API. The endpoint is paginated, as
    upstream's prose says, so pagination parameters are added too."""
    op = spec["paths"]["/api/v1/lei-records/{id}/isins"]["get"]
    if op.get("responses"):
        return
    op["responses"] = copy.deepcopy(ISINS_RESPONSE)
    add_pagination(spec, op, ctx)


VND_API_PATHS = [
    "/api/v1/vlei-issuers",
    "/api/v1/vlei-issuers/{id}",
    "/api/v1/official-organizational-roles",
    "/api/v1/official-organizational-roles/{id}",
]


@fix(
    "vnd-api-content-type",
    category="correctness",
    summary="Declare `application/vnd.api+json`, which the server actually returns, instead of `application/json`.",
)
def vnd_api_content_type(spec, ctx):
    """The vLEI issuer and official organizational role endpoints are declared
    as `application/json`, but the live API returns the JSON:API media type
    `application/vnd.api+json`, like every other endpoint."""
    for path in VND_API_PATHS:
        op = spec["paths"][path]["get"]
        for resp in op.get("responses", {}).values():
            content = resp.get("content")
            if content and "application/json" in content and "application/vnd.api+json" not in content:
                content["application/vnd.api+json"] = content.pop("application/json")


@fix(
    "export-content-types",
    category="correctness",
    summary="Describe the content types returned by the export endpoint.",
    requires=["export-path-typo"],
)
def export_content_types(spec, ctx):
    """The export endpoint's success response has no `content`. The returned
    media type depends on the `format` path parameter."""
    op = spec["paths"][EXPORT_PATH]["get"]
    resp = op["responses"].get("200")
    if resp is not None and "content" not in resp:
        resp["description"] = (
            "LEI records exported in the requested format. "
            "The Content-Type depends on the `format` path parameter."
        )
        binary = {"schema": {"type": "string", "format": "binary"}}
        resp["content"] = {
            "text/csv": copy.deepcopy(binary),
            "application/xml": copy.deepcopy(binary),
            "application/vnd.gleif-gc.v1+json": copy.deepcopy(binary),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": copy.deepcopy(binary),
        }


BOGUS_FORMATS = {"color", "style", "utc-millisec"}


@fix(
    "bogus-formats",
    category="correctness",
    summary="Remove the formats `utc-millisec`, `color` and `style` that upstream put on ordinary strings.",
)
def bogus_formats(spec, ctx):
    """Upstream's schemas were inferred from example values, and the tool that
    did it guessed formats from what the strings looked like: postal codes
    and registration numbers became `utc-millisec` (a timestamp), others
    `color` or `style`. These are wrong and make validators and code
    generators misread the fields."""

    def visit(node):
        if isinstance(node, dict):
            if node.get("format") in BOGUS_FORMATS:
                del node["format"]
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    visit(spec["paths"])

"""Move duplicated definitions into `components` and reference them with `$ref`."""

from __future__ import annotations

import json
import re

from ..registry import fix
from ._util import components


def _id_param_name(path: str) -> str:
    """`/api/v1/lei-issuers/{id}/jurisdictions` -> `LeiIssuerId`."""
    segments = [
        s for s in path.split("/") if s and s not in ("api", "v1", "export") and not s.startswith("{")
    ]
    resource = segments[0] if segments else "resource"
    words = resource.split("-")
    words[-1] = re.sub(r"(ies)$", "y", words[-1]) if words[-1].endswith("ies") else words[-1].rstrip("s")
    return "".join(w.title() for w in words) + "Id"


@fix(
    "shared-id-parameters",
    category="structure",
    summary="Define the `{id}` path parameter once per resource in `components/parameters`.",
)
def shared_id_parameters(spec, ctx):
    """Upstream repeats the `id` path parameter on every path. There is now
    one parameter per resource (`LeiRecordId`, `LeiIssuerId`, `CountryId`,
    ...), defined once in `components/parameters` and referenced with `$ref`.
    It takes its description and example from the first path that uses it,
    normally `/api/v1/<resource>/{id}`.

    Upstream gives sub-resource paths such as
    `/api/v1/lei-records/{id}/direct-parent` their own example, an LEI that
    has such a parent. A `$ref` cannot carry a different example per path,
    so those examples are lost; disable this fix to keep them."""
    parameters = components(spec, "parameters")
    key_to_name: dict[str, str] = {}
    for path, item in spec["paths"].items():
        params = item.get("parameters")
        if not params:
            continue
        for i, param in enumerate(params):
            if not (isinstance(param, dict) and param.get("name") == "id" and param.get("in") == "path"):
                continue
            base = _id_param_name(path)
            key = base + _canon(param.get("schema") or {})
            if key not in key_to_name:
                name, n = base, 2
                while name in parameters:
                    name, n = f"{base}{n}", n + 1
                key_to_name[key] = name
                parameters[name] = {**param, "required": True}
            params[i] = {"$ref": f"#/components/parameters/{key_to_name[key]}"}


# ---------------------------------------------------------------------------
# Schema deduplication
# ---------------------------------------------------------------------------
def _canon(node) -> str:
    return json.dumps(node, sort_keys=True, ensure_ascii=False)


def _worth_dedup(node: dict) -> bool:
    """Only schemas with some substance get their own component."""
    props = node.get("properties")
    if isinstance(props, dict) and len(props) >= 2:
        return True
    if isinstance(node.get("enum"), list) and len(node["enum"]) >= 3:
        return True
    return any(isinstance(node.get(c), list) and len(node[c]) >= 2 for c in ("allOf", "oneOf", "anyOf"))


NAME_OVERRIDES = {
    ("currentPage", "perPage", "from", "to", "total", "lastPage"): "PaginationMeta",
    ("first", "prev", "next", "last"): "PaginationLinks",
    ("addressLines", "city", "region", "country", "postalCode"): "Address",
    ("name", "language"): "LocalizedName",
    ("id", "other"): "AuthorityReference",
}


def _pascal(text: str | None) -> str:
    base = re.sub(r"[^0-9A-Za-z]", " ", (text or "Schema").strip()).title().replace(" ", "")
    return base or "Schema"


def _guess_name(node: dict, hint: str | None, used_names: set[str]) -> str:
    base = None
    props = node.get("properties")
    if isinstance(props, dict):
        for signature, name in NAME_OVERRIDES.items():
            if set(signature).issubset(props.keys()):
                base = name
                break
    if base is None:
        base = _pascal(hint)
    base = base[0].upper() + base[1:]
    name, n = base, 2
    while name in used_names:
        name, n = f"{base}{n}", n + 1
    return name


def _count_schemas(node, in_schema: bool, counts: dict[str, int]) -> None:
    if isinstance(node, dict):
        if in_schema and "$ref" not in node:
            key = _canon(node)
            counts[key] = counts.get(key, 0) + 1
        for k, v in node.items():
            _count_schemas(v, in_schema or k == "schema", counts)
    elif isinstance(node, list):
        for v in node:
            _count_schemas(v, in_schema, counts)


class _Extractor:
    """One pass of moving duplicated schemas into components."""

    def __init__(self, schemas: dict, used_names: set[str], duplicates: set[str]):
        self.schemas = schemas
        self.used_names = used_names
        self.duplicates = duplicates
        self.created: dict[str, str] = {}

    def replace(self, node, in_schema: bool, hint: str | None = None):
        if isinstance(node, dict):
            if in_schema and "$ref" not in node:
                key = _canon(node)
                if key in self.duplicates and _worth_dedup(node):
                    if key not in self.created:
                        name = _guess_name(node, hint, self.used_names)
                        self.used_names.add(name)
                        self.created[key] = name
                        self.schemas[name] = {k: self.replace(v, True, k) for k, v in node.items()}
                    return {"$ref": f"#/components/schemas/{self.created[key]}"}
            result = {}
            for k, v in node.items():
                if k == "schema":
                    result[k] = self.replace(v, True, None)
                elif in_schema:
                    result[k] = self.replace(v, True, k)
                else:
                    result[k] = self.replace(v, False, None)
            return result
        if isinstance(node, list):
            return [self.replace(v, in_schema, hint) for v in node]
        return node


def _dedupe(spec: dict) -> None:
    schemas = components(spec, "schemas")
    used_names = set(schemas)

    # Repeat until nothing changes: extracting one schema can make its
    # parents identical to each other.
    for _ in range(6):
        counts: dict[str, int] = {}
        _count_schemas(spec["paths"], False, counts)
        _count_schemas(schemas, True, counts)
        duplicates = {h for h, c in counts.items() if c >= 2}
        if not duplicates:
            break

        extractor = _Extractor(schemas, used_names, duplicates)
        spec["paths"] = extractor.replace(spec["paths"], False)
        # Existing components are the canonical copies: only their children
        # are replaced, never the entry itself (which would make it a
        # reference to itself).
        for name in list(schemas):
            node = schemas[name]
            if isinstance(node, dict) and "$ref" not in node:
                schemas[name] = {
                    k: extractor.replace(v, True, None if k == "schema" else k) for k, v in node.items()
                }

    if not schemas:
        del spec["components"]["schemas"]


GENERIC_BASE_WORDS = {
    "Schema",
    "Items",
    "Attributes",
    "Links",
    "Data",
    "Startnode",
    "Registration",
    "Entity",
    "Relationships",
    "Relationship",
    "Associatedentity",
    "Expiration",
}


def _path_slug(path: str) -> str:
    segments = [
        s for s in path.split("/") if s and not s.startswith("{") and s not in ("api", "v1", "export")
    ]
    slug = "".join(s.title().replace("-", "").replace("_", "") for s in "-".join(segments).split("-"))
    return slug or "Resource"


def _contains_ref(node, target: str) -> bool:
    if isinstance(node, dict):
        if node.get("$ref") == target:
            return True
        return any(_contains_ref(v, target) for v in node.values())
    if isinstance(node, list):
        return any(_contains_ref(v, target) for v in node)
    return False


def _rename_generic_schemas(spec: dict) -> None:
    """Give generic names such as `Items3` or `Attributes7` a prefix taken
    from where the schema is first used."""
    schemas = spec["components"]["schemas"]

    def first_usage(name: str):
        target = f"#/components/schemas/{name}"
        for path, item in spec["paths"].items():
            if _contains_ref(item, target):
                return "path", path
        for other, schema in schemas.items():
            if other != name and _contains_ref(schema, target):
                return "schema", other
        return None

    def apply(node, rename):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                old = ref.rsplit("/", 1)[-1]
                if old in rename:
                    node["$ref"] = f"#/components/schemas/{rename[old]}"
            for v in node.values():
                apply(v, rename)
        elif isinstance(node, list):
            for v in node:
                apply(v, rename)

    # Names depend on each other (a schema used only by another schema takes
    # that schema's name), so repeat until stable.
    for _ in range(4):
        rename: dict[str, str] = {}
        used = set(schemas)
        for name in list(schemas):
            base = re.sub(r"\d+$", "", name)
            if base not in GENERIC_BASE_WORDS:
                continue
            usage = first_usage(name)
            if not usage:
                continue
            kind, where = usage
            prefix = _path_slug(where) if kind == "path" else re.sub(r"\d+$", "", where)
            candidate = final = f"{prefix}{base}"
            n = 2
            while final in used and final != name:
                final, n = f"{candidate}{n}", n + 1
            if final != name:
                rename[name] = final
                used.add(final)
        if not rename:
            break
        apply(spec["paths"], rename)
        apply(schemas, rename)
        for old, new in rename.items():
            schemas[new] = schemas.pop(old)


@fix(
    "dedupe-schemas",
    category="structure",
    summary="Move identical inline schemas into `components/schemas` and reference them with `$ref`.",
)
def dedupe_schemas(spec, ctx):
    """Upstream repeats the full LEI record schema, addresses, pagination and
    more inline in every response. Structurally identical schemas are defined
    once, which makes the file much smaller and gives generated clients one
    class per concept instead of dozens of copies. Names come from known
    shapes (`Address`, `PaginationMeta`, ...) or from where the schema is
    used."""
    _dedupe(spec)
    if "schemas" in spec.get("components", {}):
        _rename_generic_schemas(spec)

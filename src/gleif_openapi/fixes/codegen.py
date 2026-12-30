"""Names that code generators use: operationId and tags."""

from __future__ import annotations

import copy
import json

from ..registry import fix
from ._util import components, merge_schemas, operations

# Explicit, so that names stay stable when upstream changes. `list...` returns
# a collection, `get...` one resource.
OPERATION_IDS = {
    "/api/v1/lei-records": "listLeiRecords",
    "/api/v1/lei-records/{id}": "getLeiRecord",
    "/api/v1/lei-records/{id}/direct-parent": "getDirectParent",
    "/api/v1/lei-records/{id}/direct-parent-relationship": "getDirectParentRelationship",
    "/api/v1/lei-records/{id}/direct-parent-reporting-exception": "getDirectParentReportingException",
    "/api/v1/lei-records/{id}/ultimate-parent": "getUltimateParent",
    "/api/v1/lei-records/{id}/ultimate-parent-relationship": "getUltimateParentRelationship",
    "/api/v1/lei-records/{id}/ultimate-parent-reporting-exception": "getUltimateParentReportingException",
    "/api/v1/lei-records/{id}/direct-children": "listDirectChildren",
    "/api/v1/lei-records/{id}/direct-child-relationships": "listDirectChildRelationships",
    "/api/v1/lei-records/{id}/ultimate-children": "listUltimateChildren",
    "/api/v1/lei-records/{id}/ultimate-child-relationships": "listUltimateChildRelationships",
    "/api/v1/lei-records/{id}/lei-issuer": "getLeiRecordIssuer",
    "/api/v1/lei-records/{id}/managing-lou": "getManagingLou",
    "/api/v1/lei-records/{id}/associated-entity": "getAssociatedEntity",
    "/api/v1/lei-records/{id}/successor-entity": "getSuccessorEntity",
    "/api/v1/lei-records/{id}/isins": "listIsins",
    "/api/v1/lei-records/{id}/field-modifications": "listFieldModifications",
    "/api/v1/lei-issuers": "listLeiIssuers",
    "/api/v1/lei-issuers/{id}": "getLeiIssuer",
    "/api/v1/lei-issuers/{id}/jurisdictions": "listLeiIssuerJurisdictions",
    "/api/v1/vlei-issuers": "listVleiIssuers",
    "/api/v1/vlei-issuers/{id}": "getVleiIssuer",
    "/api/v1/fuzzycompletions": "getFuzzyCompletions",
    "/api/v1/autocompletions": "getAutoCompletions",
    "/api/v1/fields": "listFields",
    "/api/v1/fields/{id}": "getField",
    "/api/v1/countries": "listCountries",
    "/api/v1/countries/{id}": "getCountry",
    "/api/v1/entity-legal-forms": "listEntityLegalForms",
    "/api/v1/entity-legal-forms/{id}": "getEntityLegalForm",
    "/api/v1/official-organizational-roles": "listOfficialOrganizationalRoles",
    "/api/v1/official-organizational-roles/{id}": "getOfficialOrganizationalRole",
    "/api/v1/jurisdictions": "listJurisdictions",
    "/api/v1/jurisdictions/{id}": "getJurisdiction",
    "/api/v1/regions": "listRegions",
    "/api/v1/regions/{id}": "getRegion",
    "/api/v1/registration-authorities": "listRegistrationAuthorities",
    "/api/v1/registration-authorities/{id}": "getRegistrationAuthority",
    "/api/v1/registration-agents": "listRegistrationAgents",
    "/api/v1/registration-agents/{id}": "getRegistrationAgent",
    "/export/v1/lei-records.{format}": "exportLeiRecords",
    # The same operation when `export-path-typo` is disabled.
    "/export/v1/lei-records./{format}": "exportLeiRecords",
}


@fix(
    "operation-ids",
    category="codegen",
    summary="Give every operation an `operationId` such as `getLeiRecord` or `listDirectChildren`.",
)
def operation_ids(spec, ctx):
    """Upstream has no `operationId`, so code generators invent method names
    from the path and method (`apiV1LeiRecordsIdDirectChildrenGet` and the
    like), and MCP or LLM tool generators get no usable tool names. The IDs
    are listed explicitly so that they stay stable: `list...` for
    collections, `get...` for single resources."""
    for path, method, op, _item in operations(spec):
        if method == "get" and path in OPERATION_IDS:
            op.setdefault("operationId", OPERATION_IDS[path])


@fix(
    "single-tags",
    category="codegen",
    summary="Keep one tag per operation (its resource) and declare the tags at the top level.",
)
def single_tags(spec, ctx):
    """Upstream gives LEI record operations two or three tags, taken from the
    folders of the Postman collection (for example `lei-records`,
    `Level 2 (Relationship) Information` and `Parents`). Most code
    generators create one API class per tag and put the operation in every
    one of them, so the same method appears in up to three classes. Only
    the first tag, the resource, is kept, and all tags are declared in the
    top-level `tags` list."""
    names: list[str] = []
    for _path, _method, op, _item in operations(spec):
        tags = op.get("tags")
        if tags:
            op["tags"] = tags[:1]
            if tags[0] not in names:
                names.append(tags[0])
    declared = {t.get("name") for t in spec.get("tags") or []}
    spec.setdefault("tags", [])
    spec["tags"].extend({"name": n} for n in names if n not in declared)


# ---------------------------------------------------------------------------
# Schema names
# ---------------------------------------------------------------------------
# Each component schema gets its name from where it is used, not from the name
# `dedupe-schemas` happened to give it. An anchor is `<where>#<trail>`:
#
# - `<where>` is a path (the operation's GET) or the new name of another
#   schema in this table, so names do not depend on automatic names.
# - `<trail>` starts with the response status (`200`) or `query.<parameter>`
#   for paths, then property names joined by `.`; `[]` stands for `items`.
#
# Schemas are renamed parent first, so `LeiRecord#attributes` matches once
# `LeiRecord` has its name. Names follow JSON:API: `<Resource>` for a resource
# object, `<Resource>Attributes` for its attributes, `<Resource>Response` for a
# response with one resource and `<Resource>ListResponse` for a page of them.
SCHEMA_NAMES = {
    # LEI records
    "LeiRecordResponse": "/api/v1/lei-records/{id}#200",
    "LeiRecordListResponse": "/api/v1/lei-records#200",
    "LeiRecord": "LeiRecordResponse#data",
    "LeiRecordAttributes": "LeiRecord#attributes",
    "LeiRecordRelationships": "LeiRecord#relationships",
    "LeiRecordEntity": "LeiRecordAttributes#entity",
    "LeiRecordRegistration": "LeiRecordAttributes#registration",
    "ListMeta": "LeiRecordListResponse#meta",
    "OtherEntityName": "LeiRecordEntity#otherNames[]",
    "RegistrationAuthorityReference": "LeiRecordEntity#registeredAt",
    "LegalFormReference": "LeiRecordEntity#legalForm",
    "RelatedEntity": "LeiRecordEntity#associatedEntity",
    "EntityExpiration": "LeiRecordEntity#expiration",
    "OtherEntityAddress": "LeiRecordEntity#otherAddresses[]",
    "SuccessorEntity": "LeiRecordEntity#successorEntities[]",
    "EntityEventGroup": "LeiRecordEntity#eventGroups[]",
    "EntityEvent": "EntityEventGroup#events[]",
    "EntityEventAffectedField": "EntityEvent#affectedFields[]",
    "OtherValidationAuthority": "LeiRecordRegistration#otherValidationAuthorities[]",
    "OpenSupplyHubReference": "LeiRecordAttributes#openSupplyHub[]",
    "ParentRelationshipLinks": "LeiRecordRelationships#direct-parent.links",
    "ToOneRelationshipLinks": "LeiRecordRelationships#head-office.links",
    "ToManyRelationshipLinks": "LeiRecordRelationships#direct-children.links",
    # Relationship records (level 2 data)
    "RelationshipRecordResponse": "/api/v1/lei-records/{id}/direct-parent-relationship#200",
    "RelationshipRecordListResponse": "/api/v1/lei-records/{id}/direct-child-relationships#200",
    "RelationshipRecord": "RelationshipRecordResponse#data",
    "RelationshipRecordAttributes": "RelationshipRecord#attributes",
    "RelationshipRecordRelationships": "RelationshipRecord#relationships",
    "Relationship": "RelationshipRecordAttributes#relationship",
    "RelationshipPeriod": "Relationship#periods[]",
    "RelationshipRegistration": "RelationshipRecordAttributes#registration",
    "ResourceIdentifier": "Relationship#startNode",
    # Reporting exceptions
    "ReportingExceptionResponse": "/api/v1/lei-records/{id}/direct-parent-reporting-exception#200",
    "ReportingException": "ReportingExceptionResponse#data",
    "ReportingExceptionAttributes": "ReportingException#attributes",
    # Completions
    "LeiRecordRelationship": "/api/v1/autocompletions#200.data[].relationships.lei-records",
    # Other resources
    "LeiIssuer": "/api/v1/lei-issuers/{id}#200.data",
    "LeiIssuerAttributes": "LeiIssuer#attributes",
    "LeiIssuerRelationships": "LeiIssuer#relationships",
    "VleiIssuer": "/api/v1/vlei-issuers/{id}#200.data",
    "VleiIssuerAttributes": "VleiIssuer#attributes",
    "Country": "/api/v1/countries/{id}#200.data",
    "CountryAttributes": "Country#attributes",
    "EntityLegalForm": "/api/v1/entity-legal-forms/{id}#200.data",
    "EntityLegalFormAttributes": "EntityLegalForm#attributes",
    "EntityLegalFormName": "EntityLegalFormAttributes#names[]",
    "OfficialOrganizationalRoleName": (
        "/api/v1/official-organizational-roles/{id}#200.data.attributes.names[]"
    ),
    "Jurisdiction": "/api/v1/jurisdictions/{id}#200.data",
    "JurisdictionAttributes": "Jurisdiction#attributes",
    "Region": "/api/v1/regions/{id}#200.data",
    "RegionAttributes": "Region#attributes",
    "RegionName": "RegionAttributes#names[]",
    "RegistrationAuthority": "/api/v1/registration-authorities/{id}#200.data",
    "RegistrationAuthorityAttributes": "RegistrationAuthority#attributes",
    "RegistrationAuthorityJurisdiction": "RegistrationAuthorityAttributes#jurisdictions[]",
    # Parameters
    "CodeNameSort": "/api/v1/countries#query.sort",
    "LeiRecordFilter": "/api/v1/lei-records#query.filter",
    "CountryFilter": "/api/v1/countries#query.filter",
    "JurisdictionFilter": "/api/v1/jurisdictions#query.filter",
    "FieldDefinitionFilter": "/api/v1/fields#query.filter",
    "OfficialOrganizationalRoleFilter": "/api/v1/official-organizational-roles#query.filter",
    "RegistrationAgentFilter": "/api/v1/registration-agents#query.filter",
}

# Names chosen by other fixes, which this fix leaves as they are.
FIXED_SCHEMA_NAMES = {
    "Error",
    "ErrorResponse",
    "Address",
    "LocalizedName",
    "PaginationMeta",
    "PaginationLinks",
}

SCHEMA_PREFIX = "#/components/schemas/"


def _schema_sites(spec: dict) -> list[tuple[str, dict | list, str | int, dict]]:
    """Every schema in the responses, parameters and components, as
    ``(anchor, parent, key, schema)`` with ``parent[key] is schema``.

    The schemas of components themselves (anchor `<Name>#`) are left out.
    A `$ref` is listed but not followed."""
    sites: list[tuple[str, dict | list, str | int, dict]] = []

    def walk(parent, key, where: str, trail: list[str]) -> None:
        node = parent[key]
        if not isinstance(node, dict):
            return
        if trail:
            sites.append((f"{where}#{'.'.join(trail)}".replace(".[]", "[]"), parent, key, node))
        if "$ref" in node:
            return
        for k, value in node.items():
            if k == "properties" and isinstance(value, dict):
                for prop in value:
                    walk(value, prop, where, [*trail, prop])
            elif k == "items":
                walk(node, k, where, [*trail, "[]"])
            elif k in ("allOf", "oneOf", "anyOf") and isinstance(value, list):
                for i in range(len(value)):
                    walk(value, i, where, [*trail, f"{k}{i}"])
            elif k in ("additionalProperties", "not"):
                walk(node, k, where, [*trail, k])

    parameters = spec.get("components", {}).get("parameters", {})
    for path, method, op, item in operations(spec):
        if method != "get":
            continue
        for param in [*(item.get("parameters") or []), *(op.get("parameters") or [])]:
            ref = param.get("$ref", "") if isinstance(param, dict) else ""
            if ref.startswith("#/components/parameters/"):
                param = parameters.get(ref.rsplit("/", 1)[-1], {})
            if isinstance(param, dict) and "schema" in param:
                walk(param, "schema", path, [param.get("in", ""), param.get("name", "")])
        for status, response in (op.get("responses") or {}).items():
            for media in ((response or {}).get("content") or {}).values():
                if "schema" in media:
                    walk(media, "schema", path, [str(status)])
    schemas = spec.get("components", {}).get("schemas", {})
    for name in schemas:
        walk(schemas, name, name, [])
    return sites


def _schema_anchors(spec: dict) -> dict[str, str]:
    """Map every anchor at which a component schema is referenced to the
    schema's current name."""
    anchors: dict[str, str] = {}
    for anchor, _parent, _key, node in _schema_sites(spec):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith(SCHEMA_PREFIX):
            anchors.setdefault(anchor, ref[len(SCHEMA_PREFIX) :])
    return anchors


def _canon(node) -> str:
    return json.dumps(node, sort_keys=True, ensure_ascii=False)


def _rename_refs(node, rename: dict[str, str]) -> None:
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith(SCHEMA_PREFIX) and ref[len(SCHEMA_PREFIX) :] in rename:
            node["$ref"] = SCHEMA_PREFIX + rename[ref[len(SCHEMA_PREFIX) :]]
        for value in node.values():
            _rename_refs(value, rename)
    elif isinstance(node, list):
        for value in node:
            _rename_refs(value, rename)


@fix(
    "schema-names",
    category="codegen",
    summary="Give component schemas names that say what they are, such as `LeiRecord` or `CountryAttributes`.",
    requires=["dedupe-schemas"],
)
def schema_names(spec, ctx):
    """`dedupe-schemas` names the schemas it creates automatically, after the
    key or path where they first appear, and adds a number when a name is
    taken: `LeiRecordsSchema2`, `SchemaData`, `ItemsAttributes4`. Code
    generators turn these into class names, and the numbers can change when
    upstream adds a schema. Each schema is now named after what it is
    (`LeiRecordListResponse`, `LeiRecord`, `EntityLegalFormAttributes`),
    looked up from where it is used, so the names stay the same as long as
    the API's structure does. A schema this table does not know keeps its
    automatic name."""
    schemas = spec.get("components", {}).get("schemas")
    if not schemas:
        return
    for _ in range(len(SCHEMA_NAMES)):
        anchors = _schema_anchors(spec)
        rename: dict[str, str] = {}
        for new, anchor in SCHEMA_NAMES.items():
            old = anchors.get(anchor)
            if old and old != new and old not in rename and new not in rename.values():
                rename[old] = new
        # A target name may still belong to another schema that is not being
        # renamed away in this pass; leave that rename for a later pass.
        staying = set(schemas) - set(rename)
        rename = {old: new for old, new in rename.items() if new not in staying}
        if not rename:
            break
        _rename_refs(spec["paths"], rename)
        _rename_refs(schemas, rename)
        renamed = {rename.get(name, name): schema for name, schema in schemas.items()}
        schemas.clear()
        schemas.update(renamed)


# Objects and enums that are still written inline after `dedupe-schemas`,
# with the anchors where they appear (same notation as `SCHEMA_NAMES`). Each
# becomes a component; where a name has several anchors, the schemas there
# are merged into one that accepts all of them. Any other inline schema that
# is identical to the new component is replaced by a `$ref` to it as well, so
# one anchor covers, for example, all twenty `{links: {related}}` objects.
#
# Entries run in order, so a parent comes before the anchors that use its
# name.
INLINE_SCHEMA_NAMES: dict[str, str | list[str]] = {
    # Shared JSON:API building blocks
    "PageQuery": "/api/v1/lei-records#query.page",
    "ErrorSource": "Error#source",
    "SelfLinks": "LeiRecord#links",
    "RelatedRelationship": "LeiRecordRelationships#managing-lou",
    "RelatedLinks": "RelatedRelationship#links",
    "ParentRelationship": "LeiRecordRelationships#direct-parent",
    "ToOneRelationship": "LeiRecordRelationships#head-office",
    "ToManyRelationship": "LeiRecordRelationships#direct-children",
    "GoldenCopyMeta": "LeiRecordResponse#meta",
    "GoldenCopy": "GoldenCopyMeta#goldenCopy",
    "PageMeta": "/api/v1/countries#200.meta",
    # Enums
    "FieldDataType": "FieldDefinitionFilter#data_type",
    "AutocompletionField": "/api/v1/autocompletions#query.field",
    "FuzzyCompletionField": "/api/v1/fuzzycompletions#query.field",
    "ExportFormat": "/export/v1/lei-records.{format}#path.format",
    # Parts of LEI and relationship records
    "ValidationAuthorityReference": "OtherValidationAuthority#validatedAt",
    "RelationshipExtension": "RelationshipRecordAttributes#extension",
    "ReportingExceptionRelationships": "ReportingException#relationships",
    # Sub-resources of LEI records
    "LeiRecordIssuerResponse": "/api/v1/lei-records/{id}/lei-issuer#200",
    "LeiRecordIssuer": "LeiRecordIssuerResponse#data",
    "LeiRecordIssuerAttributes": "LeiRecordIssuer#attributes",
    "IsinListResponse": "/api/v1/lei-records/{id}/isins#200",
    "Isin": "IsinListResponse#data[]",
    "IsinAttributes": "Isin#attributes",
    "IsinResourceType": "Isin#type",
    "FieldModificationListResponse": "/api/v1/lei-records/{id}/field-modifications#200",
    "FieldModification": "FieldModificationListResponse#data[]",
    "FieldModificationAttributes": "FieldModification#attributes",
    "FieldModificationContext": "FieldModificationAttributes#context",
    # Completions
    "AutocompletionListResponse": "/api/v1/autocompletions#200",
    "Autocompletion": "AutocompletionListResponse#data[]",
    "AutocompletionAttributes": "Autocompletion#attributes",
    "CompletionRelationships": "Autocompletion#relationships",
    "FuzzyCompletionListResponse": "/api/v1/fuzzycompletions#200",
    "FuzzyCompletion": "FuzzyCompletionListResponse#data[]",
    "FuzzyCompletionAttributes": "FuzzyCompletion#attributes",
    # Other resources: list and single responses
    "LeiIssuerListResponse": "/api/v1/lei-issuers#200",
    "LeiIssuerResponse": "/api/v1/lei-issuers/{id}#200",
    "LeiIssuerJurisdictionListResponse": "/api/v1/lei-issuers/{id}/jurisdictions#200",
    "LeiIssuerJurisdiction": "LeiIssuerJurisdictionListResponse#data[]",
    "LeiIssuerJurisdictionAttributes": "LeiIssuerJurisdiction#attributes",
    "VleiIssuerListResponse": "/api/v1/vlei-issuers#200",
    "VleiIssuerResponse": "/api/v1/vlei-issuers/{id}#200",
    "FieldDefinitionListResponse": "/api/v1/fields#200",
    "FieldDefinitionResponse": "/api/v1/fields/{id}#200",
    "FieldDefinition": ["FieldDefinitionResponse#data", "FieldDefinitionListResponse#data[]"],
    "FieldDefinitionAttributes": "FieldDefinition#attributes",
    "CountryListResponse": "/api/v1/countries#200",
    "CountryResponse": "/api/v1/countries/{id}#200",
    "EntityLegalFormListResponse": "/api/v1/entity-legal-forms#200",
    "EntityLegalFormResponse": "/api/v1/entity-legal-forms/{id}#200",
    "OfficialOrganizationalRoleListResponse": "/api/v1/official-organizational-roles#200",
    "OfficialOrganizationalRoleResponse": "/api/v1/official-organizational-roles/{id}#200",
    "OfficialOrganizationalRole": [
        "OfficialOrganizationalRoleResponse#data",
        "OfficialOrganizationalRoleListResponse#data[]",
    ],
    "OfficialOrganizationalRoleAttributes": "OfficialOrganizationalRole#attributes",
    "JurisdictionListResponse": "/api/v1/jurisdictions#200",
    "JurisdictionResponse": "/api/v1/jurisdictions/{id}#200",
    "RegionListResponse": "/api/v1/regions#200",
    "RegionResponse": "/api/v1/regions/{id}#200",
    "RegistrationAuthorityListResponse": "/api/v1/registration-authorities#200",
    "RegistrationAuthorityResponse": "/api/v1/registration-authorities/{id}#200",
    "RegistrationAgentListResponse": "/api/v1/registration-agents#200",
    "RegistrationAgentResponse": "/api/v1/registration-agents/{id}#200",
    "RegistrationAgent": [
        "RegistrationAgentResponse#data",
        "RegistrationAgentListResponse#data[]",
    ],
    "RegistrationAgentAttributes": "RegistrationAgent#attributes",
}


# Inline schemas that differ from an existing component only in their
# documentation or `format`, and are replaced by it: upstream gives the
# `fundJurisdictions` relationship its own description, and the pagination
# links of one endpoint `format: uri`.
INLINE_SCHEMA_ALIASES = {
    "LeiIssuerRelationships#fundJurisdictions": "RelatedRelationship",
    "LeiIssuerJurisdictionListResponse#links": "PaginationLinks",
}


def needs_name(schema) -> bool:
    """Whether a code generator makes a class of this inline schema: an
    object with properties, or an enum."""
    if not isinstance(schema, dict) or "$ref" in schema:
        return False
    return bool(schema.get("properties")) or bool(schema.get("enum"))


@fix(
    "inline-schema-names",
    category="codegen",
    summary="Move the remaining inline objects and enums into named components, such as `CountryResponse`.",
    requires=["schema-names"],
)
def inline_schema_names(spec, ctx):
    """After `dedupe-schemas` and `schema-names`, the response bodies of most
    endpoints and small objects such as `links`, `meta` and each
    relationship are still written inline. Code generators name those after
    the property (`Links`, `Meta`, `LeiIssuer`), and when two have the same
    property name they add a number (`Links9`, `Meta1`), or the inline one
    takes the name of a real resource (`LeiIssuer` for the `lei-issuer`
    relationship, pushing the resource to `LeiIssuer1`). Each of them is now
    a named component (`CountryResponse`, `SelfLinks`, `RelatedRelationship`,
    `GoldenCopyMeta`, ...).

    Where upstream describes the same resource differently in its list and
    single responses (a field only `nullable` in one of them, or missing in
    one), the component is the union of both, so it accepts either. Two
    inline schemas that differ from an existing component only in a
    description or `format: uri` are replaced by it (see
    `INLINE_SCHEMA_ALIASES`)."""
    schemas = components(spec, "schemas")
    for name, anchors in INLINE_SCHEMA_NAMES.items():
        anchors = [anchors] if isinstance(anchors, str) else anchors
        sites = {anchor: (parent, key) for anchor, parent, key, _node in _schema_sites(spec)}
        found = [sites[a] for a in anchors if a in sites and needs_name(sites[a][0][sites[a][1]])]
        if not found or name in schemas:
            continue
        schema = found[0][0][found[0][1]]
        for parent, key in found[1:]:
            schema = merge_schemas(schema, parent[key])
        schema = copy.deepcopy(schema)
        canon = _canon(schema)
        ref = {"$ref": SCHEMA_PREFIX + name}
        for parent, key in found:
            parent[key] = dict(ref)
        for _anchor, parent, key, node in _schema_sites(spec):
            if "$ref" not in node and _canon(node) == canon:
                parent[key] = dict(ref)
        schemas[name] = schema
    for anchor, name in INLINE_SCHEMA_ALIASES.items():
        for site_anchor, parent, key, node in _schema_sites(spec):
            if site_anchor == anchor and name in schemas and needs_name(node):
                parent[key] = {"$ref": SCHEMA_PREFIX + name}

"""Names that code generators use: operationId and tags."""

from __future__ import annotations

from ..registry import fix
from ._util import operations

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
    "SuccessorEntity": "LeiRecordEntity#successorEntities[]",
    "EntityEventGroup": "LeiRecordEntity#eventGroups[]",
    "EntityEvent": "EntityEventGroup#events[]",
    "EntityEventAffectedField": "EntityEvent#affectedFields[]",
    "OtherValidationAuthority": "LeiRecordRegistration#otherValidationAuthorities[]",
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
    "FieldFilter": "/api/v1/fields#query.filter",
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


def _schema_anchors(spec: dict) -> dict[str, str]:
    """Map every anchor at which a component schema is referenced to the
    schema's current name."""
    anchors: dict[str, str] = {}

    def walk(node, where: str, trail: list[str]) -> None:
        if isinstance(node, list):
            for value in node:
                walk(value, where, trail)
            return
        if not isinstance(node, dict):
            return
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith(SCHEMA_PREFIX):
            anchors.setdefault(f"{where}#{'.'.join(trail)}".replace(".[]", "[]"), ref[len(SCHEMA_PREFIX) :])
            return
        for key, value in node.items():
            if key == "properties" and isinstance(value, dict):
                for prop, sub in value.items():
                    walk(sub, where, [*trail, prop])
            elif key == "items":
                walk(value, where, [*trail, "[]"])
            elif isinstance(value, (dict, list)):
                walk(value, where, [*trail, key])

    for path, method, op, item in operations(spec):
        if method != "get":
            continue
        for param in [*(item.get("parameters") or []), *(op.get("parameters") or [])]:
            if isinstance(param, dict) and "schema" in param:
                walk(param["schema"], path, [param.get("in", ""), param.get("name", "")])
        for status, response in (op.get("responses") or {}).items():
            for media in ((response or {}).get("content") or {}).values():
                if "schema" in media:
                    walk(media["schema"], path, [str(status)])
    for name, schema in spec.get("components", {}).get("schemas", {}).items():
        walk(schema, name, [])
    return anchors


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

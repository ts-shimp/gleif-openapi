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

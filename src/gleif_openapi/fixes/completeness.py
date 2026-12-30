"""Additions for things the live API returns but upstream does not describe."""

from __future__ import annotations

import copy

from ..registry import fix
from ._util import (
    LEI_PATTERN,
    add_missing_properties,
    components,
    is_page_param,
    operations,
    resource_part,
    success_schema,
    unify,
    walk_object_schemas,
)

# Sources:
# - Responses of the live API (GET /api/v1/lei-records/{id}).
# - GLEIF's own change log, "GLEIF API Changes":
#   https://www.gleif.org/content/4_lei-data/1_access-and-use-lei-data/6_supporting-documents/GLEIF-API-Changes-Documentation.html


@fix(
    "unify-lei-records",
    category="completeness",
    summary="Describe LEI records the same way everywhere, as the union of upstream's variants.",
)
def unify_lei_records(spec, ctx):
    """Upstream derives each response schema from one example, so the LEI
    record looks different on every endpoint: `registration.validatedAs`
    exists in some places only, `legalForm.other` is nullable in some places
    only, `direct-parent` has different links, and so on. Every LEI record
    `attributes` and `relationships` schema is replaced with the union of all
    of them. Besides fixing many validation errors on live responses, this
    lets `dedupe-schemas` turn them into one `LeiRecord` schema."""
    unify(spec["paths"], lambda props: {"entity", "registration"} <= props.keys())
    unify(spec["paths"], lambda props: {"lei-issuer", "managing-lou"} <= props.keys())


_UNDOCUMENTED = "Returned by the live API but missing from the upstream spec."

LEI_RECORD_ATTRIBUTES = {
    "mic": {
        "type": "array",
        "nullable": True,
        "items": {"type": "string"},
        "description": f"ISO 10383 Market Identifier Codes (MIC) of the entity. {_UNDOCUMENTED}",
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
    "permid": {
        "type": "string",
        "nullable": True,
        "description": f"LSEG (Refinitiv) PermID. {_UNDOCUMENTED}",
    },
    "openSupplyHub": {
        "type": "array",
        "nullable": True,
        "items": {
            "type": "object",
            "properties": {
                "osid": {
                    "type": "string",
                    "description": "Open Supply Hub ID (OS ID).",
                    "example": "JP2025352FT7F4G",
                },
                "entityLevel": {
                    "nullable": True,
                    "description": "Only `null` has been observed so far, so no type is given.",
                },
            },
        },
        "description": f"Open Supply Hub IDs of the entity. {_UNDOCUMENTED}",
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
    summary="Add `mic`, `ocid`, `qcc`, `gem`, `spglobal`, `permid`, `openSupplyHub` and `conformityFlag` to LEI record attributes.",
)
def lei_record_attributes(spec, ctx):
    """These attributes appear in every LEI record returned by the live API
    but are not described upstream. They are nullable. `other` is also added to
    `validatedAt` of `otherValidationAuthorities`; it is present only when the
    authority is not in GLEIF's list."""
    add_missing_properties(spec, {"entity", "registration"}, LEI_RECORD_ATTRIBUTES)

    def callback(schema):
        validated_at = _find(schema, "otherValidationAuthorities.[].validatedAt")
        if isinstance(validated_at, dict) and "properties" in validated_at:
            validated_at["properties"].setdefault("other", copy.deepcopy(_OTHER_AUTHORITY))

    walk_object_schemas(spec["paths"], callback)


_FROM_CHANGELOG = 'Listed in GLEIF\'s "GLEIF API Changes" document but missing from the upstream spec.'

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
        "No resource matches the identifier. For a well-formed identifier the "
        "body is a JSON:API error; for some malformed paths it is the plain "
        "text `404 Not Found`."
    ),
    "content": {
        "application/vnd.api+json": {
            "schema": {"$ref": "#/components/schemas/ErrorResponse"},
            "example": {
                "errors": [
                    {
                        "status": "404",
                        "title": "Not Found",
                        "detail": "Resource lei-issuers with id 529900W18LQJJN6SJ336 does not exist.",
                    }
                ]
            },
        },
        "text/plain": {"schema": {"type": "string"}, "example": "404 Not Found"},
    },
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
    - an identifier that does not exist returns 404 with the same JSON:API
      error body; some malformed paths return the plain-text body
      `404 Not Found` instead.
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


_OTHER_NAME = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "language": {"type": "string", "nullable": True},
        "type": {
            "type": "string",
            "description": "Kind of name, for example `PREVIOUS_LEGAL_NAME`, `TRADING_OR_OPERATING_NAME` "
            "or `AUTO_ASCII_TRANSLITERATED_LEGAL_NAME`.",
        },
    },
}


@fix(
    "entity-other-names",
    category="completeness",
    summary="Describe the items of `entity.otherNames` and `entity.transliteratedOtherNames`.",
)
def entity_other_names(spec, ctx):
    """Upstream's examples have empty `otherNames` arrays, so the item schema
    is empty or lacks `language`. Live records contain objects with `name`,
    `language` and `type`."""

    def callback(schema):
        props = schema["properties"]
        if {"legalName", "legalAddress"} <= props.keys():
            for key in ("otherNames", "transliteratedOtherNames"):
                if isinstance(props.get(key), dict):
                    props[key]["items"] = copy.deepcopy(_OTHER_NAME)

    walk_object_schemas(spec["paths"], callback)


_URI = {"type": "string", "format": "uri"}
PAGINATION_LINKS = {"first", "prev", "next", "last"}
PAGINATION_META = {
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


@fix(
    "jsonapi-meta-and-links",
    category="completeness",
    summary="Add the top-level `meta` (golden copy date, pagination) and pagination `links` the API returns.",
)
def jsonapi_meta_and_links(spec, ctx):
    """Upstream misses parts of the JSON:API document around `data`:

    - LEI record endpoints return `meta.goldenCopy.publishDate`, the date of
      the Golden Copy the data comes from;
    - pagination `links` contain only the keys that happened to be in the
      example (`next` is often missing), and some list responses have no
      `links` at all;
    - `meta.pagination.from` and `to` are `null` when the result is empty.
    """
    for path, method, op, _item in operations(spec):
        if method != "get":
            continue
        body = success_schema(spec, path)
        if not body or not isinstance((body.get("properties") or {}).get("data"), dict):
            continue
        props = body["properties"]
        is_list = props["data"].get("type") == "array"
        if path.startswith("/api/v1/lei-records"):
            meta = props.setdefault("meta", {"type": "object", "properties": {}})
            meta.setdefault("properties", {})["goldenCopy"] = {
                "type": "object",
                "description": "The GLEIF Golden Copy the data was taken from.",
                "properties": {"publishDate": {"type": "string", "format": "date-time"}},
            }
        paginated = any(is_page_param(p) for p in op.get("parameters") or [])
        if is_list and paginated:
            meta = props.setdefault("meta", {"type": "object", "properties": {}})
            meta.setdefault("properties", {}).setdefault("pagination", copy.deepcopy(PAGINATION_META))
        if is_list and "pagination" in ((props.get("meta") or {}).get("properties") or {}):
            links = props.setdefault("links", {"type": "object", "properties": {}})
            links.setdefault("properties", {})
            for key in sorted(PAGINATION_LINKS):
                links["properties"].setdefault(key, {"type": "string"})

    def callback(schema):
        p = schema["properties"]
        if "first" in p and set(p) <= PAGINATION_LINKS:
            for key in ("first", "prev", "next", "last"):
                p.setdefault(key, {"type": "string"})
            # keep the conventional order
            schema["properties"] = {k: p[k] for k in ("first", "prev", "next", "last")}
        if {"currentPage", "perPage", "from", "to"} <= p.keys():
            for key in ("from", "to"):
                if isinstance(p[key], dict):
                    p[key]["nullable"] = True

    walk_object_schemas(spec["paths"], callback)


def _find(schema, dotted: str):
    """The schema at ``dotted``, where `[]` stands for the items of an array."""
    for key in dotted.split("."):
        if not isinstance(schema, dict):
            return None
        schema = schema.get("items") if key == "[]" else (schema.get("properties") or {}).get(key)
    return schema


# Attributes that are `null` on some live records but not marked nullable,
# because upstream's single example had a value. Dots separate nested
# properties, `[]` stands for the items of an array.
NULLABLE_ATTRIBUTES = {
    "fields": ["operators", "enum", "resource"],
    "entity-legal-forms": [
        "country",
        "countryCode",
        "jurisdiction",
        "subdivisionCode",
        "names.[].localName",
        "names.[].language",
        "names.[].languageCode",
        "names.[].transliteratedName",
    ],
    "jurisdictions": ["name"],
    "regions": ["name"],
    "registration-authorities": [
        "internationalName",
        "internationalOrganizationName",
        "website",
        "jurisdictions.[].country",
        "jurisdictions.[].countryCode",
        "jurisdictions.[].jurisdiction",
    ],
    "lei-records/{id}/field-modifications": ["valueNew"],
}


@fix(
    "nullable-attributes",
    category="correctness",
    summary="Mark attributes nullable where the live API returns `null` (for example `jurisdictions.name`).",
)
def nullable_attributes(spec, ctx):
    """Upstream marks a field nullable only when its example was `null`.
    These attributes are `null` on some live records, so clients that
    validate responses, or generate non-optional types, break on them."""
    for resource, names in NULLABLE_ATTRIBUTES.items():
        for path in (f"/api/v1/{resource}", f"/api/v1/{resource}/{{id}}"):
            attributes = resource_part(spec, path, "attributes")
            if not attributes:
                continue
            for name in names:
                prop = _find(attributes, name)
                if isinstance(prop, dict):
                    prop["nullable"] = True


@fix(
    "resource-attributes",
    category="completeness",
    summary="Add attributes and relationships missing from fields, regions and LEI issuers.",
)
def resource_attributes(spec, ctx):
    """Seen on the live API but missing upstream:

    - fields: `jsonPath` and `xpath`, where the field is found in the JSON
      and XML formats (`null` for some fields);
    - regions: `names`, the region's names in local languages;
    - LEI issuers: the `fundJurisdictions` relationship, and
      `isAccreditedForFunds` on their accredited jurisdictions.
    """
    additions = {
        "fields": {
            "attributes": {
                "jsonPath": {
                    "type": "string",
                    "nullable": True,
                    "description": "JSONPath of the field in the JSON format.",
                    "example": "$.entity.legalName.name",
                },
                "xpath": {
                    "type": "string",
                    "nullable": True,
                    "description": "XPath of the field in the XML (CDF) format.",
                },
            }
        },
        "regions": {
            "attributes": {
                "names": {
                    "type": "array",
                    "description": "Names of the region, by language.",
                    "items": {
                        "type": "object",
                        # Keeps it apart from an entity's `legalName` in `dedupe-schemas`.
                        "description": "Name of a region in one language.",
                        "properties": {
                            "language": {"type": "string", "nullable": True},
                            "name": {"type": "string"},
                        },
                    },
                }
            }
        },
        "lei-issuers/{id}/jurisdictions": {
            "attributes": {
                "isAccreditedForFunds": {
                    "type": "boolean",
                    "description": "Whether the issuer may also issue LEIs to funds in this jurisdiction.",
                }
            }
        },
        "lei-issuers": {
            "relationships": {
                "fundJurisdictions": {
                    "type": "object",
                    "description": "Jurisdictions in which the issuer may issue LEIs to funds.",
                    "properties": {
                        "links": {"type": "object", "properties": {"related": copy.deepcopy(_URI)}}
                    },
                }
            }
        },
    }
    for resource, parts in additions.items():
        paths = [f"/api/v1/{resource}"] + ([] if "{id}" in resource else [f"/api/v1/{resource}/{{id}}"])
        if resource == "lei-issuers":
            paths.append("/api/v1/lei-records/{id}/lei-issuer")
        for path in paths:
            for part, props in parts.items():
                target = resource_part(spec, path, part)
                if target is None:
                    continue
                target.setdefault("properties", {})
                for name, schema in props.items():
                    target["properties"].setdefault(name, copy.deepcopy(schema))


# Elements that are optional in the LEI Common Data File (CDF 3.1) format
# and therefore `null` in the API when a record does not have them.
# Paths are relative to an LEI record's `attributes`.
CDF_OPTIONAL = [
    "entity.legalName.language",
    "entity.registeredAt.id",
    "entity.registeredAt.other",
    "entity.registeredAs",
    "entity.category",
    "entity.subCategory",
    "entity.legalForm.id",
    "entity.legalForm.other",
    "entity.associatedEntity.lei",
    "entity.associatedEntity.name",
    "entity.expiration.date",
    "entity.expiration.reason",
    "entity.successorEntity.lei",
    "entity.successorEntity.name",
    "entity.creationDate",
    "registration.validatedAt.id",
    "registration.validatedAt.other",
    "registration.validatedAs",
]
CDF_OPTIONAL_ADDRESS = [
    "language",
    "addressNumber",
    "addressNumberWithinBuilding",
    "mailRouting",
    "region",
    "postalCode",
]


@fix(
    "lei-record-optional-fields",
    category="correctness",
    summary="Mark the fields that are optional in the LEI data format (CDF) as nullable in LEI records.",
)
def lei_record_optional_fields(spec, ctx):
    """Upstream marks a field nullable only when its example was `null`, so
    fields such as `entity.registeredAs` or `registration.validatedAs`, which
    many entities do not have, are declared as always present. These fields
    are optional in GLEIF's Common Data File format, and the API returns
    `null` for them."""

    def get(schema, dotted):
        for key in dotted.split("."):
            schema = ((schema or {}).get("properties") or {}).get(key)
        return schema if isinstance(schema, dict) else None

    def callback(schema):
        if not {"entity", "registration"} <= schema["properties"].keys():
            return
        for dotted in CDF_OPTIONAL:
            target = get(schema, dotted)
            if target is not None:
                target["nullable"] = True
        for address in ("legalAddress", "headquartersAddress"):
            for field in CDF_OPTIONAL_ADDRESS:
                target = get(schema, f"entity.{address}.{field}")
                if target is not None:
                    target["nullable"] = True

    walk_object_schemas(spec["paths"], callback)


_STRING = {"type": "string"}

# The description also keeps this object apart from `legalForm`, which has the
# same properties, when `dedupe-schemas` merges equal schemas.
_OTHER_AUTHORITY = {
    "type": "string",
    "description": "The authority, as free text, when it is not in GLEIF's Registration Authorities List.",
}

OTHER_ADDRESS = {
    "type": "object",
    "description": "Another address of the entity. Parts it does not have are left out.",
    "properties": {
        "fieldType": {
            "type": "string",
            "description": "`OtherAddress` or `TransliteratedOtherAddress`.",
        },
        "language": _STRING,
        "type": {
            "type": "string",
            "description": "Kind of address, for example `ALTERNATIVE_LANGUAGE_LEGAL_ADDRESS` "
            "or `AUTO_ASCII_TRANSLITERATED_HEADQUARTERS_ADDRESS`.",
        },
        "addressLines": {"type": "array", "items": _STRING},
        "addressNumber": _STRING,
        "addressNumberWithinBuilding": _STRING,
        "mailRouting": _STRING,
        "city": _STRING,
        "region": _STRING,
        "country": _STRING,
        "postalCode": _STRING,
    },
}

FIELD_MODIFICATION_CONTEXT = {
    "type": "object",
    "description": "The relationship or reporting exception that was modified. `null` for changes to the LEI record itself.",
    "properties": {
        "relationshipType": {"type": "string", "example": "IS_DIRECTLY_CONSOLIDATED_BY"},
        "endNode": {"type": "string", "description": "LEI at the end of the relationship."},
        "exceptionCategory": {"type": "string", "example": "DIRECT_ACCOUNTING_CONSOLIDATION_PARENT"},
    },
}

# Properties upstream declares without a type, by the properties that identify
# the object they belong to. Dots separate nested properties.
UNTYPED_FIELDS = [
    (
        {"legalName", "legalAddress", "headquartersAddress"},
        {
            "category": _STRING,
            "legalName.language": _STRING,
            "legalAddress.mailRouting": _STRING,
            "headquartersAddress.mailRouting": _STRING,
            "registeredAt.other": _OTHER_AUTHORITY,
            "associatedEntity.lei": _STRING,
            "associatedEntity.name": _STRING,
            "successorEntity.lei": _STRING,
            "successorEntity.name": _STRING,
            "otherAddresses.[]": OTHER_ADDRESS,
        },
    ),
    ({"managingLou", "validatedAt"}, {"validatedAt.other": _OTHER_AUTHORITY}),
    ({"managingLou", "corroborationReference"}, {"corroborationReference": _STRING}),
    ({"modificationType", "valueOld"}, {"valueOld": _STRING, "context": FIELD_MODIFICATION_CONTEXT}),
    (
        {"localName", "localOrganizationName"},
        {"localName": _STRING, "localOrganizationName": _STRING},
    ),
    (
        {"data_type", "enum", "resource"},
        {"enum": {"type": "array", "items": _STRING}, "resource": _STRING},
    ),
]


@fix(
    "untyped-fields",
    category="completeness",
    summary="Give a type to fields whose upstream example was `null` or an empty list (for example `entity.category`).",
)
def untyped_fields(spec, ctx):
    """Upstream derives types from one example, so a field that was `null` or
    `[]` there has no type. Such a schema accepts any value: validation cannot
    fail on it, and generated clients expose an unknown value. The types come
    from live responses; `associatedEntity` was always `null`, and its types
    come from `/api/v1/fields`. Other fields that have only ever been `null`
    (`entity.expiration`, for example) are left without a type."""

    def callback(schema):
        for signature, fields in UNTYPED_FIELDS:
            if not signature <= schema["properties"].keys():
                continue
            for dotted, definition in fields.items():
                target = _find(schema, dotted)
                if isinstance(target, dict) and not {"type", "$ref"} & target.keys():
                    target.update(copy.deepcopy(definition))

    walk_object_schemas(spec["paths"], callback)

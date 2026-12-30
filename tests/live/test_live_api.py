"""Contract tests against the live GLEIF API.

Run with ``pytest -m live``. Every GET operation of the default build is
called once with example values, and the response is checked against the
specification:

- ``test_response_matches_spec``: the status code is documented and the body
  validates against its schema.
- ``test_every_item_matches_spec`` and ``test_lei_record_samples_match_spec``:
  the same two checks on many more items, because rare values (a `null` in two
  of 3,600 legal forms) do not show up on the first page.
- ``test_no_undocumented_fields``: the body has no field the schema does not
  describe, and no value where the schema gives no type. This is how new
  fields added by GLEIF, and fields that used to be always `null`, are noticed.

The API allows 60 requests a minute, so requests are spaced out.
"""

from __future__ import annotations

import json
import os
import re
import time
from functools import cache, lru_cache
from urllib.parse import urlencode

import pytest
import requests
from openapi_core import OpenAPI
from openapi_core.contrib.requests import RequestsOpenAPIRequest, RequestsOpenAPIResponse
from openapi_core.exceptions import OpenAPIError

from gleif_openapi.pipeline import apply_fixes, load_spec
from gleif_openapi.profiles import load_profile

pytestmark = pytest.mark.live

BASE_URL = os.environ.get("GLEIF_API_BASE_URL", "https://api.gleif.org")
MIN_INTERVAL = float(os.environ.get("GLEIF_API_MIN_INTERVAL", "1.1"))
# When set, every response is saved there, to help update the spec.
DUMP_DIR = os.environ.get("GLEIF_API_DUMP_DIR")
# When set, responses are read from files saved with GLEIF_API_DUMP_DIR
# instead of calling the API.
REPLAY_DIR = os.environ.get("GLEIF_API_REPLAY_DIR")

# Operations not called: downloads of the whole result set.
SKIP = {"/export/v1/lei-records.{format}"}

# Path parameter values for paths whose example is missing or does not
# exercise the endpoint well. Keys are paths, values are the `id` to use.
ID_OVERRIDES: dict[str, str] = {}

# Query strings for operations that need them.
QUERY = {
    "/api/v1/fuzzycompletions": {"field": "entity.legalName", "q": "Deutsche Bank"},
    "/api/v1/autocompletions": {"field": "fulltext", "q": "Deutsche Bank"},
    "/api/v1/lei-records": {"page[size]": "2", "filter[entity.legalAddress.country]": "DE"},
}


@lru_cache(maxsize=1)
def spec() -> dict:
    return apply_fixes(load_spec(), load_profile("default").enabled)


@lru_cache(maxsize=1)
def _upstream() -> dict:
    return load_spec()


@lru_cache(maxsize=1)
def openapi() -> OpenAPI:
    return OpenAPI.from_dict(spec())


def _resolve(node: dict) -> dict:
    while isinstance(node, dict) and "$ref" in node:
        section, name = node["$ref"].split("/")[-2:]
        node = spec()["components"][section][name]
    return node


def _id_example(path: str, op: dict, item: dict) -> str | None:
    if path in ID_OVERRIDES:
        return ID_OVERRIDES[path]
    # Upstream gives many paths their own example (an LEI that has a direct
    # parent for .../direct-parent, and so on). Shared parameters lose these,
    # so use upstream's first.
    upstream = _upstream()["paths"].get(path, {})
    for p in (upstream.get("parameters") or []) + ((upstream.get("get") or {}).get("parameters") or []):
        if isinstance(p, dict) and p.get("in") == "path" and p.get("name") == "id" and p.get("example"):
            return p["example"]
    for p in (item.get("parameters") or []) + (op.get("parameters") or []):
        p = _resolve(p)
        if p.get("in") == "path" and p.get("name") == "id":
            return p.get("example") or (p.get("schema") or {}).get("example")
    return None


def _cases():
    for path, item in spec()["paths"].items():
        op = item.get("get")
        if not op or path in SKIP:
            continue
        url_path = path
        if "{id}" in path:
            example = _id_example(path, op, item)
            if not example:
                continue
            url_path = path.replace("{id}", str(example))
        query = QUERY.get(path)
        if query is None and any(_resolve(p).get("name") == "page" for p in op.get("parameters") or []):
            query = {"page[size]": "200"}
        url = BASE_URL + url_path + ("?" + urlencode(query) if query else "")
        yield pytest.param(path, url, id=path)


_last_request = [0.0]


def _dump_name(url: str) -> str:
    return re.sub(r"[^A-Za-z0-9.-]+", "_", url.removeprefix(BASE_URL)).strip("_") + ".json"


def _replay(url: str) -> requests.Response:
    path = os.path.join(REPLAY_DIR, _dump_name(url))
    if not os.path.exists(path):
        pytest.skip(f"no recorded response {path}")
    with open(path, encoding="utf-8") as f:
        record = json.load(f)
    response = requests.Response()
    response.status_code = record["status"]
    response.headers["Content-Type"] = record["content_type"] or ""
    response._content = record["body"].encode("utf-8")
    response.url = url
    response.request = requests.Request("GET", url).prepare()
    return response


@cache
def fetch(url: str) -> requests.Response:
    if REPLAY_DIR:
        return _replay(url)
    wait = _last_request[0] + MIN_INTERVAL - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    response = requests.get(url, headers={"Accept": "application/vnd.api+json"}, timeout=60)
    _last_request[0] = time.monotonic()
    if DUMP_DIR:
        os.makedirs(DUMP_DIR, exist_ok=True)
        record = {
            "url": url,
            "status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "body": response.text,
        }
        with open(os.path.join(DUMP_DIR, _dump_name(url)), "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
    return response


@pytest.mark.parametrize("path,url", list(_cases()))
def test_response_matches_spec(path, url):
    response = fetch(url)
    documented = spec()["paths"][path]["get"]["responses"]
    assert str(response.status_code) in documented or "default" in documented, (
        f"undocumented status {response.status_code}: {response.text[:300]}"
    )
    openapi().validate_response(RequestsOpenAPIRequest(response.request), RequestsOpenAPIResponse(response))


# Keywords that say what a value looks like. A schema without any of them
# accepts every value, so validation cannot fail on it.
SHAPE_KEYWORDS = {"type", "properties", "items", "additionalProperties", "enum", "allOf", "anyOf", "oneOf"}


def _undocumented(value, schema: dict, where: str, found: list[str]) -> None:
    schema = _resolve(schema)
    if value is not None and not SHAPE_KEYWORDS & schema.keys():
        found.append(f"{where} (no type in the spec, got {type(value).__name__})")
        return
    if isinstance(value, dict):
        props = schema.get("properties")
        extra = schema.get("additionalProperties")
        for key, child in value.items():
            if isinstance(props, dict) and key in props:
                _undocumented(child, props[key], f"{where}.{key}", found)
            elif isinstance(extra, dict):
                _undocumented(child, extra, f"{where}.{key}", found)
            elif props is not None and extra is not True:
                found.append(f"{where}.{key}")
    elif isinstance(value, list) and "items" in schema:
        for item in value:
            _undocumented(item, schema["items"], f"{where}[]", found)


@pytest.mark.parametrize("path,url", list(_cases()))
def test_no_undocumented_fields(path, url):
    response = fetch(url)
    if not response.ok:
        pytest.skip(f"status {response.status_code}")
    content = spec()["paths"][path]["get"]["responses"][str(response.status_code)].get("content", {})
    media = re.split(r"\s*;", response.headers.get("Content-Type", ""))[0]
    schema = (content.get(media) or {}).get("schema")
    if not schema:
        pytest.skip(f"no schema for {media}")
    found: list[str] = []
    _undocumented(response.json(), schema, "$", found)
    assert not found, "fields missing from the spec:\n" + "\n".join(sorted(set(found)))


# Lists short enough to read in full: together about 100 pages of 200 items.
FULL_LISTS = [
    "/api/v1/countries",
    "/api/v1/entity-legal-forms",
    "/api/v1/fields",
    "/api/v1/jurisdictions",
    "/api/v1/lei-issuers",
    "/api/v1/official-organizational-roles",
    "/api/v1/regions",
    "/api/v1/registration-agents",
    "/api/v1/registration-authorities",
    "/api/v1/vlei-issuers",
]

# There are millions of LEI records, so read one page for each of several
# kinds of record. Different issuers, statuses and categories fill in
# different fields.
LEI_RECORD_SAMPLES = [
    *(("entity.legalAddress.country", c) for c in ("CN", "DE", "FR", "IN", "JP", "NG", "RU", "US")),
    *(("registration.status", s) for s in ("LAPSED", "RETIRED", "ANNULLED", "DUPLICATE", "PENDING_TRANSFER")),
    *(
        ("entity.category", c)
        for c in (
            "FUND",
            "BRANCH",
            "SOLE_PROPRIETOR",
            "RESIDENT_GOVERNMENT_ENTITY",
            "INTERNATIONAL_ORGANIZATION",
        )
    ),
]


def _problems(path: str, response: requests.Response) -> set[str]:
    """How ``response`` differs from the spec. List positions are left out, so
    that the same problem in many items is reported once."""
    assert response.status_code == 200, response.text[:300]
    found: list[str] = []
    try:
        openapi().validate_response(
            RequestsOpenAPIRequest(response.request), RequestsOpenAPIResponse(response)
        )
    except OpenAPIError as error:
        details = getattr(error.__cause__, "schema_errors", None) or [error]
        for detail in details:
            where = "".join(
                "[]" if isinstance(key, int) else f".{key}" for key in getattr(detail, "absolute_path", [])
            )
            found.append(f"${where}: {str(getattr(detail, 'message', detail))[:200]}")
    content = spec()["paths"][path]["get"]["responses"]["200"]["content"]
    _undocumented(response.json(), content["application/vnd.api+json"]["schema"], "$", found)
    return set(found)


@pytest.mark.parametrize("path", FULL_LISTS)
def test_every_item_matches_spec(path):
    problems: set[str] = set()
    page = last = 1
    while page <= last:
        query = {"page[size]": "200", "page[number]": str(page)} if page > 1 else {"page[size]": "200"}
        response = fetch(f"{BASE_URL}{path}?{urlencode(query)}")
        problems |= _problems(path, response)
        # `registration-agents` returns everything at once, without `meta`.
        last = response.json().get("meta", {}).get("pagination", {}).get("lastPage", 1)
        page += 1
    assert not problems, "differences from the spec:\n" + "\n".join(sorted(problems))


@pytest.mark.parametrize("field,value", LEI_RECORD_SAMPLES)
def test_lei_record_samples_match_spec(field, value):
    path = "/api/v1/lei-records"
    response = fetch(f"{BASE_URL}{path}?{urlencode({'page[size]': '200', f'filter[{field}]': value})}")
    problems = _problems(path, response)
    assert response.json()["data"], "no records returned"
    assert not problems, "differences from the spec:\n" + "\n".join(sorted(problems))


# Sort fields to check in both directions, with how to read the sort key
# from one item of `data`.
SORT_CHECKS = {
    "/api/v1/countries": {
        "code": lambda item: item["attributes"]["code"],
        "name": lambda item: item["attributes"]["name"],
    },
    "/api/v1/jurisdictions": {
        "code": lambda item: item["attributes"]["code"],
        "name": lambda item: item["attributes"]["name"] or "",
    },
    "/api/v1/lei-records": {
        "entity.legalName": lambda item: item["attributes"]["entity"]["legalName"]["name"],
    },
}


def _sort_cases():
    for path, fields in SORT_CHECKS.items():
        for field in fields:
            yield pytest.param(path, field, id=f"{path} {field}")


@pytest.mark.parametrize("path,field", list(_sort_cases()))
def test_sort_both_directions(path, field):
    """`sort=<field>` and `sort=-<field>` are accepted, documented, and give
    opposite orders."""
    sort_param = next(
        _resolve(p) for p in spec()["paths"][path]["get"]["parameters"] if _resolve(p).get("name") == "sort"
    )
    enum = (sort_param.get("schema") or {}).get("enum")
    key = SORT_CHECKS[path][field]
    firsts = {}
    for value in (field, f"-{field}"):
        if enum is not None:
            assert value in enum, f"{value} is not in the sort enum {enum}"
        query = {"sort": value, "page[size]": "5"}
        if path == "/api/v1/lei-records":
            query["filter[entity.legalAddress.country]"] = "LI"
        response = fetch(f"{BASE_URL}{path}?{urlencode(query)}")
        assert response.status_code == 200, response.text[:300]
        data = response.json()["data"]
        assert len(data) >= 2
        firsts[value] = key(data[0])
    assert firsts[field] != firsts[f"-{field}"], f"same first item in both directions: {firsts}"


# Filter values with operators, and the registration statuses every returned
# record may have.
STATUS_FILTER_CHECKS = {
    "LAPSED": {"LAPSED"},
    "ISSUED,LAPSED": {"ISSUED", "LAPSED"},
    "!ISSUED": {
        "LAPSED",
        "MERGED",
        "RETIRED",
        "ANNULLED",
        "PENDING_TRANSFER",
        "PENDING_ARCHIVAL",
        "DUPLICATE",
    },
    "!ISSUED,LAPSED": {
        "MERGED",
        "RETIRED",
        "ANNULLED",
        "PENDING_TRANSFER",
        "PENDING_ARCHIVAL",
        "DUPLICATE",
    },
}


@pytest.mark.parametrize("value", list(STATUS_FILTER_CHECKS))
def test_registration_status_filter_operators(value):
    """`filter[registration.status]` accepts negation and OR, the spec's
    pattern accepts the value, and the API returns only matching records."""
    pattern = _resolve(spec()["components"]["schemas"]["LeiRecordFilter"])["properties"][
        "registration.status"
    ]["pattern"]
    assert re.search(pattern, value), f"{value} does not match {pattern}"
    query = {
        "filter[registration.status]": value,
        "filter[entity.legalAddress.country]": "DE",
        "page[size]": "20",
    }
    response = fetch(f"{BASE_URL}/api/v1/lei-records?{urlencode(query)}")
    assert response.status_code == 200, response.text[:300]
    data = response.json()["data"]
    assert data, "no records returned"
    statuses = {item["attributes"]["registration"]["status"] for item in data}
    assert statuses <= STATUS_FILTER_CHECKS[value], (
        f"unexpected statuses {statuses - STATUS_FILTER_CHECKS[value]}"
    )


@pytest.mark.parametrize("field", ["registration.status", "entity.category"])
def test_filter_values_are_accepted(field):
    """Every value listed in the filter description is accepted by the API.
    It rejects values it does not know with 400 "Invalid enum value"."""
    from gleif_openapi.fixes.parameters import ENTITY_CATEGORIES, REGISTRATION_STATUSES

    values = REGISTRATION_STATUSES if field == "registration.status" else ENTITY_CATEGORIES
    query = {f"filter[{field}]": ",".join(values), "page[size]": "1"}
    response = fetch(f"{BASE_URL}/api/v1/lei-records?{urlencode(query)}")
    assert response.status_code == 200, response.text[:300]

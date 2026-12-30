"""Every profile and every fix produces a valid specification."""

from __future__ import annotations

from pathlib import Path

import pytest
from openapi_spec_validator import validate

from gleif_openapi.docs import render_fixes_markdown
from gleif_openapi.pipeline import apply_fixes, dump_spec
from gleif_openapi.profiles import ProfileError, bundled_profile_names, load_profile
from gleif_openapi.registry import all_fixes

ROOT = Path(__file__).resolve().parent.parent
FIXES = all_fixes()
FIX_IDS = [f.id for f in FIXES]
BY_ID = {f.id: f for f in FIXES}


def with_requirements(ids: set[str]) -> set[str]:
    result = set(ids)
    while True:
        more = {r for i in result for r in BY_ID[i].requires} - result
        if not more:
            return result
        result |= more


def dependents(fix_id: str) -> set[str]:
    result = {fix_id}
    while True:
        more = {f.id for f in FIXES if set(f.requires) & result} - result
        if not more:
            return result
        result |= more


@pytest.mark.parametrize("profile", bundled_profile_names())
def test_profile_is_valid(upstream, profile):
    validate(apply_fixes(upstream, load_profile(profile).enabled))


@pytest.mark.parametrize("fix_id", FIX_IDS)
def test_disabling_one_fix_keeps_spec_valid(upstream, fix_id):
    enabled = set(FIX_IDS) - dependents(fix_id)
    if fix_id == "isins-response":
        pytest.skip("upstream is invalid without this fix")
    validate(apply_fixes(upstream, enabled))


@pytest.mark.parametrize("fix_id", FIX_IDS)
def test_fix_alone_is_valid(upstream, fix_id):
    # isins-response is the one fix upstream needs to be valid at all.
    validate(apply_fixes(upstream, with_requirements({fix_id, "isins-response"})))


@pytest.mark.parametrize("fix_id", FIX_IDS)
def test_fix_changes_upstream(upstream, fix_id):
    """Fails when upstream changed so that a fix no longer applies (for
    example because GLEIF fixed the error themselves)."""
    requirements = with_requirements({fix_id}) - {fix_id}
    before = apply_fixes(upstream, requirements)
    after = apply_fixes(upstream, requirements | {fix_id})
    assert before != after, f"{fix_id} no longer changes the upstream spec"


@pytest.mark.parametrize("profile", bundled_profile_names())
def test_dist_is_up_to_date(upstream, profile):
    p = load_profile(profile)
    filename = "openapi.yaml" if profile == "default" else f"openapi.{profile}.yaml"
    expected = dump_spec(apply_fixes(upstream, p.enabled), profile, p.enabled)
    actual = (ROOT / "dist" / filename).read_text(encoding="utf-8")
    assert actual == expected, "run `gleif-openapi build-all` and commit dist/"


def test_docs_are_up_to_date():
    actual = (ROOT / "docs" / "fixes.md").read_text(encoding="utf-8")
    assert actual == render_fixes_markdown(), "run `gleif-openapi docs -o docs/fixes.md`"


def test_missing_requirement_is_reported():
    with pytest.raises(ProfileError, match="filter-other-endpoints requires filter-deep-object"):
        load_profile("default", disable=["filter-deep-object"])


def test_unknown_fix_is_reported():
    with pytest.raises(ProfileError, match="unknown fix"):
        load_profile("default", disable=["no-such-fix"])


def test_custom_profile_file(tmp_path):
    path = tmp_path / "mine.yaml"
    path.write_text("extends: minimal\nenable: [id-path-patterns]\n", encoding="utf-8")
    p = load_profile(str(path))
    assert p.enabled == load_profile("minimal").enabled | {"id-path-patterns"}


def test_default_does_not_mutate_input(upstream):
    import copy

    before = copy.deepcopy(upstream)
    apply_fixes(upstream, load_profile("default").enabled)
    assert upstream == before


def test_every_operation_has_a_unique_operation_id(upstream):
    from gleif_openapi.fixes._util import operations

    spec = apply_fixes(upstream, load_profile("default").enabled)
    ids = [op.get("operationId") for _path, _method, op, _item in operations(spec)]
    assert None not in ids, "an operation has no operationId; add its path to fixes/codegen.py"
    assert len(ids) == len(set(ids))


def test_operation_ids_without_export_path_fix(upstream):
    from gleif_openapi.fixes._util import operations

    enabled = set(load_profile("default").enabled) - {
        "export-path-typo",
        "export-content-types",
        "export-format-enum",
    }
    spec = apply_fixes(upstream, enabled)
    assert all(op.get("operationId") for _p, _m, op, _i in operations(spec))


def test_every_schema_has_a_chosen_name(upstream):
    """Fails when upstream changed so that a schema no longer matches its
    anchor in `fixes/codegen.py` (`SCHEMA_NAMES`), or a new schema got only
    an automatic name such as `ItemsAttributes8`."""
    from gleif_openapi.fixes.codegen import FIXED_SCHEMA_NAMES, INLINE_SCHEMA_NAMES, SCHEMA_NAMES

    spec = apply_fixes(upstream, load_profile("default").enabled)
    names = set(spec["components"]["schemas"])
    chosen = set(SCHEMA_NAMES) | set(INLINE_SCHEMA_NAMES)
    assert chosen - names == set(), "these SCHEMA_NAMES / INLINE_SCHEMA_NAMES anchors no longer match"
    assert names - chosen - FIXED_SCHEMA_NAMES == set(), "add these schemas to SCHEMA_NAMES"


@pytest.mark.parametrize("profile", ["default", "no-deep-object"])
def test_no_inline_object_is_left(upstream, profile):
    """Every object and enum is a named component, so code generators do not
    have to invent (and number) class names. Fails when upstream adds one;
    add it to `INLINE_SCHEMA_NAMES` in `fixes/codegen.py`."""
    from gleif_openapi.fixes.codegen import _schema_sites, needs_name

    spec = apply_fixes(upstream, load_profile(profile).enabled)
    assert [anchor for anchor, _p, _k, node in _schema_sites(spec) if needs_name(node)] == []


@pytest.mark.parametrize(
    "value,valid",
    [
        ("ISSUED", True),
        ("!LAPSED", True),
        ("ISSUED,LAPSED", True),
        ("!ISSUED,LAPSED,RETIRED", True),
        ("BOGUS", False),
        ("issued", False),
        ("ISSUED,", False),
        ("!!ISSUED", False),
        ("ISSUED,!LAPSED", False),
    ],
)
def test_filter_value_patterns_accept_operators(upstream, value, valid):
    """The filter values with a fixed set of values accept negation and OR
    (`!A`, `A,B`, `!A,B`) and nothing else."""
    import re

    spec = apply_fixes(upstream, load_profile("default").enabled)
    props = spec["components"]["schemas"]["LeiRecordFilter"]["properties"]
    assert bool(re.search(props["registration.status"]["pattern"], value)) is valid
    category = value.replace("ISSUED", "FUND").replace("LAPSED", "BRANCH").replace("RETIRED", "GENERAL")
    assert bool(re.search(props["entity.category"]["pattern"], category)) is valid


def test_spec_metadata_keeps_upstream_description(upstream):
    """The notice is added once, in front of GLEIF's own description."""
    from gleif_openapi.fixes.metadata import NOTICE

    spec = apply_fixes(upstream, load_profile("default").enabled)
    description = spec["info"]["description"]
    assert description == NOTICE + upstream["info"]["description"]
    assert spec["info"]["contact"]["url"].endswith("/gleif-openapi/issues")
    assert spec["externalDocs"]["url"].startswith("https://documenter.getpostman.com/")


def test_open_supply_hub_is_typed(upstream):
    """It was declared without a type, which accepts any value, so neither
    validation nor generated clients knew that it is a list of objects."""
    schemas = apply_fixes(upstream, load_profile("default").enabled)["components"]["schemas"]
    field = schemas["LeiRecordAttributes"]["properties"]["openSupplyHub"]
    assert field["type"] == "array"
    assert field["nullable"] is True
    assert field["items"] == {"$ref": "#/components/schemas/OpenSupplyHubReference"}
    assert schemas["OpenSupplyHubReference"]["properties"].keys() == {"osid", "entityLevel"}


def test_untyped_fields_keep_nullable_and_get_a_type(upstream):
    schemas = apply_fixes(upstream, load_profile("default").enabled)["components"]["schemas"]
    entity = schemas["LeiRecordEntity"]["properties"]
    assert entity["category"] == {"nullable": True, "type": "string"}
    assert entity["otherAddresses"]["items"] == {"$ref": "#/components/schemas/OtherEntityAddress"}
    assert entity["legalAddress"] == {"$ref": "#/components/schemas/Address"}
    assert entity["associatedEntity"] == entity["successorEntity"]
    # Not merged with the equal-looking name of a region.
    assert entity["legalName"] == {"$ref": "#/components/schemas/LocalizedName"}

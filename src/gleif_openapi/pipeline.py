"""Load the upstream spec, apply the enabled fixes and write the result."""

from __future__ import annotations

import copy
from importlib import resources
from pathlib import Path

import yaml

from .registry import Context, all_fixes


def upstream_path() -> Path:
    """The upstream spec bundled with this package."""
    return Path(str(resources.files("gleif_openapi") / "upstream" / "original.yaml"))


def load_spec(path: str | Path | None = None) -> dict:
    with open(path or upstream_path(), encoding="utf-8") as f:
        return yaml.safe_load(f)


def apply_fixes(spec: dict, enabled: frozenset[str] | set[str]) -> dict:
    """Return a new spec with the enabled fixes applied, in their fixed order."""
    result = copy.deepcopy(spec)
    ctx = Context(enabled=frozenset(enabled), original=copy.deepcopy(spec))
    for f in all_fixes():
        if f.id in ctx.enabled:
            f.func(result, ctx)
    return result


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def _str_representer(dumper, data):
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_Dumper.add_representer(str, _str_representer)

HEADER = """\
# ------------------------------------------------------------------
# GENERATED FILE - DO NOT EDIT.
# Built by gleif-openapi from the upstream GLEIF API specification.
# Profile: {profile}
# Fixes applied:
{fixes}
# Source and documentation: https://github.com/ts-shimp/gleif-openapi
# ------------------------------------------------------------------
"""


def dump_spec(spec: dict, profile: str = "custom", enabled: frozenset[str] | set[str] = frozenset()) -> str:
    order = [f.id for f in all_fixes()]
    applied = [i for i in order if i in enabled]
    fixes = "\n".join(f"#   - {i}" for i in applied) or "#   (none)"
    header = HEADER.format(profile=profile, fixes=fixes)
    body = yaml.dump(spec, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=100)
    return header + body

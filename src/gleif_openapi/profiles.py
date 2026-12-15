"""Profiles: which fixes to apply.

A profile is a small YAML file::

    description: Text shown by `gleif-openapi profiles`.
    extends: default          # optional: start from another profile
    enable: [all]             # fix IDs, "category:<name>" or "all"
    disable: [page-deep-object]

``enable`` is applied before ``disable``. A profile is given by the name of
a bundled profile (see ``gleif-openapi profiles``) or by a path to a file.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import yaml

from .registry import Fix, all_fixes


class ProfileError(ValueError):
    pass


@dataclass
class Profile:
    name: str
    description: str
    enabled: frozenset[str]


def bundled_profile_names() -> list[str]:
    folder = resources.files("gleif_openapi") / "profiles"
    return sorted(p.name[: -len(".yaml")] for p in folder.iterdir() if p.name.endswith(".yaml"))


def _read(name_or_path: str) -> tuple[str, dict]:
    path = Path(name_or_path)
    if path.suffix in (".yaml", ".yml") or path.exists():
        if not path.exists():
            raise ProfileError(f"profile file not found: {path}")
        text = path.read_text(encoding="utf-8")
        name = path.stem
    else:
        if name_or_path not in bundled_profile_names():
            raise ProfileError(
                f"unknown profile {name_or_path!r}; bundled profiles: {', '.join(bundled_profile_names())}"
            )
        text = (resources.files("gleif_openapi") / "profiles" / f"{name_or_path}.yaml").read_text(
            encoding="utf-8"
        )
        name = name_or_path
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise ProfileError(f"profile {name!r} must be a mapping")
    unknown = set(data) - {"description", "extends", "enable", "disable"}
    if unknown:
        raise ProfileError(f"profile {name!r} has unknown keys: {sorted(unknown)}")
    return name, data


def expand(selectors: list[str], fixes: list[Fix]) -> set[str]:
    """Turn fix IDs, ``category:<name>`` and ``all`` into a set of fix IDs."""
    ids = {f.id for f in fixes}
    categories = {f.category for f in fixes}
    result: set[str] = set()
    for sel in selectors:
        if sel == "all":
            result |= ids
        elif sel.startswith("category:"):
            category = sel.split(":", 1)[1]
            if category not in categories:
                raise ProfileError(f"unknown category {category!r}; known: {sorted(categories)}")
            result |= {f.id for f in fixes if f.category == category}
        elif sel in ids:
            result.add(sel)
        else:
            raise ProfileError(f"unknown fix {sel!r}; run `gleif-openapi list` to see all fixes")
    return result


def _resolve(name_or_path: str, fixes: list[Fix], seen: tuple[str, ...]) -> tuple[str, str, set[str]]:
    name, data = _read(name_or_path)
    if name in seen:
        raise ProfileError(f"profiles extend each other in a loop: {' -> '.join(seen + (name,))}")
    enabled: set[str] = set()
    if data.get("extends"):
        _, _, enabled = _resolve(data["extends"], fixes, seen + (name,))
    enabled |= expand(list(data.get("enable") or []), fixes)
    enabled -= expand(list(data.get("disable") or []), fixes)
    return name, str(data.get("description") or ""), enabled


def check_requirements(enabled: set[str], fixes: list[Fix]) -> None:
    problems = [
        f"{f.id} requires {req}"
        for f in fixes
        if f.id in enabled
        for req in f.requires
        if req not in enabled
    ]
    if problems:
        raise ProfileError("enabled fixes need fixes that are disabled: " + "; ".join(problems))


def load_profile(
    name_or_path: str = "default",
    *,
    enable: list[str] | None = None,
    disable: list[str] | None = None,
) -> Profile:
    fixes = all_fixes()
    name, description, enabled = _resolve(name_or_path, fixes, ())
    enabled |= expand(enable or [], fixes)
    enabled -= expand(disable or [], fixes)
    check_requirements(enabled, fixes)
    return Profile(name=name, description=description, enabled=frozenset(enabled))

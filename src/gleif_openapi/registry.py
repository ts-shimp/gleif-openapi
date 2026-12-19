"""Registry of fixes and the context they run in.

Every modification applied to the upstream specification is a *fix*: a plain
function that mutates the spec in place, registered with the :func:`fix`
decorator. Fixes carry an ID, a category and a short summary so that users
can switch each one on or off through a profile.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import dataclass, field

Spec = dict

CATEGORIES = {
    "correctness": "Fixes for obvious errors in the upstream spec.",
    "completeness": "Additions verified against the live API or GLEIF's own change log.",
    "validation": "enum / pattern / minimum / maximum constraints on parameters.",
    "style": "Parameter serialization changes (deepObject for page[] and filter[]).",
    "structure": "Refactoring that moves duplicated definitions into components and $ref.",
    "codegen": "Names that code generators use: operationId and tags.",
    "metadata": "Information about the spec itself: origin, contact and links.",
    "version": "OpenAPI version handling.",
}


@dataclass(frozen=True)
class Fix:
    id: str
    category: str
    summary: str
    func: Callable[[Spec, Context], None]
    requires: tuple[str, ...] = ()
    description: str = ""


_REGISTRY: dict[str, Fix] = {}


def fix(
    id: str,
    *,
    category: str,
    summary: str,
    requires: tuple[str, ...] | list[str] = (),
):
    """Register a fix. Fixes run in the order they are registered."""
    if category not in CATEGORIES:
        raise ValueError(f"unknown category {category!r} for fix {id!r}")

    def decorator(func: Callable[[Spec, Context], None]):
        if id in _REGISTRY:
            raise ValueError(f"duplicate fix id {id!r}")
        _REGISTRY[id] = Fix(
            id=id,
            category=category,
            summary=summary,
            func=func,
            requires=tuple(requires),
            description=(func.__doc__ or "").strip(),
        )
        return func

    return decorator


def all_fixes() -> list[Fix]:
    # Importing the package registers every fix as a side effect.
    from .fixes import ORDER

    missing = set(_REGISTRY) ^ set(ORDER)
    if missing:
        raise RuntimeError(f"fixes.ORDER and the registered fixes differ: {sorted(missing)}")
    return [_REGISTRY[fix_id] for fix_id in ORDER]


@dataclass
class Context:
    """Information shared by all fixes during one build."""

    enabled: frozenset[str]
    original: Spec = field(repr=False)

    def is_enabled(self, fix_id: str) -> bool:
        return fix_id in self.enabled

    def original_copy(self) -> Spec:
        return copy.deepcopy(self.original)

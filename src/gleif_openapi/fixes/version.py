"""OpenAPI version handling."""

from __future__ import annotations

from ..registry import fix


@fix(
    "openapi-3-0-3",
    category="version",
    summary="Declare OpenAPI 3.0.3 (the latest 3.0 patch release) instead of 3.0.0.",
)
def openapi_3_0_3(spec, ctx):
    """Patch releases of OpenAPI only clarify the specification, so this is
    safe for every 3.0 tool. Moving to 3.1 is a breaking change for some
    tools and is not done here."""
    spec["openapi"] = "3.0.3"

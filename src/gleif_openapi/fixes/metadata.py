"""Information about the spec itself: where it comes from and where to report problems."""

from __future__ import annotations

from ..registry import fix

REPOSITORY = "https://github.com/ts-shimp/gleif-openapi"
UPSTREAM_DOCS = "https://documenter.getpostman.com/view/7679680/SVYrrxuU"
TERMS_OF_USE = "https://www.gleif.org/en/meta/lei-data-terms-of-use/"

NOTICE = (
    "> **Unofficial specification.** This is a corrected and validated version of the\n"
    "> GLEIF API specification, maintained by the community project\n"
    f"> [gleif-openapi]({REPOSITORY}). It is not published or endorsed by GLEIF.\n"
    f"> Report problems with the specification at [{REPOSITORY}/issues]({REPOSITORY}/issues).\n"
    "> The API itself and its data are provided by GLEIF.\n\n"
)


@fix(
    "spec-metadata",
    category="metadata",
    summary="Say that the spec is unofficial and add contact, terms of use and a link to GLEIF's documentation.",
)
def spec_metadata(spec, ctx):
    """API directories and documentation tools show `info` and `externalDocs`
    to readers. Without this, a reader of the corrected spec cannot tell that
    it is not GLEIF's own, nor where to report a problem with it. The notice
    goes before GLEIF's own description, which is kept unchanged."""
    info = spec.setdefault("info", {})
    description = info.get("description", "")
    if not description.startswith(NOTICE):
        info["description"] = NOTICE + description
    info.setdefault("termsOfService", TERMS_OF_USE)
    info.setdefault("contact", {"name": "gleif-openapi", "url": f"{REPOSITORY}/issues"})
    spec.setdefault(
        "externalDocs",
        {"description": "GLEIF API documentation (official, Postman)", "url": UPSTREAM_DOCS},
    )

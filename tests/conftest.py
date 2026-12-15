from __future__ import annotations

import pytest

from gleif_openapi.pipeline import load_spec


@pytest.fixture(scope="session")
def upstream() -> dict:
    return load_spec()

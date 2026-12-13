"""Verify the Home Assistant test environment before collecting tests."""

import meteorjson
import orjson
import pytest

if orjson is not meteorjson:
    raise pytest.UsageError("Home Assistant tests require the meteorjson import hook")

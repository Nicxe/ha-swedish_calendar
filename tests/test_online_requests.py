"""Verify calendar and theme downloads through Home Assistant's HTTP session."""

from datetime import date, timedelta
import json

import pytest

from custom_components.swedish_calendar.api_data import ApiDataProvider
from custom_components.swedish_calendar.theme_data import ThemeDataUpdater
from custom_components.swedish_calendar.types import CacheConfig, SpecialThemesConfig
from homeassistant.helpers.aiohttp_client import async_get_clientsession


@pytest.mark.parametrize("timeout", [False, True])
async def test_calendar_download(hass, aioclient_mock, timeout):
    """Return parsed days on success and stop retrying after three timeouts."""
    provider = ApiDataProvider(
        hass, async_get_clientsession(hass), CacheConfig(False, "", timedelta())
    )
    day = date(2026, 12, 13)
    row = {
        "datum": day.isoformat(),
        "veckodag": "Söndag",
        "arbetsfri dag": "Ja",
        "röd dag": "Ja",
        "vecka": "50",
        "dag i vecka": "7",
        "namnsdag": ["Lucia"],
    }
    aioclient_mock.get(
        "https://sholiday.faboul.se/dagar/v2.1/2026/12/13",
        json={"dagar": [row]},
        exc=TimeoutError() if timeout else None,
    )
    days = await provider.fetch_data(day, day)
    assert [item.name_day for item in days] == ([] if timeout else [["Lucia"]])
    assert aioclient_mock.call_count == (3 if timeout else 1)


@pytest.mark.parametrize("timeout", [False, True])
async def test_theme_download(hass, aioclient_mock, tmp_path, timeout):
    """Save downloaded themes only when the request succeeds."""
    path = tmp_path / "themes.json"
    updater = ThemeDataUpdater(
        hass, SpecialThemesConfig(str(path), True), async_get_clientsession(hass)
    )
    themes = {"themeDays": {"20261213": [{"event": "Lucia"}]}}
    aioclient_mock.get(
        updater._url, json=themes, exc=TimeoutError() if timeout else None
    )
    await updater.update()
    assert aioclient_mock.call_count == 1
    if timeout:
        assert not path.exists()
    else:
        assert json.loads(path.read_text(encoding="utf-8")) == themes

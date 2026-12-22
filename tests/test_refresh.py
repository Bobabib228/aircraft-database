from unittest.mock import Mock

import pytest

from src.api import APIError, OpenSkyAircraftAPI
from src.main import COUNTRIES, refresh
from src.models import Aircraft


def test_refresh_loads_ten_countries_and_filters_ground():
    """В снимок входят все страны и только самолёты в воздухе."""
    api = Mock()
    bounds = (40, 50, 0, 10)
    flying = Aircraft("abc123", "ACA01", "Canada", 120, 4000, False)
    landed = Aircraft("abc124", None, "Canada", 0, 0, True)
    api.country_bounds.return_value = bounds
    api.get_aircraft.return_value = [flying, landed]
    database = Mock()
    refresh(api, database)
    snapshot = database.replace_snapshot.call_args.args[0]
    assert len(snapshot) == len(COUNTRIES) == 10
    assert all(value == (bounds, [flying]) for value in snapshot.values())
    database.replace_snapshot.assert_called_once()


def test_failed_download_preserves_previous_snapshot():
    """Частичная загрузка не заменяет данные PostgreSQL."""
    api = Mock()
    api.country_bounds.return_value = (40, 50, 0, 10)
    api.get_aircraft.side_effect = [[], APIError("Network unavailable")]
    database = Mock()
    with pytest.raises(APIError):
        refresh(api, database)
    database.replace_snapshot.assert_not_called()


def test_api_uses_bounding_box():
    """Координаты Nominatim передаются OpenSky в правильном порядке."""
    geo = Mock()
    geo.json.return_value = [{"boundingbox": ["40", "50", "-5", "10"]}]
    states = Mock()
    states.json.return_value = {"states": [
        ["abc123", " ACA01 ", "Canada", None, None, None, None, 1000, False, 120, None, None, None, 1010],
    ]}
    session = Mock()
    session.get.side_effect = [geo, states]
    api = OpenSkyAircraftAPI(session=session)
    assert api.get_aircraft("France") == [Aircraft("abc123", "ACA01", "Canada", 120, 1000, False)]
    assert session.get.call_args.kwargs["params"] == {"lamin": 40, "lamax": 50, "lomin": -5, "lomax": 10}

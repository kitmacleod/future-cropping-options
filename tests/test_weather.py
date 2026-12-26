import numpy as np
import pytest

from cropping_options import weather
from cropping_options.settings import FUTURES, LOCATIONS
from cropping_options.weather import Weather


def constant(tmax: float, tmin: float, rain: float) -> Weather:
    shape = (20, 12)
    return Weather(np.full(shape, tmax), np.full(shape, tmin), np.full(shape, rain))


def test_shift_adds_temperature_change_and_multiplies_rain():
    result = weather.shift(
        constant(20, 10, 50), before=constant(18, 8, 40), after=constant(19, 10, 30)
    )
    assert result.tmax[0, 0] == pytest.approx(21)
    assert result.tmin[0, 0] == pytest.approx(12)
    assert result.rain[0, 0] == pytest.approx(37.5)


@pytest.mark.parametrize("location", LOCATIONS)
def test_stored_weather_is_complete_and_believable(location):
    cases = [weather.recorded(location)]
    cases += [weather.future_weather(location, future, "around 2046") for future in FUTURES]
    for case in cases:
        assert case.tmax.shape == case.tmin.shape == case.rain.shape == (20, 12)
        assert (case.tmax > case.tmin).all()
        assert (case.tmin > -15).all()
        assert (case.tmax < 40).all()
        assert (case.rain >= 0).all()

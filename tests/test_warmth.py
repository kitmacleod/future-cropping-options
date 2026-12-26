import numpy as np
import pytest

from cropping_options import warmth
from cropping_options.weather import Weather


def steady_weather(tmax: float, tmin: float, years: int = 1) -> Weather:
    shape = (years, 12)
    return Weather(np.full(shape, tmax), np.full(shape, tmin), np.zeros(shape))


def test_season_counts_both_end_days():
    days = warmth.days_in_season("04-16", "10-15")
    assert days.tolist() == [0, 0, 0, 15, 31, 30, 31, 31, 30, 15, 0, 0]


def test_day_degrees_count_only_warmth_above_the_base():
    ten_days_in_june = np.array([0, 0, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0])
    assert warmth.day_degrees(steady_weather(20, 10), 6, ten_days_in_june) == pytest.approx([90])
    assert warmth.day_degrees(steady_weather(6, 2), 6, ten_days_in_june) == pytest.approx([0])


def test_maize_heat_units_for_one_warm_day():
    # Day part: 3.33 * 15 - 0.084 * 15**2 = 31.05. Night part: 1.8 * (14.4 - 4.4) = 18.
    assert warmth.maize_heat_units_per_day(25.0, 14.4) == pytest.approx((31.05 + 18) / 2)


def test_cold_days_give_no_maize_heat_units():
    assert warmth.maize_heat_units_per_day(9.0, 3.0) == 0


def test_correction_covers_april_to_october_only():
    correction = warmth.monthly_average_correction()
    assert (correction[[0, 1, 2, 10, 11]] == 0).all()
    assert (correction[3:10] != 0).all()
    assert (np.abs(correction) < 1).all()


def test_unknown_measure_is_refused():
    with pytest.raises(ValueError, match="Unknown measure"):
        warmth.season_warmth("moonlight", steady_weather(20, 10), np.ones(12))

import pytest

from app.analytics.indices import hydro_index, opportunity, saturation, solar_index


def test_opportunity_example_from_the_docs():
    assert opportunity(0.8, 0.25) == pytest.approx(0.6)   # bona oportunitat
    assert opportunity(0.8, 0.9) == pytest.approx(0.08)   # molt sol, però ja ple de plaques


def test_opportunity_is_none_when_there_is_no_resource():
    assert opportunity(None, 0.3) is None


def test_solar_index_is_clamped_and_none_safe():
    assert solar_index(None) is None
    assert solar_index(-1.0) == 0.0
    assert solar_index(3.5) == pytest.approx(0.5)   # 3,5 / 7,0
    assert solar_index(12.0) == 1.0


def test_hydro_index_is_the_percentile_of_the_current_value():
    history = [float(i) for i in range(1, 101)]      # 1..100
    assert hydro_index(history, 100.0) == pytest.approx(1.0)
    assert hydro_index(history, 50.0) == pytest.approx(0.5, abs=0.02)
    assert hydro_index(history, 0.5) == 0.0


def test_hydro_index_needs_enough_history():
    assert hydro_index([1.0] * 29, 1.0) is None
    assert hydro_index([1.0] * 30, None) is None


def test_saturation_is_clamped_between_0_and_1():
    assert saturation(5.0, 10.0) == pytest.approx(0.5)
    assert saturation(50.0, 10.0) == 1.0
    assert saturation(-1.0, 10.0) == 0.0
    assert saturation(3.0, 0.0) == 0.0               # sense referència: no hi ha saturació mesurable

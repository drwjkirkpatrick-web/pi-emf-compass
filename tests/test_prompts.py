"""
Tests for the EMF engine and prompt handlers.

WHY this file exists:
Every prompt in docs/prompts.md must have a predictable behavior. These tests
create a deterministic Engine state from fixtures and assert the response text
and shape for the most important prompts.
"""

from emf_compass.engine import DirectionScanner, Engine, LayerState
from emf_compass.prompts import (
    check_thresholds,
    describe_current,
    good_place_to_sleep,
    highest_layer,
    offline_sensors,
    one_sentence,
    quiet_or_noisy,
    quietest_direction,
    should_move,
    wifi_nearby,
)
from emf_compass.sensors import BatteryMonitor, Magnetometer, Rf2_4GHz, RfNarrowband, RfWideband
from .fixtures import all_fixtures


def _engine_from_fixture(fixture):
    engine = Engine()
    # Seed baseline with baseline readings.
    baselines = fixture["baselines"]
    for sensor_id, fields in baselines.items():
        sensor = _sensor_for_id(sensor_id)
        reading = type("R", (), {"sensor_id": sensor_id, "fields": fields, "available": True})()
        engine.feed(reading)
    # Feed current readings.
    for sensor_id, fields in fixture["readings"].items():
        if sensor_id == "battery":
            continue
        reading = type("R", (), {"sensor_id": sensor_id, "fields": fields, "available": True})()
        engine.feed(reading)
    return engine


def _sensor_for_id(sensor_id):
    return {
        "magnetometer": Magnetometer,
        "rf_narrowband": RfNarrowband,
        "rf_2_4ghz": Rf2_4GHz,
        "rf_wideband": RfWideband,
        "battery": BatteryMonitor,
    }.get(sensor_id, Magnetometer)


def test_all_fixtures_have_expected_keys():
    for name, fixture in all_fixtures().items():
        assert "expected" in fixture, name
        assert "readings" in fixture, name
        assert "baselines" in fixture, name


def test_quiet_bedroom_summary():
    fixture = all_fixtures()["quiet_bedroom"]
    engine = _engine_from_fixture(fixture)
    summary = engine.summary()
    assert summary["status"] == fixture["expected"]["status"]
    assert summary["highest_layer"] == fixture["expected"]["highest_layer"]


def test_noisy_living_room_summary():
    fixture = all_fixtures()["noisy_living_room"]
    engine = _engine_from_fixture(fixture)
    summary = engine.summary()
    assert summary["status"] == fixture["expected"]["status"]
    assert summary["highest_layer"] == fixture["expected"]["highest_layer"]


def test_describe_current_lists_layers():
    fixture = all_fixtures()["quiet_bedroom"]
    engine = _engine_from_fixture(fixture)
    text = describe_current(engine.summary())
    assert "ELF magnetic" in text
    assert "2.4 GHz" in text


def test_quiet_or_noisy_matches_fixture():
    for name, fixture in all_fixtures().items():
        engine = _engine_from_fixture(fixture)
        text = quiet_or_noisy(engine.summary())
        assert fixture["expected"]["status"] in text


def test_highest_layer_shape():
    fixture = all_fixtures()["noisy_living_room"]
    engine = _engine_from_fixture(fixture)
    result = highest_layer(engine.summary())
    assert result["layer"] is not None
    assert result["likely_source"] is not None


def test_should_move_threshold():
    for name, fixture in all_fixtures().items():
        engine = _engine_from_fixture(fixture)
        result = should_move(engine.summary())
        assert result["should_move"] == fixture["expected"]["should_move"]


def test_wifi_nearby_text():
    for name, fixture in all_fixtures().items():
        engine = _engine_from_fixture(fixture)
        text = wifi_nearby(engine.summary())
        assert fixture["expected"]["wifi_nearby"] == text


def test_good_place_to_sleep_text():
    for name, fixture in all_fixtures().items():
        engine = _engine_from_fixture(fixture)
        text = good_place_to_sleep(engine.summary())
        assert fixture["expected"]["good_place_to_sleep"] == text


def test_one_sentence_text():
    for name, fixture in all_fixtures().items():
        engine = _engine_from_fixture(fixture)
        text = one_sentence(engine.summary())
        assert fixture["expected"]["one_sentence"] == text


def test_check_thresholds_alert():
    fixture = all_fixtures()["noisy_living_room"]
    engine = _engine_from_fixture(fixture)
    result = check_thresholds(engine.summary(), fixture["thresholds"])
    assert result["alert"] is True
    assert "above threshold" in result["reason"]


def test_offline_sensors_all_online():
    sensors = [
        {"sensor_id": "magnetometer", "available": True, "mock": True},
        {"sensor_id": "rf_2_4ghz", "available": True, "mock": True},
    ]
    text = offline_sensors(sensors)
    assert "responding" in text


def test_quietest_direction_returns_cardinal():
    scanner = DirectionScanner()
    scanner.add(0, 1.0)
    scanner.add(90, 0.2)
    scanner.add(180, 0.8)
    result = quietest_direction(scanner.quietest_direction())
    assert "E" in result


def test_direction_scanner_empty():
    assert DirectionScanner().quietest_direction() is None


def test_layer_state_no_data():
    engine = Engine()
    assert engine.layer_state("magnetometer") is None


def test_engine_summary_no_data():
    engine = Engine()
    summary = engine.summary()
    assert summary["status"] == "no_data"


def test_linear_normalization():
    engine = Engine()
    # value=quiet should be 0; value=noisy should be 1
    assert engine._normalize_linear(0.5, 0.5, 2.0) == 0.0
    assert engine._normalize_linear(2.0, 0.5, 2.0) == 1.0


def test_dbm_normalization():
    engine = Engine()
    assert engine._normalize_dbm(-80.0, -80.0, -55.0) == 0.0
    assert engine._normalize_dbm(-55.0, -80.0, -55.0) == 1.0


def test_hours_remaining():
    engine = Engine()
    assert engine.hours_remaining(5.0, 100.0, 1000.0) == 10.0
    assert engine.hours_remaining(5.0, 0.0, 1000.0) is None

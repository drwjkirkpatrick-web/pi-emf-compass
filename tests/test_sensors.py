"""
Tests for the sensor base classes and factory.

WHY this file exists:
All sensor drivers must return a SensorReading with a consistent shape, even
when running in mock mode. These tests verify that every sensor type builds,
initializes, and returns readings without raising.
"""

import pytest

from emf_compass.sensors import (
    BatteryMonitor,
    Magnetometer,
    Rf2_4GHz,
    RfNarrowband,
    RfWideband,
    build_sensor,
)


@pytest.mark.parametrize(
    "sensor_type",
    ["magnetometer", "rf_narrowband", "rf_2_4ghz", "rf_wideband", "battery"],
)
def test_build_sensor_mock(sensor_type):
    sensor = build_sensor(sensor_type, mock=True)
    sensor.initialize()
    reading = sensor.read()
    assert reading.available is True
    assert reading.fields
    assert reading.sensor_id == sensor_type


@pytest.mark.parametrize(
    "cls",
    [Magnetometer, RfNarrowband, Rf2_4GHz, RfWideband, BatteryMonitor],
)
def test_sensor_health(cls):
    sensor = cls(mock=True)
    sensor.initialize()
    health = sensor.health()
    assert health["available"] is True
    assert health["mock"] is True


def test_magnetometer_returns_total():
    sensor = Magnetometer(mock=True)
    sensor.initialize()
    reading = sensor.read()
    assert "total_uT" in reading.fields


def test_unknown_sensor_raises():
    with pytest.raises(ValueError):
        build_sensor("nonexistent")

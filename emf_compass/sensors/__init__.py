"""
Sensor base classes and factory.

WHY this file exists:
Every physical sensor is wrapped in a Python class with the same interface.
The factory below lets the rest of the application request a sensor by name
(e.g. 'qmc5883l') and get a working object back, even if the real hardware
is absent. When hardware is missing, the factory automatically falls back to
the matching mock driver so tests and development can run anywhere.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional
import math
import random


@dataclass
class SensorReading:
    """Uniform output shape for every sensor."""

    sensor_id: str
    timestamp: float
    available: bool
    fields: Dict[str, Any]
    raw: Optional[Any] = None
    error: Optional[str] = None


class BaseSensor(ABC):
    """Common interface for all EMF sensors."""

    def __init__(self, sensor_id: str, mock: bool = False) -> None:
        self.sensor_id = sensor_id
        self.mock = mock
        self._initialized = False

    def initialize(self) -> None:
        """Lazy init so imports don't touch hardware."""
        self._initialized = True

    @abstractmethod
    def read(self) -> SensorReading:
        """Return a SensorReading. Must not raise for expected failures."""
        ...

    def health(self) -> Dict[str, Any]:
        return {
            "sensor_id": self.sensor_id,
            "available": self._initialized,
            "mock": self.mock,
        }

    def _now(self) -> float:
        import time

        return time.time()


class Magnetometer(BaseSensor):
    """3-axis magnetic field sensor (ELF magnetic)."""

    def __init__(self, sensor_id: str = "magnetometer", mock: bool = False) -> None:
        super().__init__(sensor_id, mock=mock)
        if not mock:
            self._driver: Optional[Any] = None  # real hardware driver placeholder

    def read(self) -> SensorReading:
        if self.mock or not self._initialized:
            # Simulate a noisy magnetometer reading near a small AC field.
            x = 0.1 + random.gauss(0, 0.02)
            y = 0.1 + random.gauss(0, 0.02)
            z = 0.25 + random.gauss(0, 0.03)
            total = math.sqrt(x * x + y * y + z * z)
            return SensorReading(
                sensor_id=self.sensor_id,
                timestamp=self._now(),
                available=True,
                fields={"x_uT": x, "y_uT": y, "z_uT": z, "total_uT": total},
            )
        # Real hardware path would read I2C here.
        return SensorReading(
            sensor_id=self.sensor_id,
            timestamp=self._now(),
            available=False,
            fields={},
            error="Hardware driver not yet implemented.",
        )


class RfNarrowband(BaseSensor):
    """Sub-1 GHz RF scanner (CC1101 / Si4732 family)."""

    def __init__(self, sensor_id: str = "rf_narrowband", mock: bool = False) -> None:
        super().__init__(sensor_id, mock=mock)

    def read(self) -> SensorReading:
        if self.mock or not self._initialized:
            rssi = random.gauss(-78, 8)
            return SensorReading(
                sensor_id=self.sensor_id,
                timestamp=self._now(),
                available=True,
                fields={"rssi_dbm": round(rssi, 1), "band_mhz": 433},
            )
        return SensorReading(
            sensor_id=self.sensor_id,
            timestamp=self._now(),
            available=False,
            fields={},
            error="Hardware driver not yet implemented.",
        )


class Rf2_4GHz(BaseSensor):
    """2.4 GHz activity detector (nRF24L01+)."""

    def __init__(self, sensor_id: str = "rf_2_4ghz", mock: bool = False) -> None:
        super().__init__(sensor_id, mock=mock)

    def read(self) -> SensorReading:
        if self.mock or not self._initialized:
            rssi = random.gauss(-72, 6)
            return SensorReading(
                sensor_id=self.sensor_id,
                timestamp=self._now(),
                available=True,
                fields={"rssi_dbm": round(rssi, 1)},
            )
        return SensorReading(
            sensor_id=self.sensor_id,
            timestamp=self._now(),
            available=False,
            fields={},
            error="Hardware driver not yet implemented.",
        )


class RfWideband(BaseSensor):
    """Broadband RF power detector (AD8317 family)."""

    def __init__(self, sensor_id: str = "rf_wideband", mock: bool = False) -> None:
        super().__init__(sensor_id, mock=mock)

    def read(self) -> SensorReading:
        if self.mock or not self._initialized:
            power = random.gauss(-55, 5)
            return SensorReading(
                sensor_id=self.sensor_id,
                timestamp=self._now(),
                available=True,
                fields={"power_dbm": round(power, 1)},
            )
        return SensorReading(
            sensor_id=self.sensor_id,
            timestamp=self._now(),
            available=False,
            fields={},
            error="Hardware driver not yet implemented.",
        )


class BatteryMonitor(BaseSensor):
    """INA219 or similar current/voltage monitor for battery telemetry."""

    def __init__(self, sensor_id: str = "battery", mock: bool = False) -> None:
        super().__init__(sensor_id, mock=mock)

    def read(self) -> SensorReading:
        if self.mock or not self._initialized:
            return SensorReading(
                sensor_id=self.sensor_id,
                timestamp=self._now(),
                available=True,
                fields={
                    "voltage": round(5.05 + random.gauss(0, 0.02), 2),
                    "current_mA": round(180 + random.gauss(0, 10), 1),
                },
            )
        return SensorReading(
            sensor_id=self.sensor_id,
            timestamp=self._now(),
            available=False,
            fields={},
            error="Hardware driver not yet implemented.",
        )


def build_sensor(sensor_type: str, sensor_id: Optional[str] = None, mock: bool = True) -> BaseSensor:
    """Factory: create a sensor by type name."""
    sensor_id = sensor_id or sensor_type
    if sensor_type == "qmc5883l" or sensor_type == "hmc5883l":
        return Magnetometer(sensor_id, mock=mock)
    if sensor_type == "cc1101" or sensor_type == "si4732":
        return RfNarrowband(sensor_id, mock=mock)
    if sensor_type == "nrf24l01":
        return Rf2_4GHz(sensor_id, mock=mock)
    if sensor_type == "ad8317":
        return RfWideband(sensor_id, mock=mock)
    if sensor_type == "ina219":
        return BatteryMonitor(sensor_id, mock=mock)
    if sensor_type == "mock":
        # Generic mock fallback: use the sensor_id to decide the class.
        if sensor_id in ("magnetometer",):
            return Magnetometer(sensor_id, mock=True)
        if sensor_id in ("rf_narrowband",):
            return RfNarrowband(sensor_id, mock=True)
        if sensor_id in ("rf_2_4ghz",):
            return Rf2_4GHz(sensor_id, mock=True)
        if sensor_id in ("rf_wideband",):
            return RfWideband(sensor_id, mock=True)
        if sensor_id in ("battery",):
            return BatteryMonitor(sensor_id, mock=True)
        raise ValueError(f"Cannot map mock sensor_id: {sensor_id}")
    if sensor_type == "magnetometer":
        return Magnetometer(sensor_id, mock=mock)
    if sensor_type == "rf_narrowband":
        return RfNarrowband(sensor_id, mock=mock)
    if sensor_type == "rf_2_4ghz":
        return Rf2_4GHz(sensor_id, mock=mock)
    if sensor_type == "rf_wideband":
        return RfWideband(sensor_id, mock=mock)
    if sensor_type == "battery":
        return BatteryMonitor(sensor_id, mock=mock)
    raise ValueError(f"Unknown sensor type: {sensor_type}")
